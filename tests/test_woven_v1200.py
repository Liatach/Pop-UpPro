"""v1.2.0: the woven slide (Birmingham 86)."""
# families: export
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

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
st.keep_open = False

for side, notch in (("R", False), ("L", True)):
    st.mechs.clear()
    bpy.ops.popup.add(kind="PULLSLIDE")
    m = st.mechs[-1]
    m.slide_style, m.side, m.x, m.pivot_notch = "WOVEN", side, 70.0, notch
    m.slide_w, m.slide_h, m.slide_travel = 30.0, 24.0, 0.0
    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    assert not st.warnings, st.warnings
    assert build.pull_prop(m.uid) in st.rig
    parts = [R.panels[n] for n in R.order if n.startswith(f"Auto{m.uid}Woven")]
    assert parts and len(R.marks[f"Auto{m.uid}Woven"]) == 2
    lay = build_layout(R)
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    pa = R.panels["Page." + side].asm
    seen = {}
    for q in (0.0, 0.35, 1.0):
        R.pull[m.uid] = q
        rig[build.pull_prop(m.uid)] = q
        rig["pop_open"] = 180.0
        rig.update_tag()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = card.evaluated_get(dg).data
        worst = 0.0
        for poly in me.polygons:
            p = R.panels[R.order[attr.data[poly.index].value]]
            D = p.asm(180.0) @ lay["prints"][p.piece].inverted()
            for vi in poly.vertices:
                worst = max(worst, (ev.vertices[vi].co -
                                    (D @ (me.vertices[vi].co / s)) * s).length / s)
        assert worst < 1.0, (side, q, worst)
        # on top between the slits (30 wide, at 70), under the page elsewhere
        inv = pa(180.0).inverted()
        high = []
        for p in parts:
            v = sum((Vector((*c, 0.0)) for c in p.polys[0]), Vector()) / len(p.polys[0])
            w = inv @ p.asm(180.0) @ v
            high.append((w.z, abs(w.x)))
        top = [x for z, x in high if z > 0.1]
        assert top and 53.0 < min(top) and max(top) < 87.0, (side, q, sorted(top))
        assert all(z < 0.0 for z, x in high if x < 52.0 or x > 88.0), (side, q)
        seen[q] = min(x for z, x in high)
    assert abs(seen[1.0] - seen[0.0] - 30.0) < 0.5, seen
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(side, "woven through its slits, rig follows")

addon.unregister()
print("V1200 WOVEN OK")
