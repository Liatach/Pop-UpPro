"""v0.99.26: an arm waving on a slit, worked by the strip (Birmingham 108)."""
# families: flaps, export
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


def rig_error(M, lay, uid, t, q):
    """How far the rig's card is from the solver's, in mm."""
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    rig["pop_open"] = float(t)
    rig[f"pop_pull_{uid}"] = q
    M.pull[uid] = q
    rig.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = card.evaluated_get(dg).data
    attr = me.attributes["pop_panel"]
    worst = 0.0
    for poly in me.polygons:
        p = M.panels[M.order[attr.data[poly.index].value]]
        D = p.asm(t) @ lay["prints"][p.piece].inverted()
        for vi in poly.vertices:
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
    return worst


for side, way in (("R", "SIDE"), ("L", "SIDE"), ("R", "TOP")):
    st.mechs.clear()
    bpy.ops.popup.add(kind="PULLSLIDE")
    m = st.mechs[-1]
    m.slide_style, m.side, m.slide_dir = "WAVE", side, way
    m.x, m.y = (50.0, 100.0) if way == "SIDE" else (60.0, 90.0)
    m.slide_w, m.slide_h = 14.0, 40.0
    M = model()
    assert not M.warnings, (side, way, M.warnings)
    uid = m.uid
    page = "Page.L" if side == "L" else "Page.R"
    pdir = {"SIDE": Vector((-1 if side == "L" else 1, 0, 0)), "TOP": Vector((0, 1, 0))}[way]
    up = {"SIDE": Vector((0, 1, 0)), "TOP": Vector((1, 0, 0))}[way]
    tips = []
    for q in (0.0, 0.5, 1.0):
        M.pull[uid] = q
        inv = M.panels[page].asm(M.tmax).inverted()
        arm = inv @ M.panels[f"Arm{uid}.Up"].asm(M.tmax)
        tips.append(arm @ Vector((0, 40.0, 0)) - arm @ Vector((0, 0, 0)))
    assert abs(tips[1].dot(pdir)) < 1e-3 and tips[1].dot(up) > 39.9  # (upright half way)
    assert tips[0].dot(pdir) > 10.0 and tips[2].dot(pdir) < -10.0  # (against the pull)
    bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    assert not st.warnings, st.warnings
    lay = build_layout(R)
    for t in (180.0, 150.0):
        for q in (0.0, 0.3, 0.7, 1.0):
            e = rig_error(R, lay, uid, t, q)
            assert e < 0.05, (side, way, t, q, e)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(f"{side} {way}: waves, strip drawn {M.slides[uid]['travel']:.0f} mm")

addon.unregister()
print("V9926 WAVE OK")
