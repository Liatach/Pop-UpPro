"""v0.99.27: a pyramid glued on a V (Birmingham 50)."""
# families: vfolds, export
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


def pt(M, name, x, t):
    return M.panels[name].asm(t) @ Vector((x[0], x[1], 0))


assert bpy.ops.popup.add(kind="VFOLD", variant="PYRAMID") == {"FINISHED"}
m = st.mechs[-1]
assert m.shape == "PYRAMID" and m.label.startswith("Pyramid on a V"), m.label
for side, edge in ((40.0, 40.0), (40.0, 55.0), (40.0, 32.0)):
    m.glue, m.height = side, edge
    M = model()
    assert not M.warnings, (side, edge, M.warnings)
    b = f"VFold{m.uid}"
    nL, nR = M.panels[f"{b}.BackL"], M.panels[f"{b}.BackR"]
    far = {}
    for n, P in (("L", nL), ("R", nR)):
        pts = P.polys[0]
        half = M.panels[f"{b}.Half{n}"].polys[0]
        far[n] = next(p for p in pts if min((Vector(p) - Vector(h)).length for h in half) > 1e-6)
    for t in (180.0, 150.0, 90.0, 40.0, 2.0):
        a, c = pt(M, nL.name, far["L"], t), pt(M, nR.name, far["R"], t)
        assert (a - c).length < 1e-4, (t, a, c)  # (the back faces meet)
        for n in "LR":  # (each back face stays hinged on its glued face)
            for q in M.panels[f"{b}.Half{n}"].polys[0]:
                if Vector(q).length > 1e-6:
                    assert (pt(M, f"{b}.Half{n}", q, t) -
                            pt(M, f"{b}.Back{n}", q, t)).length < 1e-4, (n, t, q)
    top = pt(M, nL.name, far["L"], 180.0)
    assert abs(top.z) < 0.5, top  # (the fourth corner on the page, open flat)
    print(f"{side:.0f} side, {edge:.0f} edge: stands and shuts")

m.glue, m.height = 40.0, 40.0
bpy.ops.popup.build()
R = build.rebuild(sc, force=True)
assert not st.warnings, st.warnings
lay = build_layout(R)
rig, card = st.rig, st.card
me, s = card.data, 1.0 / st.mm_per_unit
attr = me.attributes["pop_panel"]
for t in (180.0, 135.0, 90.0, 45.0, 10.0):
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
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
    assert worst < 0.3, (t, worst)
with tempfile.TemporaryDirectory() as td:
    assert export_svg.export(sc, os.path.join(td, "s.svg"))
m.glue = 80.0
assert any("needs edges longer" in w for w in model().warnings)

addon.unregister()
print("V9927 PYRAMID OK")
