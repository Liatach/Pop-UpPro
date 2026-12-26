"""v0.99.25: a flap that flips over, away from the pull (Birmingham 94)."""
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
    m.slide_style, m.side, m.slide_dir = "FLIP", side, way
    m.x, m.y = (60.0, 100.0) if way == "SIDE" else (70.0, 90.0)
    m.slide_w, m.slide_h = 30.0, 26.0
    M = model()
    assert not M.warnings, (side, way, M.warnings)
    uid = m.uid
    page = "Page.L" if side == "L" else "Page.R"
    pdir = {"SIDE": Vector((-1 if side == "L" else 1, 0, 0)), "TOP": Vector((0, 1, 0))}[way]
    flap, link, strip = f"Flip{uid}.Flap", f"Flip{uid}.Link", f"Slide{uid}.Strip"
    last, tips = -1.0, []
    for k in range(11):
        M.pull[uid] = k / 10
        t = M.tmax
        inv = M.panels[page].asm(t).inverted()
        for y in (-4.0, 4.0):  # (lever, link and strip stay joined)
            a = M.panels[flap].asm(t) @ Vector((-7.0, y, 0))
            assert (a - M.panels[link].asm(t) @ Vector((0, y, 0))).length < 1e-4, k
            b = M.panels[link].asm(t) @ Vector((11.0, y, 0))
            L = M.panels[strip].asm(t).inverted() @ b
            assert abs(L.x) < 1e-4 and abs(L.z) < 1e-4, (k, L)
        at = (inv @ M.panels[strip].asm(t)).translation.dot(pdir)
        assert at > last, k  # (drawn out all the way)
        last = at
        tips.append(inv @ M.panels[flap].asm(t) @ Vector((30.0, 0, 0)))
    over = tips[-1] - tips[0]
    assert over.dot(pdir) < -55.0, over  # (right over, away from the exit)
    assert tips[5].z > 28.0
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
    print(f"{side} {way}: flips over, strip drawn {M.slides[uid]['travel']:.0f} mm")

addon.unregister()
print("V9925 FLIP OK")
