"""v0.99.17: up to five windows round the axle over a disc behind the page
(rectangles, arched rectangles, circles), and a wavy edge on a pivot's disc."""
# families: pivots, export
import math
import os
import sys
import tempfile
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build, export_svg  # noqa: E402
from popup_pro.core.base import poly_area  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def area(P):
    return sum(abs(poly_area(q)) for q in P.polys)


bare = area(model().panels["Page.R"])
assert bpy.ops.popup.add(kind="PIVOT") == {"FINISHED"}
p = st.mechs[-1]
p.face, p.img_w, p.pic_x, p.pic_y, p.pivot_behind = "Page.R", 60.0, 0.0, 110.0, True
# every shape and count: the right area cut out of the page, no complaints
for n in range(1, 6):
    for shape, w, h, one in (("RECT", 12.0, 10.0, 120.0),
                             ("ARC", 12.0, 10.0, 120.0),  # (w along its middle: w x h)
                             ("CIRCLE", 11.0, 10.0, math.pi * 5.5 ** 2)):
        p.pivot_windows, p.pivot_win_shape, p.pivot_win_w, p.pivot_win_h = n, shape, w, h
        M = model()
        assert not M.warnings, (n, shape, M.warnings)
        cut = bare - area(M.panels["Page.R"])
        assert abs(cut - n * one) < 0.02 * n * one, (n, shape, cut, n * one)
print("one to five windows of each shape cut from the page")

# too big: each complaint
p.pivot_win_shape, p.pivot_windows, p.pivot_win_w = "RECT", 5, 22.0
assert any("run into each other" in w for w in model().warnings), model().warnings
p.pivot_windows, p.pivot_win_w, p.pivot_win_r = 1, 12.0, 27.0
assert any("past the disc's edge" in w for w in model().warnings), model().warnings
p.pivot_win_r = 8.0
assert any("uncovers the hub" in w for w in model().warnings), model().warnings
p.pivot_win_r = 0.0
print("windows that don't fit say so")

# the wavy edge: from just inside the disc's size out to it, and no further
for handle in (0.0, 20.0):
    p.pivot_handle, p.pivot_wavy = handle, False
    plain = model()
    p.pivot_wavy = True
    M = model()
    assert not M.warnings, M.warnings
    D = M.panels[f"Pivot{p.uid}.Disc"]
    rs = [math.hypot(x, y) for q in D.polys for x, y in q]
    assert abs(max(rs) - (math.hypot(30.0 + handle, 7.5) if handle else 30.0)) < 0.2, max(rs)
    assert area(D) < area(plain.panels[D.name]) - 50.0
    for q in D.polys:  # (every piece of it convex, as cutting needs)
        for i in range(len(q)):
            a, b, c = q[i - 2], q[i - 1], q[i]
            turn = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            assert turn > -1e-6, (handle, q)
print("wavy edge, with and without a handle")

# on the print sheets: no specks, and no cut across the handle's foot
p.pivot_windows, p.pivot_win_shape, p.pivot_win_w = 3, "ARC", 18.0
p.pic_turn = -90.0  # (handle to the side)
assert bpy.ops.popup.build() == {"FINISHED"}
build.rebuild(sc, force=True)
assert not st.warnings, st.warnings
out = tempfile.mkdtemp()
files = export_svg.export(sc, os.path.join(out, "w.svg"), content="CUT")
line = re.compile(r'd="M([-\d.]+),([-\d.]+) L([-\d.]+),([-\d.]+)"')
for f in files:
    segs = [tuple(map(float, s)) for s in line.findall(open(f).read())]
    short = [s for s in segs if math.hypot(s[2] - s[0], s[3] - s[1]) < 0.15]
    assert not short, (f, short[:4])
    # every cut's ends meet another cut's end: nothing left hanging
    ends = [q for s in segs for q in (s[:2], s[2:])]
    loose = [a for i, a in enumerate(ends)
             if not any(math.dist(a, b) < 0.2 for j, b in enumerate(ends) if i != j)]
    assert not loose, (f, loose[:6])
print("cut lines close up, with no specks")

addon.unregister()
print("V9917 WINDOWS OK")
