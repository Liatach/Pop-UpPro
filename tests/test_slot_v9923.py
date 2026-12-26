"""v0.99.23: slides through a slot: a picture riding on the page (Birmingham
89) and a knee pulled up into a ridge (90)."""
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


for side, way, style in (("R", "SIDE", "SLOT"), ("L", "SIDE", "SLOT"), ("R", "TOP", "SLOT"),
                         ("R", "SIDE", "KNEE"), ("L", "BOTTOM", "KNEE")):
    st.mechs.clear()
    bpy.ops.popup.add(kind="PULLSLIDE")
    m = st.mechs[-1]
    m.slide_style, m.side, m.slide_dir = style, side, way
    m.x, m.y = {"SIDE": (50.0, 100.0), "TOP": (70.0, 90.0), "BOTTOM": (70.0, 120.0)}[way]
    m.slide_w, m.slide_h = 30.0, 26.0
    M = model()
    assert not M.warnings, (side, way, style, M.warnings)
    uid = m.uid
    travel = M.slides[uid]["travel"]
    page = "Page.L" if side == "L" else "Page.R"
    pdir = {"SIDE": Vector((-1 if side == "L" else 1, 0, 0)), "TOP": Vector((0, 1, 0)),
            "BOTTOM": Vector((0, -1, 0))}[way]
    end = f"Rider{uid}." + ("End" if style == "KNEE" else "Art")
    got = []
    for q in (0.0, 1.0):
        M.pull[uid] = q
        inv = M.panels[page].asm(M.tmax).inverted()
        got.append(inv @ M.panels[end].asm(M.tmax) @ Vector((0, 0, 0)))
        assert got[-1].z > 0.0  # (on top of the page)
        foot = inv @ M.panels[f"Slide{uid}.Foot1"].asm(M.tmax)
        assert foot.translation.z > 0.0
        assert (inv @ M.panels[f"Slide{uid}.Strip"].asm(M.tmax)).translation.z < 0.0
    assert (got[1] - got[0] - travel * pdir).length < 1e-3
    if style == "KNEE":
        for q in (0.0, 0.4, 1.0):
            M.pull[uid] = q
            t = M.tmax
            K1, K2 = M.panels[f"Rider{uid}.K1"], M.panels[f"Rider{uid}.K2"]
            F = m.slide_w
            for y in (-8.0, 8.0):  # (joined at the ridge and at the moving end)
                p = K1.asm(t) @ Vector((F / 2, y, 0))
                assert (p - K2.asm(t) @ Vector((F / 2, y, 0))).length < 1e-4
                e = M.panels[end].asm(t) @ Vector((0, y, 0))
                assert (e - K2.asm(t) @ Vector((0, y, 0))).length < 1e-4
            h = (M.panels[page].asm(t).inverted() @ K1.asm(t) @ Vector((F / 2, 0, 0))).z
            assert (h < 1.0) if q == 0.0 else (h > 5.0), (q, h)
    R = build.rebuild(sc, force=True) if st.rig is not None else None
    if R is None:
        bpy.ops.popup.build()
        R = build.rebuild(sc, force=True)
    lay = build_layout(R)
    assert not st.warnings, [w.text for w in st.warnings]
    for t in (180.0, 150.0):
        for q in (0.0, 0.5, 1.0):
            e = rig_error(R, lay, uid, t, q)
            assert e < 0.05, (side, way, style, t, q, e)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(f"{side} {way} {style}: rig follows the solver, pulled {travel:.0f} mm")

addon.unregister()
print("V9923 SLOT OK")
