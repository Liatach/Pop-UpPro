"""v0.99.29: reverse-fold tiers up a V-fold's crease (Birmingham 32 and 33)."""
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


def wedge(p, t):
    a = math.radians(t) / 2
    return min(p.dot(Vector((-math.cos(a), 0, math.sin(a)))),
               p.dot(Vector((math.cos(a), 0, math.sin(a)))))


bpy.ops.popup.add(kind="VFOLD")
m = st.mechs[-1]
m.symmetric, m.phi_l, m.phi_r, m.lean, m.height = False, 70.0, 45.0, 15.0, 80.0

for name, tiers, at, left, right in (("32", 1, (40, 20, 18), (90, 60, 90), (30, 90, 60)),
                                     ("33", 2, (35, 22, 18), (50, 50, 60), (70, 70, 60)),
                                     ("three", 3, (30, 20, 16), (70, 60, 70), (60, 70, 60))):
    m.rev_n, m.rev_at, m.rev_l, m.rev_r = tiers, at, left, right
    M = model()
    assert not M.warnings, (name, M.warnings)
    base = f"VFold{m.uid}"
    levels = [("Half", "")] + [("Tier", str(k + 1)) for k in range(tiers)]
    names = [[f"{base}.{a}{b}{s}" if a == "Tier" else f"{base}.Half{s}" for s in "LR"]
             for a, b in levels]
    for n in (x for pair in names for x in pair):
        assert n in M.panels, (name, n)
    for t in (180.0, 135.0, 90.0, 45.0, 0.5, 0.0):
        for k in range(1, len(names)):
            L, R = (M.panels[n] for n in names[k])
            for child, par in ((L, M.panels[names[k - 1][0]]),
                               (R, M.panels[names[k - 1][1]]), (L, R)):
                shared = 0
                for q in child.polys[0]:
                    if any(math.dist(q, r) < 1e-4 for r in par.polys[0]):
                        v = Vector((q[0], q[1], 0))
                        gap = (child.asm(t) @ v - par.asm(t) @ v).length
                        assert gap < 0.05, (name, t, child.name, par.name, gap)
                        shared += 1
                assert shared >= 1, (name, child.name, par.name)
        for n in M.order:
            P = M.panels[n]
            if P.kind != "page":
                for q in P.polys[0]:
                    low = wedge(P.asm(t) @ Vector((q[0], q[1], 0)), t)
                    assert low > -0.5, (name, t, n, low)
    # the end turns back: its crease folds the other way from the one below
    z = Vector((0, 0, 1))
    signs = []
    for pair in names:
        L, R = (M.panels[n].asm(90.0).to_3x3() for n in pair)
        P = M.panels[pair[0]]
        shared = [q for q in P.polys[0]
                  if any(math.dist(q, r) < 1e-4 for r in M.panels[pair[1]].polys[0])]
        a, b = min(shared, key=lambda q: q[1]), max(shared, key=lambda q: q[1])
        along = L @ Vector((b[0] - a[0], b[1] - a[1], 0))
        signs.append((L @ z).cross(R @ z).dot(along) > 0)
    assert all(a != b for a, b in zip(signs, signs[1:])), (name, signs)

    if st.rig is None:
        bpy.ops.popup.build()
    R_ = build.rebuild(sc, force=True)
    assert not st.warnings, (name, st.warnings)
    lay = build_layout(R_)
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
            p = R_.panels[R_.order[attr.data[poly.index].value]]
            D = p.asm(t) @ lay["prints"][p.piece].inverted()
            for vi in poly.vertices:
                worst = max(worst, (ev.vertices[vi].co -
                                    (D @ (me.vertices[vi].co / s)) * s).length / s)
        assert worst < 0.3, (name, t, worst)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(f"{name}: joins hold, folds alternate, stays in the card, rig follows")

# a crease that would miss the paper is said, not drawn
m.rev_n, m.rev_at = 1, (200.0, 20.0, 18.0)
assert any("don't cross the paper" in w or "no paper beyond" in w for w in model().warnings)

addon.unregister()
print("V9929 TIERS OK")
