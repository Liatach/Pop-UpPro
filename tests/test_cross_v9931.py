"""v0.99.31: a box fold's faces crossing over past its corner, half slit
(Birmingham 62) or one threaded through the other (63)."""
# families: boxes, export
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

bpy.ops.popup.add(kind="BOX")
m = st.mechs[-1]
a, b, w, e = m.height, m.depth, m.width, 25.0
base = f"Box{m.uid}"
bpy.ops.popup.build()

for style in ("SLITS", "THREAD"):
    m.cross, m.cross_style = e, style
    M = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
    assert not M.warnings, (style, M.warnings)
    top, front = M.panels[f"{base}.AC"], M.panels[f"{base}.CB"]
    assert top.piece != front.piece, "two strips, so they can pass each other"
    assert M.panels[f"{base}.TabB"].piece == front.piece
    for panel, u in ((top, b + e), (front, b - e)):
        xs = [q[0] for poly in panel.polys for q in poly]
        assert abs((max(xs) if u > b else min(xs)) - u) < 1e-6, (style, panel.name, xs)
    for t in (180.0, 135.0, 90.0, 45.0, 0.0):
        for v in (0.0, 0.5 * w, w):  # (they cross along the old corner)
            p = Vector((b, v, 0.0))
            assert (top.asm(t) @ p - front.asm(t) @ p).length < 1e-3, (style, t)
    R = build.rebuild(sc, force=True)
    assert not st.warnings, (style, st.warnings)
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
        assert worst < 1.0, (style, t, worst)  # (a box fold rests lifted on its tabs)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(f"{style}: two strips, crossing at the corner, rig follows")

m.peaks = 2
M = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
assert any("cross over only on a plain box fold" in x for x in M.warnings), M.warnings

addon.unregister()
print("V9931 CROSS OK")
