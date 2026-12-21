#!/usr/bin/python3
"""fit.py SRC.kicad_pcb OUT.kicad_pcb: widen and round as far as the project's own DRC rules allow."""
import json, os, shutil, subprocess, sys, tempfile
src, dst = map(os.path.abspath, sys.argv[1:3])
RADIUS = float(os.environ.get("RADIUS", 14)); LEVELS = [float(x) for x in os.environ.get("LEVELS", "1.2,1.0,0.8,0.6").split(",")]; ZMIN = os.environ.get("ZMIN", "0")
here = os.path.dirname(os.path.abspath(__file__))
w = tempfile.mkdtemp(dir=os.path.dirname(dst)); name = os.path.basename(src); pro = src[:-4] + "_pro"
out = os.path.join(w, name)
def run(radius, sh, wd):
    json.dump(sh, open(w + "/s.json", "w")); json.dump(wd, open(w + "/w.json", "w"))
    r = subprocess.run(["/usr/bin/python3", here + "/retro_tracks.py", src, out, "--radius", str(radius), "--width", str(LEVELS[0]),
        "--zone-min", ZMIN, "--shrink", w + "/s.json", "--widths", w + "/w.json", "--map", w + "/m.json"], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr)
    shutil.copy(pro, out[:-4] + "_pro")                      # SaveBoard rewrites the project file; put the real one back
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", w + "/d.json", out], capture_output=True)
    d = json.load(open(w + "/d.json")); m = json.load(open(w + "/m.json"))
    bad = [v for v in d["violations"] if not v["type"].startswith(("lib_footprint", "silk_"))]
    return r.stdout.strip(), bad, d.get("unconnected_items", []), m
sh, wd = {}, {}
for phase, radius in (("widths", 0.0), ("corners", RADIUS)):
    for i in range(30):
        msg, bad, unc, m = run(radius, sh, wd)
        print(phase, i, msg, "|", len(bad), "violations,", len(unc), "unconnected")
        if not bad and not unc: break
        n = 0
        for v in bad:
            ids = [it["uuid"] for it in v["items"]]
            arcs = [m["arcs"][u] for u in ids if u in m["arcs"]]
            if phase == "corners" and arcs:
                for k in arcs: sh[k] = sh.get(k, 1.0) * 0.5; n += 1
            else:
                for u in ids:
                    c = m["chains"].get(u)
                    if c:
                        cur = wd.get(c, LEVELS[0])
                        if cur > LEVELS[-1]: wd[c] = LEVELS[LEVELS.index(cur) + 1]; n += 1
        if not n:
            print("stuck:", [(v["description"], [i["description"] for i in v["items"]]) for v in bad][:5]); sys.exit(1)
shutil.copy(out, dst); shutil.rmtree(w)
import collections; print("chain widths:", dict(collections.Counter(wd.values())), "corners reduced:", len(sh))
