"""v0.99.30: a straight-walled tube narrowed or flared at the top (Birmingham 51)."""
# families: tubes, export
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


bpy.ops.popup.add(kind="TUBE")
m = st.mechs[-1]
a = m.x
for name, top, fs, front, back in (("narrow", 15.0, "OUT", 40.0, 40.0),
                                   ("bowl", 33.0, "OUT", 40.0, 40.0),
                                   ("recessed, uneven", 18.0, "IN", 36.0, 48.0)):
    m.cone_top, m.front_style, m.front, m.back = top, fs, front, back
    m.strips = 2 if name == "bowl" else 1  # (a flared band is long: cut in two)
    M = model()
    assert not M.warnings, (name, M.warnings)
    walls = [n for n in M.order if n.startswith(f"Tube{m.uid}") and M.panels[n].kind == "panel"]
    assert len(walls) == 6, (name, walls)
    for t in (180.0, 135.0, 90.0, 45.0, 0.0):
        corners = {}
        for n in walls:
            P = M.panels[n]
            for q in P.polys[0]:
                p = P.asm(t) @ Vector((q[0], q[1], 0))
                corners.setdefault((P.piece, round(q[0], 3), round(q[1], 3)), []).append(p)
                assert wedge(p, t) > -0.1, (name, t, n)
                if t == 0.0:
                    assert abs(p.x) < 0.05, (name, n, p)  # folds flat
        gap = max((u - v).length for ps in corners.values() for u in ps for v in ps)
        assert gap < 0.01, (name, t, gap)
    # open flat: the side walls' tops are Top Radius out from the middle
    L = M.panels[f"Tube{m.uid}.FL_"]
    xs = [(L.asm(180.0) @ Vector((q[0], q[1], 0))).x for q in L.polys[0]]
    assert abs(max(abs(x) for x in xs) - max(a, top)) < 0.01, (name, xs)
    assert abs(min(abs(x) for x in xs) - min(a, top)) < 0.01, (name, xs)

    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    assert not st.warnings, (name, st.warnings)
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
        assert worst < 0.3, (name, t, worst)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(f"{name} tube: joined, folds flat, stays in the card, rig follows")

# mixed round and straight walls are still made straight up, and said
m.front_style, m.back_style = "ROUND", "OUT"
assert any("all round or all straight" in w for w in model().warnings), model().warnings

addon.unregister()
print("V9930 FRUSTUM OK")
