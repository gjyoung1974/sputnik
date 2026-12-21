#!/usr/bin/python3
"""poster_art.py IMAGE BOARD.kicad_pcb X Y WIDTH [--preview OUT.png] [--style NAME] [--dry]

Flatten a flat-colour poster to PCB finishes and put it on the front of the board as a locked, board-only footprint:
white silkscreen (F.SilkS), bare plated copper (F.Cu under an F.Mask opening) and copper under the solder mask,
which shows as a lighter shade of the mask colour. X, Y are the top-left corner in board mm, WIDTH the finished
width in mm. Re-running replaces the earlier copy; --dry only writes the preview.

Each poster colour is given one finish in STYLES. A thin gap is cut wherever two different solid areas meet so
shapes that would merge keep their outline, and silkscreen is kept off the bare copper.
"""
import argparse, os, shutil
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from contourpy import contour_generator, FillType

ap = argparse.ArgumentParser()
ap.add_argument("image"); ap.add_argument("board"); ap.add_argument("x", type=float); ap.add_argument("y", type=float); ap.add_argument("width", type=float)
ap.add_argument("--preview"); ap.add_argument("--style", default="gold"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--crop", default="14,14,661,868", help="left,top,right,bottom of the artwork inside the image")
A = ap.parse_args()
PX = 0.02                 # working raster pitch, mm
MIN = 0.20                # smallest silk line and smallest gap, mm
REF = "ART1"

# ---- 1. classify every pixel as one of the poster's flat colours
a = np.asarray(Image.open(A.image).convert("RGB").crop(tuple(map(int, A.crop.split(","))))).astype(np.float32)
PAL = {"black": (38,36,36), "orange": (243,82,54), "cream": (240,238,222), "grey": (122,160,163), "pale": (152,181,179),
       "yellow": (244,211,100), "navy": (50,99,125), "cyan": (110,200,225), "red": (235,35,35), "teal": (15,103,113)}
GROUP = {"black": "dark", "teal": "dark", "red": "dark", "navy": "navy", "orange": "orange", "cream": "cream",
         "grey": "grey", "pale": "grey", "yellow": "yellow", "cyan": "star"}
# finish per colour group: silk, gold (bare copper), cu (copper under mask), silkhatch, goldhatch, cuhatch, or none
STYLES = {
    "silk": dict(cream="silk", grey="silk", yellow="silk", star="silk", orange="silkhatch"),
    "gold": dict(cream="silk", star="silk", grey="gold", yellow="gold", orange="cu", navy="cuhatch"),
}
S = STYLES[A.style]
gn = ["dark", "navy", "orange", "cream", "grey", "yellow", "star"]; gi = gn.index
names = list(PAL); P = np.array([PAL[n] for n in names], np.float32)
g = np.array([gi(GROUP[n]) for n in names])[((a[:, :, None, :] - P[None, None]) ** 2).sum(3).argmin(2)]
# anti-aliased edges classify as a 1 px ring of some third colour: dissolve anything under 3 px wide
thin = np.zeros(g.shape, bool)
for k in ("navy", "orange", "cream", "grey", "yellow"):
    m = g == gi(k); thin |= m & ~ndi.binary_opening(m, np.ones((3, 3), bool))
idx = ndi.distance_transform_edt(thin, return_distances=False, return_indices=True); g = g[idx[0], idx[1]]

# ---- 2. upsample the label map smoothly, then build one mask per finish
W = int(round(A.width / PX)); H = int(round(W * a.shape[0] / a.shape[1])); sc = W / a.shape[1]
up = lambda m: ndi.gaussian_filter(np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32), sc * 0.6)
L = np.stack([up(g == k) for k in range(len(gn))]).argmax(0)
def disk(mm):
    r = int(round(mm / PX)); y, x = np.ogrid[-r:r+1, -r:r+1]; return x*x + y*y <= r*r
def border(mm):
    b = np.zeros((H, W), bool); k = int(round(mm / PX)); b[:k] = b[-k:] = True; b[:, :k] = b[:, -k:] = True; return b
def clean(m):
    t = m & ~ndi.binary_opening(m, disk(MIN / 2)); m = m | ndi.binary_dilation(t, disk(0.04))      # fatten hairlines
    s = ~m & ~ndi.binary_opening(~m, disk(MIN / 2)); m = m & ~ndi.binary_dilation(s, disk(0.03))   # widen slits
    lb, n = ndi.label(m); return m & ~np.isin(lb, 1 + np.where(ndi.sum(m, lb, range(1, n + 1)) < (0.15 / PX) ** 2)[0])
reg = lambda *fin: np.isin(L, [gi(k) for k in gn if S.get(k) in fin])
solids = [k for k in gn if S.get(k) in ("silk", "gold")]; solid = reg("silk", "gold")
edge = np.zeros_like(solid)
for k in solids:
    m = L == gi(k); o = solid & ~m
    edge |= m & ndi.binary_dilation(o, disk(MIN / 2)) | o & ndi.binary_dilation(m, disk(MIN / 2))
