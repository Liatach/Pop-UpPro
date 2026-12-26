"""v0.99.20: quadrilaterals (Birmingham 54-56): a box fold with longer sides,
flat when shut and standing out on a point with the card open flat."""
# families: boxes, export
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build, export_svg  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def at(M, name, x, y, t):
    return M.panels[name].asm(t) @ Vector((x, y, 0.0))


def quad(a, b, e):
    st.mechs.clear()
    assert bpy.ops.popup.add(kind="BOX", variant="QUAD") == {"FINISHED"}
    m = st.mechs[-1]
    m.height, m.depth, m.box_reach = a, b, e
    return m


# the book's rule and its shape, whichever side is the longer
for a, b, e in ((40.0, 30.0, 20.0), (30.0, 40.0, 20.0), (35.0, 35.0, 15.0), (40.0, 38.0, 8.0)):
    m = quad(a, b, e)
    M = model()
    assert not M.warnings, M.warnings
    ac, cb = f"Box{m.uid}.AC", f"Box{m.uid}.CB"
    s1, s2 = b + e, a + e
    assert abs(a + s1 - (b + s2)) < 1e-9
    y, w = m.y, m.width
    for t in (M.tmax, 135.0, 90.0, 30.0, 2.0, 0.05):
        S = at(M, "Page.L", 0.0, y, t)
        A, C = at(M, ac, 0.0, 0.0, t), at(M, ac, s1, 0.0, t)
        B = at(M, cb, s1 + s2, 0.0, t)
        assert abs((A - S).length - a) < 0.3 and abs((B - S).length - b) < 0.3, (t, a, b)
        assert abs((C - A).length - s1) < 1e-3 and abs((B - C).length - s2) < 1e-3
        assert (at(M, cb, s1, 0.0, t) - C).length < 0.02, (t, "top fold comes apart")
        assert (at(M, cb, s1, w, t) - at(M, ac, s1, w, t)).length < 0.02
    # shut, it reaches A + B out from the spine
    C, S = at(M, ac, s1, 0.0, 0.05), at(M, "Page.L", 0.0, y, 0.05)
    assert abs((C - S).length - (a + b + e)) < 0.1, (C - S).length
    # open flat, the top fold still stands above the card (the triangle's height)
    d = a + b
    x = (s1 * s1 - s2 * s2 + d * d) / (2 * d)
    h = math.sqrt(s1 * s1 - x * x)
    got = at(M, ac, s1, 0.0, 180.0).z - at(M, "Page.L", 0.0, y, 180.0).z
    assert abs(got - h) < 0.4, (got, h)
    build.rebuild(sc, force=True)
    assert not st.warnings, [w.text for w in st.warnings]
    print(f"a {a:.0f} b {b:.0f} longer {e:.0f}: stands {h:.1f} mm open, folds flat")

# lifted by a V-fold (56)
st.mechs.clear()
assert bpy.ops.popup.add(kind="VFOLD") == {"FINISHED"}
vf = st.mechs[-1]
assert bpy.ops.popup.add(kind="BOX", variant="QUAD", host=vf.uid, fold="V") == {"FINISHED"}
m = st.mechs[-1]
m.height, m.depth, m.box_reach, m.width, m.y = 30.0, 20.0, 15.0, 25.0, 15.0
assert not model().warnings, model().warnings
build.rebuild(sc, force=True)
print("on a V-fold's crease")

# paste-ons and extra creases go on it; nothing stands on its folds
m = quad(40.0, 30.0, 20.0)
uid = m.uid
assert bpy.ops.popup.add(kind="PICTURE", host=uid) == {"FINISHED"}
assert not model().warnings, model().warnings
st.active = 0
assert bpy.ops.popup.add_line(preset="INSET") == {"FINISHED"}
assert not model().warnings, model().warnings
assert bpy.ops.popup.add(kind="VFOLD") == {"FINISHED"}
v = st.mechs[-1]
v.host_uid, v.fold = uid, "A"
assert any("quadrilateral" in w for w in model().warnings), model().warnings
st.mechs.remove(len(st.mechs) - 1)
m = st.mechs[0]
m.peaks = 2
assert any("not on a quadrilateral" in w for w in model().warnings), model().warnings
m.peaks = 1
build.rebuild(sc, force=True)
with tempfile.TemporaryDirectory() as td:
    path = os.path.join(td, "q.svg")
    export_svg.export(sc, path)
    assert any(f.endswith(".svg") for f in os.listdir(td)), os.listdir(td)
print("paste-on, crease, export")

# Longer Sides 0 is the plain box fold
m.box_reach = 0.0
M = model()
a, b = m.height, m.depth
assert abs(max(p[0] for q in M.panels[f"Box{uid}.CB"].polys for p in q) - (a + b)) < 1e-6

addon.unregister()
print("V9920 QUAD OK")
