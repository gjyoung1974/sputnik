#!/usr/bin/python3
"""Give a routed KiCad 9 board a hand-drawn early-1960s look.

  retro_tracks.py IN.kicad_pcb OUT.kicad_pcb [--radius MM] [--width MM] [--zone-min MM]

Every corner where exactly two track segments meet becomes a tangent arc,
tracks are optionally widened, curved teardrops are switched on for pads and
vias, and the copper pours get rounded corners.  Connectivity is unchanged.
"""
import argparse, collections, json, math, os
import pcbnew

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--radius", type=float, default=6.0, help="target corner radius, mm")
ap.add_argument("--width", type=float, default=0.0, help="new track width, mm (0 = keep)")
ap.add_argument("--zone-min", type=float, default=0.0, help="zone minimum width, mm (0 = keep)")
ap.add_argument("--shrink", help="JSON {\"x,y,layer\": factor} of per-corner radius factors")
ap.add_argument("--widths", help="JSON {chain id: width mm} overriding --width per run of track")
ap.add_argument("--map", help="write JSON maps of arc uuid -> corner and track uuid -> chain here")
ap.add_argument("--zone-fillet", type=float, default=3.0, help="zone outline corner radius, mm")
a = ap.parse_args()

MM = pcbnew.FromMM
b = pcbnew.LoadBoard(a.src)
segs = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and not t.IsLocked()]   # locked = the ground bus
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
pads = [p for f in b.GetFootprints() for p in f.Pads()]

def key(pt, t):
    return (pt.x, pt.y, t.GetLayer())

ends = collections.defaultdict(list)          # vertex -> [(segment, which_end)]
for t in segs:
    ends[key(t.GetStart(), t)].append((t, 0))
    ends[key(t.GetEnd(), t)].append((t, 1))

def blocked(x, y):
    pt = pcbnew.VECTOR2I(x, y)
    return any(v.GetPosition() == pt for v in vias) or any(p.HitTest(pt) for p in pads)

def other(t, which):
    return t.GetStart() if which else t.GetEnd()

corners = {}
for k, lst in ends.items():
    if len(lst) != 2 or blocked(k[0], k[1]):
        continue
    (t1, e1), (t2, e2) = lst
    if t1.GetWidth() != t2.GetWidth() or t1.GetNetCode() != t2.GetNetCode():
        continue
    corners[k] = lst

def is_corner(t, which):
    pt = t.GetEnd() if which else t.GetStart()
    return key(pt, t) in corners

def limit(t, which):
    """How much of segment t the corner at end `which` may consume."""
    L = t.GetLength()
    return L / 2 if is_corner(t, 1 - which) else max(L / 2, L - MM(2.0))

parent = {id(t): id(t) for t in segs}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
for (t1, _), (t2, _) in corners.values():
    parent[find(id(t1))] = find(id(t2))
names = {}
for t in segs:
    r = find(id(t)); u = t.m_Uuid.AsString()
    names[r] = min(names.get(r, u), u)
chain = {id(t): names[find(id(t))] for t in segs}      # segment -> chain id
widths = json.load(open(a.widths)) if a.widths and os.path.exists(a.widths) else {}
cmap = {}
cap = {}
for t in segs:
    for pt in (t.GetStart(), t.GetEnd()):
        for p in pads:
            if p.IsOnLayer(t.GetLayer()) and p.HitTest(pt):
                c = chain[id(t)]
                cap[c] = min(cap.get(c, 1e9), pcbnew.ToMM(min(p.GetSizeX(), p.GetSizeY())))
if a.width:
    for t in segs:
        c = chain[id(t)]
        # never narrower than the track was routed: that width is known to pass DRC
        t.SetWidth(max(t.GetWidth(), MM(min(widths.get(c, a.width), cap.get(c, 1e9)))))
        cmap[t.m_Uuid.AsString()] = c

R = MM(a.radius)
shrink = json.load(open(a.shrink)) if a.shrink and os.path.exists(a.shrink) else {}
trims = collections.defaultdict(dict)         # segment -> {which_end: new point}
arcs = []
byid = {}
for k, ((t1, e1), (t2, e2)) in corners.items():
    px, py = k[0], k[1]
    A, B = other(t1, e1), other(t2, e2)
    ux, uy = A.x - px, A.y - py
    vx, vy = B.x - px, B.y - py
    lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
    if lu < 1 or lv < 1:
        continue
    ux, uy, vx, vy = ux / lu, uy / lu, vx / lv, vy / lv
    phi = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))   # interior angle
    if phi > math.radians(175) or phi < math.radians(20):
        continue
    ks = "%d,%d,%d" % k
    d = min(R / math.tan(phi / 2), limit(t1, e1), limit(t2, e2)) * shrink.get(ks, 1.0)
    if d < MM(0.3):
        continue
    r = d * math.tan(phi / 2)
    bx, by = ux + vx, uy + vy
    bl = math.hypot(bx, by); bx, by = bx / bl, by / bl
    m = d / math.cos(phi / 2) - r
    S = pcbnew.VECTOR2I(round(px + ux * d), round(py + uy * d))
    E = pcbnew.VECTOR2I(round(px + vx * d), round(py + vy * d))
    M = pcbnew.VECTOR2I(round(px + bx * m), round(py + by * m))
    trims[id(t1)][e1] = S; byid[id(t1)] = t1
    trims[id(t2)][e2] = E; byid[id(t2)] = t2
    arcs.append((S, M, E, t1, ks))

removed = 0
for tid, tr in trims.items():
    t = byid[tid]
    s = tr.get(0, t.GetStart()); e = tr.get(1, t.GetEnd())
    if math.hypot(s.x - e.x, s.y - e.y) < MM(0.01):
        # consumed from both ends: make the neighbouring arcs meet exactly
        for i, (S, M, E, src, ks) in enumerate(arcs):
            if S == e: arcs[i] = (s, M, E, src, ks)
            if E == e: arcs[i] = (S, M, s, src, ks)
        b.Remove(t); removed += 1
    else:
        t.SetStart(s); t.SetEnd(e)

umap = {}
for S, M, E, src, ks in arcs:
    arc = pcbnew.PCB_ARC(b)
    arc.SetStart(S); arc.SetMid(M); arc.SetEnd(E)
    arc.SetLayer(src.GetLayer()); arc.SetWidth(src.GetWidth()); arc.SetNet(src.GetNet())
    b.Add(arc)
    umap[arc.m_Uuid.AsString()] = ks
    cmap[arc.m_Uuid.AsString()] = chain[id(src)]
if a.map:
    json.dump({'arcs': umap, 'chains': cmap}, open(a.map, 'w'))

for it in pads + vias:
    if it.GetClass() == "PAD" and it.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
        continue
    it.SetTeardropsEnabled(True)
    it.SetTeardropCurved(True)
    it.SetTeardropBestLengthRatio(0.8); it.SetTeardropMaxLength(MM(3.0))
    it.SetTeardropBestWidthRatio(1.0);  it.SetTeardropMaxWidth(MM(3.0))
    it.SetTeardropAllowSpanTwoTracks(True)

for z in b.Zones():
    z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.SMOOTHING_FILLET)
    z.SetCornerRadius(MM(a.zone_fillet))
    if a.zone_min:
        z.SetMinThickness(MM(a.zone_min))

b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(a.dst, b)
print(f"{len(arcs)} corners rounded, {removed} short segments absorbed, "
      f"{len(segs) - removed} straight segments left")
