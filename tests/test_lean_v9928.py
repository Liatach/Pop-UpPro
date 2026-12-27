"""v0.99.28: a zig-zag with leaning creases, mirrored about the centre one
(Birmingham 47)."""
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


def pt(M, name, x, y, t):
    return M.panels[name].asm(t) @ Vector((x, y, 0))


bpy.ops.popup.add(kind="ZIGZAG")
m = st.mechs[-1]
f, h = 30.0, m.height
assert not model().warnings, model().warnings
for lean, jut, C in ((10.0, "FRONT", 120.0), (20.0, "FRONT", 120.0), (10.0, "BACK", 60.0)):
    m.zz_lean, m.jut, m.phi_l = lean, jut, C
    M = model()
    assert not M.warnings, (lean, jut, M.warnings)
    z = f"Link{m.uid}.Z"
    import math
    top = f - h * math.tan(math.radians(lean))
    for t in (180.0, 137.0, 90.0, 33.0, 0.0):
        for y_, x_ in ((0.0, f), (h, top)):  # (each wall meets its face)
            for sx, tag in ((-1, "L"), (1, "R")):
                a = pt(M, f"{z}{tag}.Wall", sx * x_, y_, t)
                assert (a - pt(M, f"{z}{tag}.Face", sx * x_, y_, t)).length < 0.02, (lean, t)
        for y_ in (0.0, h):  # (the two faces meet at the centre crease)
            a, b = pt(M, f"{z}L.Face", 0, y_, t), pt(M, f"{z}R.Face", 0, y_, t)
            assert (a - b).length < 0.02 and abs(a.x) < 0.02, (lean, t, a, b)
    for n in (f"{z}L.Face", f"{z}R.Face", f"{z}R.Wall"):  # (shut, all in one plane)
        for q in M.panels[n].polys[0]:
            assert abs(pt(M, n, q[0], q[1], 0.0).x) < 0.02, (n, pt(M, n, q[0], q[1], 0.0))
    bpy.ops.popup.build() if st.rig is None else None
    R = build.rebuild(sc, force=True)
    assert not st.warnings, st.warnings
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
        assert worst < 0.3, (lean, jut, t, worst)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(f"lean {lean:+.0f} {jut}: stands, shuts flat, rig follows")

# flaring creases (the book's other variant): works shut to nearly flat
m.zz_lean, m.jut, m.phi_l = -10.0, "FRONT", 120.0
M = model()
held = [w for w in M.warnings if "holds the card" in w]
assert held and len(M.warnings) == 1, M.warnings
limit = float(held[0].split("about ")[1].split()[0])
assert 150.0 < limit < 179.0, limit
import math  # noqa: E402
for t in (limit - 2.0, 120.0, 60.0, 0.0):
    a = math.radians(t) / 2
    for n in M.order:
        P = M.panels[n]
        if P.kind == "page":
            continue
        for q in P.polys[0]:
            p = P.asm(t) @ Vector((q[0], q[1], 0))
            low = min(p.dot(Vector((-math.cos(a), 0, math.sin(a)))),
                      p.dot(Vector((math.cos(a), 0, math.sin(a)))))
            assert low > -0.6, (t, n, low)
print(f"lean -10: flares, holds the card past {limit:.0f}")

addon.unregister()
print("V9928 LEAN OK")