yy, xx = np.mgrid[0:H, 0:W]
hatch = (((xx + yy) * PX * 0.7071) % 0.55) < 0.22
off = ~ndi.binary_dilation(solid, disk(0.30))                      # hatching stops short of the solid shapes
silk = reg("silk") & ~edge | reg("silkhatch") & hatch & off
gold = reg("gold") & ~edge | reg("goldhatch") & hatch & off
silk &= ~ndi.binary_dilation(gold, disk(0.15))                     # the fab clips silk that touches a mask opening
silk = clean(silk) & ~border(0.55) | border(0.30)                  # frame
gold = clean(gold) & ~border(0.75)
cu = reg("cu") | reg("cuhatch") & ~hatch
cu = clean(cu | ndi.binary_dilation(gold, disk(0.10))) & ~border(0.75)      # copper overlaps its mask opening
layers = {"F.SilkS": silk, "F.Mask": gold, "F.Cu": cu}
if A.preview:
    im = np.zeros((H, W, 3), np.uint8); im[:] = (24, 74, 50); im[cu] = (52, 118, 74); im[gold & cu] = (216, 180, 84); im[silk] = (240, 240, 235)
    Image.fromarray(im).resize((W // 2, H // 2), Image.LANCZOS).save(A.preview)
for k, m in layers.items(): print(f"{k}: {m.mean():.0%}")
if A.dry: raise SystemExit

# ---- 3. trace to polygons
def rdp(p, tol):
    keep = np.zeros(len(p), bool); keep[0] = keep[-1] = True; st = [(0, len(p) - 1)]
    while st:
        i, j = st.pop()
        if j - i < 2: continue
        d = p[j] - p[i]; n2 = float(d @ d); q = p[i+1:j] - p[i]
        u = np.clip(q @ d / n2, 0, 1) if n2 else np.zeros(len(q))          # distance to the chord as a segment, not a line
        dist = np.hypot(*(q - u[:, None] * d).T)
        k = dist.argmax()
        if dist[k] > tol: keep[i + 1 + k] = True; st += [(i, i + 1 + k), (i + 1 + k, j)]
    return p[keep]
def ring(p):
    p = p[:-1]; h = len(p) // 2                      # closed ring: simplify the two halves so the seam survives
    return np.vstack([rdp(p[:h + 1], 0.006)[:-1], rdp(np.vstack([p[h:], p[:1]]), 0.006)[:-1]])
def trace(m):
    z = ndi.gaussian_filter(np.pad(m, 2).astype(np.float32), 1.2)
    return contour_generator(z=z, fill_type=FillType.OuterOffset).filled(0.5, 2.0)

# ---- 4. write the footprint
import pcbnew
mmv = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
pro = A.board[:-4] + "_pro"; keep = pro + ".keep"; shutil.copy(pro, keep)
b = pcbnew.LoadBoard(A.board)
old = [f for f in b.GetFootprints() if f.GetReference() == REF]     # keep the wrappers alive: freeing them here crashes pcbnew
for f in old: b.Remove(f)
fp = pcbnew.FOOTPRINT(b); fp.SetFPID(pcbnew.LIB_ID("", "poster_silk")); fp.SetReference(REF); fp.SetValue(os.path.basename(A.image))
fp.SetPosition(mmv(A.x, A.y)); fp.SetLayer(pcbnew.F_Cu)
fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_ALLOW_MISSING_COURTYARD)
for f in fp.GetFields(): f.SetVisible(False); f.SetLayer(pcbnew.F_Fab); f.SetPosition(mmv(A.x, A.y))
np_ = nv = 0
for name, m in layers.items():
    if not m.any(): continue
    pts, offs = trace(m); np_ += len(pts)
    for p, o in zip(pts, offs):
        ps = pcbnew.SHAPE_POLY_SET()
        for r in range(len(o) - 1):
            q = ring(p[o[r]:o[r + 1]])
            if len(q) < 3: continue
            hole = -1 if r == 0 else ps.NewHole()          # Append() targets the outline unless the hole index is given
            if r == 0: ps.NewOutline()
            for x, y in q: ps.Append(pcbnew.FromMM(A.x + (float(x) - 2) * PX), pcbnew.FromMM(A.y + (float(y) - 2) * PX), -1, hole)
            nv += len(q)
        if not ps.OutlineCount(): continue
        ps.Fracture()
        s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_POLY); s.SetLayer(b.GetLayerID(name)); s.SetPolyShape(ps); s.SetFilled(True); s.SetWidth(0); fp.Add(s)
b.Add(fp); fp.SetLocked(True)
pcbnew.SaveBoard(A.board, b); shutil.move(keep, pro)      # SaveBoard rewrites the project file; put the real one back
print(f"{REF}: {W*PX:.2f} x {H*PX:.2f} mm at ({A.x}, {A.y}), {np_} polygons, {nv} vertices")
