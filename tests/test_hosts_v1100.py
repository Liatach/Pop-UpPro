"""v1.1.0: things on the automatic flap and strip."""
# families: flaps, export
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
from popup_pro import build, export_svg, props  # noqa: E402
from popup_pro.core.layout import build_layout  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
st.keep_open = False


def model():
    return Model(st.card_dict(), [x.to_dict() for x in st.mechs])


def rig_follows(label):
    R = build.rebuild(sc, force=True)
    assert not st.warnings, (label, st.warnings)
    lay = build_layout(R)
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    for t in (180.0, 120.0, 60.0, 0.0):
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
        assert worst < 0.6, (label, t, worst)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    return R


def flap(style="AUTOFLAP"):
    st.mechs.clear()
    bpy.ops.popup.add(kind="PULLSLIDE")
    f = st.mechs[-1]
    f.slide_style = style
    f.slide_w, f.slide_h, f.slide_turn = 60.0, 45.0, 110.0
    return f


# pop-ups stand in the space the flap opens, flat when it's shut
for kind in ("VFOLD", "BOX", "STANDUP"):
    f = flap()
    bpy.ops.popup.add(kind=kind)
    k = st.mechs[-1]
    assert str(f.uid) in [i[0] for i in props.host_items(k, bpy.context)], kind
    k.host = str(f.uid)
    M = model()
    assert not M.warnings, (kind, M.warnings)
    mine = [n for n in M.order if not n.startswith(("Page", "Auto"))]
    assert mine, kind
    pa = M.panels["Page.R"].asm

    def reach(t):
        """How far off the page they stand at opening t."""
        inv = pa(t).inverted()
        return max((inv @ M.panels[n].asm(t) @ Vector((*q, 0.0))).z
                   for n in mine for poly in M.panels[n].polys for q in poly)

    assert reach(0.5) < 3.0 < 8.0 < reach(180.0), (kind, reach(0.5), reach(180.0))
    if st.rig is None:
        bpy.ops.popup.build()
    rig_follows(kind)
    assert build.pull_prop(f.uid) not in st.rig, "the card works it: no Pull slider"
    print(kind, "stands in the automatic flap's gully")

# a paste-on on the flap itself, and on the strip's end
for style, part in (("AUTOFLAP", "Flap"), ("AUTOSTRIP", "Strip")):
    f = flap(style)
    bpy.ops.popup.add(kind="PICTURE")
    p = st.mechs[-1]
    p.pic_on = str(f.uid)
    build.rebuild(sc, force=True)
    names = [i[0] for i in props.pic_face_items(p, bpy.context)]
    want = next(n for n in names if part in n)
    assert len(names) == (2 if style == "AUTOFLAP" else 1), names
    p.face = want
    R = rig_follows(style)
    pic = next(n for n in R.order if n.startswith(f"Pic{p.uid}."))
    assert R.panels[pic].parent == want
    pa = R.panels["Page.R"].asm
    a, b = (pa(t).inverted() @ R.panels[pic].asm(t).translation for t in (0.0, 180.0))
    assert math.dist(a, b) > 8.0, (style, a, b)
    print(style, "carries a paste-on")

addon.unregister()
print("V1100 HOSTS OK")
