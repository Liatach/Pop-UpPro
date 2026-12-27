"""v0.99.32: a piece through a slot running up a V-fold half (Birmingham 61),
and an upright and arm through a slot (64)."""
# families: vfolds, export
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
from popup_pro.core.layout import build_layout  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
st.keep_open = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def pt(P, q, t):
    return P.asm(t) @ Vector((q[0], q[1], 0.0))


def fits(M, names, t):
    a = math.radians(t) / 2
    for n in names:
        P = M.panels[n]
        for poly in P.polys:
            for q in poly:
                p = pt(P, q, t)
                low = min(p.dot(Vector((-math.cos(a), 0, math.sin(a)))),
                          p.dot(Vector((math.cos(a), 0, math.sin(a)))))
                assert low > -0.5, (t, n, q, low)


def rig_follows(tag):
    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    assert not st.warnings, (tag, st.warnings)
    lay = build_layout(R)
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    for t in (180.0, 135.0, 90.0, 45.0, 5.0):
        rig["pop_open"] = t
        rig.update_tag()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = card.evaluated_get(dg).data
        worst = 0.0
        for poly in me.polygons:
            p = R.panels[R.order[attr.data[poly.index].value]]
            D = p.asm(t) @ lay["prints"][p.piece].inverted()
            for vi in poly.vertices:
                worst = max(worst, (ev.vertices[vi].co -
                                    (D @ (me.vertices[vi].co / s)) * s).length / s)
        assert worst < 0.6, (tag, t, worst)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))


bpy.ops.popup.add(kind="VFOLD")
v = st.mechs[-1]
st.mech_index = len(st.mechs) - 1
bpy.ops.popup.add(kind="SLOT")
m = st.mechs[-1]
face = f"VFold{v.uid}.HalfL"
piece = f"Slot{m.uid}"

# 61: the slot up the half, 30 mm out from the crease
m.slot_run, m.pic_x, m.pic_y, m.img_w, m.slot_turn = "UP", 30.0, 20.0, 12.0, 75.0
M = model()
assert not M.warnings, M.warnings
body = M.panels[f"{piece}.Piece"]
slot = M.slots[M.panels[face].piece][-1]
mid = [((slot[0][0] + slot[1][0]) / 2, slot[0][1] + f * (slot[2][1] - slot[0][1]))
       for f in (0.2, 0.5, 0.8)]
for t in (180.0, 135.0, 90.0, 45.0, 10.0, 0.0):
    to_piece = body.asm(t).inverted()
    for q in mid:  # (the slot stays in the piece's paper)
        p = to_piece @ pt(M.panels[face], q, t)
        assert abs(p.z) < 0.05, (t, q, p)
        r, ang = math.hypot(p.x, p.y), math.atan2(p.y, p.x)
        cells = [c for c in body.polys[1:]]
        rs = [math.hypot(*c_) for c in cells for c_ in c]
        angs = [math.atan2(c_[1], c_[0]) for c in cells for c_ in c]
        assert min(rs) - 0.1 <= r <= max(rs) + 0.1, (t, r)
        assert min(angs) - 0.01 <= ang <= max(angs) + 0.01, (t, ang)
    fits(M, [f"{piece}.Piece", f"{piece}.Strip"], t)
    if t == 0.0:
        for poly in body.polys:
            for q in poly:
                assert abs(pt(body, q, t).x) < 0.05, "lies flat with the card shut"
rig_follows("61")
print("61: the slot stays in the piece, which lies flat shut and stays in the card")
m.slot_turn = 40.0  # (the angle the slot folds down to: said)
assert any("set Strip Turn further" in w for w in model().warnings), model().warnings

# 64: upright and arm
m.slot_run, m.pic_x, m.pic_y, m.img_w = "ACROSS", 0.0, 20.0, 12.0
m.slot_page, m.slot_strip, m.slot_up = "L", 10.0, 15.0
M = model()
assert not M.warnings, M.warnings
up, arm = M.panels[f"{piece}.Upright"], M.panels[f"{piece}.Arm"]
H = max(q[0] for q in up.polys[0])
assert abs(H - 15.0) < 1e-6
for t in (180.0, 135.0, 90.0, 45.0, 0.0):
    for y in (-6.0, 6.0):
        assert (pt(up, (H, y), t) - pt(arm, (H, y), t)).length < 0.05, (t, "the crease")
    fits(M, [f"{piece}.Upright", f"{piece}.Arm"], t)
    if t == 0.0:
        for P in (up, arm):
            for q in P.polys[0]:
                assert abs(pt(P, q, t).x) < 0.3, ("folds flat", P.name, pt(P, q, t))
rig_follows("64")
print("64: upright and arm stay joined, fold flat and stay in the card")
m.slot_up = 90.0
assert any("can't make a loop" in w for w in model().warnings), model().warnings

addon.unregister()
print("V9932 SLOTTED OK")
