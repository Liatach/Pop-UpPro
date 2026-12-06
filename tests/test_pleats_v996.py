"""v0.99.6: Square on the Fold (two 45° V-folds facing each other, a box
fold's corner triangles turned inside out), 45° pleats up a V-fold's crease
(jack in the box style, Back or Forward each), mechanisms on a pleat's part
of the crease, and on a slotted cross piece's 45° folds."""
# families: pleats, xfold, cross, vfold
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import export_svg  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def nz(M, name, t):
    return (M.panels[name].asm(t).to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()


# ---- square on the fold: flat open, two V-folds facing each other at 90
assert bpy.ops.popup.add(kind="XFOLD") == {"FINISHED"}
x = st.mechs[-1]
M = model()
assert not M.warnings, M.warnings
u = x.uid
for n in ("TL", "TR", "BL", "BR", "GlueL", "GlueR"):
    assert f"XFold{u}.{n}" in M.panels, n
assert len(M.panels[f"XFold{u}.GlueR"].polys) == 2  # (slit across)
assert M.panels[f"XFold{u}.GlueL"].kind == "tab"
y0 = x.y


def tip(M, name, p, t):
    return M.panels[name].asm(t) @ Vector((p[0], p[1], 0.0))


S, l, r, Y, nl, nr = M.hosts[(0, "S")].dirs(90.0)
b = (l + r).normalized()  # (into the gap: towards you)
for t in (175.0, 120.0, 90.0, 30.0):
    top = tip(M, f"XFold{u}.TL", (0.0, x.height), t)
    bot = tip(M, f"XFold{u}.BL", (0.0, -x.depth), t)
    # both halves of each V meet on its crease
    assert (top - tip(M, f"XFold{u}.TR", (0.0, x.height), t)).length < 1e-4
    if t <= 120.0:
        S, l, r, Y, nl, nr = M.hosts[(0, "S")].dirs(t)
        b = (l + r).normalized()
        assert (top - S).dot(b) > 5.0 and (bot - S).dot(b) > 5.0, t  # stand out
        assert top.y > y0 and bot.y < y0  # facing each other across the centre
        assert abs((top.y - y0) + (bot.y - y0)) < 1e-3  # (a square: mirror images)
flat = tip(M, f"XFold{u}.TL", (0.0, x.height), 179.9)
assert abs(flat.z) < 1.0, flat
x.xpairs = "TOP"
M = model()
assert f"XFold{u}.TL" in M.panels and f"XFold{u}.BL" not in M.panels
assert len(M.panels[f"XFold{u}.GlueR"].polys) == 1
assert bpy.ops.popup.build() == {"FINISHED"}
print("square on the fold: two V-folds facing each other, flat open")

# ---- 45° pleats: each a pair of chevrons, the band between inside out
st.mechs.clear()
assert bpy.ops.popup.add(kind="VFOLD") == {"FINISHED"}
v = st.mechs[-1]
v.phi_l, v.alpha_l, v.glue, v.height, v.y = 60.0, 75.0, 30.0, 75.0, 30.0
v.vpleats, v.vpleat_from, v.vpleat_gap, v.vpleat_depth = 2, 35.0, 16.0, 6.0
M = model()
assert not [w for w in M.warnings if "pleat" in w], M.warnings
b_ = f"VFold{v.uid}"
parts = [("", ""), (".Pl1", "Pl1"), (".Up1", "Up1"), (".Pl2", "Pl2"), (".Up2", "Up2")]
for t in (175.0, 130.0, 90.0):
    signs = []
    for key, nm in parts:
        L, R = (f"{b_}.HalfL", f"{b_}.HalfR") if not nm else (f"{b_}.{nm}L", f"{b_}.{nm}R")
        c = M.crease(b_ + key, t)[0]
        signs.append(nz(M, L, t).cross(nz(M, R, t)).dot(c))
        # each part opens as wide as the V-fold itself
        a0 = nz(M, f"{b_}.HalfL", t).angle(nz(M, f"{b_}.HalfR", t))
        assert abs(nz(M, L, t).angle(nz(M, R, t)) - a0) < 1e-3
    assert signs[0] > 0 and signs[1] < 0 and signs[2] > 0 and signs[3] < 0 and signs[4] > 0, \
        (t, signs)  # (bands inside out, the V the right way round above each)
# Back leans the top back into the V; Forward towards you
lean = {}
for fwd in (False, True):
    v.vpleats, v.vpleat_from = 1, 48.0
    v.vpleat_fwd[0] = fwd
    M = model()
    t = 130.0
    front = (nz(M, f"{b_}.HalfL", t) + nz(M, f"{b_}.HalfR", t)).normalized()
    # (the part above parallel to the V-fold, stepped back or out)
    c0, c1 = M.crease(b_, t)[0], M.crease(f"{b_}.Up1", t)[0]
    assert abs(c0.dot(c1) - 1.0) < 1e-6
    O = M.panels[f"{b_}.HalfL"].asm(t) @ Vector((0.0, 0.0, 0.0))
    P = M.panels[f"{b_}.Up1L"].asm(t) @ Vector((0.0, 70.0, 0.0))
    off = (P - O) - (P - O).dot(c0) * c0
    lean[fwd] = off.dot(front)
assert lean[False] < -1.0 and lean[True] > 1.0, lean
# a forward pleat above a back one crosses it unless far enough apart
v.vpleats, v.vpleat_from, v.vpleat_gap = 2, 30.0, 16.0
v.vpleat_fwd[0], v.vpleat_fwd[1] = False, True
assert any("crosses pleat" in w for w in model().warnings)
v.vpleat_fwd[1] = False
# the pleat pattern: chevrons across both halves, one piece
d = tempfile.mkdtemp()
assert bpy.ops.popup.build() == {"FINISHED"}
files = export_svg.export(sc, os.path.join(d, "p.svg"), **export_svg.settings_from(st))
assert files
print("45° pleats: inside-out bands, back and forward")

# ---- something on a pleat's part of the crease
assert bpy.ops.popup.add(kind="VFOLD", host=v.uid) == {"FINISHED"}
c = st.mechs[-1]
c.on_crease = True
c.y, c.glue, c.height, c.phi_l, c.alpha_l = 60.0, 10.0, 12.0, 60.0, 70.0
M = model()
assert M.placed[c.uid].label.endswith("above pleat 2"), M.placed[c.uid].label
assert f"VFold{c.uid}.HalfL" in M.panels
c.y = 10.0
assert model().placed[c.uid].key == (v.uid, "V")  # (below the pleats: the V-fold's own)
c.y = 32.0
assert "band" in model().placed[c.uid].label
print("pleats are folds to stand on")

# ---- on a slotted cross piece's 45° folds
st.mechs.clear()
assert bpy.ops.popup.add(kind="RISER") == {"FINISHED"}
r = st.mechs[-1]
assert bpy.ops.popup.add(kind="CROSS", host=r.uid, fold="A") == {"FINISHED"}
cr = st.mechs[-1]
cr.foot_size = 30.0
for side in ("R", "L"):
    assert bpy.ops.popup.add(kind="VFOLD", host=cr.uid, fold="A") == {"FINISHED"}
    vv = st.mechs[-1]
    vv.side = side
    vv.glue = vv.height = 10.0
M = model()
for m in st.mechs[2:]:
    h = M.placed.get(m.uid)
    assert h is not None and h.key == (cr.uid, m.side), m.label
    assert f"VFold{m.uid}.HalfL" in M.panels
assert not [w for w in M.warnings if "skipped" in w or "pokes" in w], M.warnings
assert bpy.ops.popup.build() == {"FINISHED"}
print("cross piece's 45° folds take mechanisms")
