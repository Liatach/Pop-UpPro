"""v0.99.1: the V-fold platform (two matching V-folds carrying a platform
that stays parallel to the pages, stacking on its own centre crease); bites
in a zig-zag's creases; a jack in the box glued by tabs instead of a flat
body."""
# families: vfold, platform, stacking
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build  # noqa: E402
from popup_pro.core.layout import build_layout  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def add(kind, **kw):
    assert bpy.ops.popup.add(kind=kind, **kw) == {"FINISHED"}, (kind, kw)
    return st.mechs[-1]


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def nrm(M, name, t):
    return (M.panels[name].asm(t).to_3x3() @ Vector((0, 0, 1))).normalized()


# ---- a stack of three V-fold platforms
a = add("VPLAT")
a.y = 30.0
b = add("VPLAT", host=a.uid)
c = add("VPLAT", host=b.uid)
assert b.depth < a.depth and c.width < b.width
M = model()
assert not M.warnings, M.warnings
for u in (a.uid, b.uid, c.uid):
    for side, page in (("L", "Page.L"), ("R", "Page.R")):
        for t in (30.0, 90.0, 150.0, 179.0):
            d = math.degrees(nrm(M, f"VPlat{u}.{side}", t).angle(nrm(M, page, t)))
            assert d < 0.5, (u, side, t, d)  # (parallel to its page)
# each platform stands higher than the one under it
top = [M.hosts[(u, "A")] for u in (a.uid, b.uid, c.uid)]
heights = [h.L(170.0).to_translation().z for h in top]
assert heights[0] < heights[1] < heights[2], heights
print("three V-fold platforms stack, each parallel to the pages")

# ---- the rig follows
assert bpy.ops.popup.build() == {"FINISHED"}
model_b = build.rebuild(sc, force=True)
rig, card = st.rig, st.card
s = 1 / st.mm_per_unit
me = card.data
lay = build_layout(model_b)
st.keep_open = False
model_b = build.rebuild(sc, force=True)
lay = build_layout(model_b)
rig["pop_close"] = 0.0


def rig_error(t):
    rig["pop_open"] = float(t)
    rig.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = card.evaluated_get(dg).data
    attr = me.attributes["pop_panel"]
    worst = 0.0
    for poly in me.polygons:
        p = model_b.panels[model_b.order[attr.data[poly.index].value]]
        D = p.asm(t) @ lay["prints"][p.piece].inverted()
        for vi in poly.vertices:
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
    return worst


worst = max(rig_error(t) for t in (40.0, 100.0, 160.0, 180.0))
assert worst < 0.05, worst
print(f"rig matches within {worst:.4f} mm")

# ---- zig-zag bites: the centre crease, or the creases either side
for faces, at, ok in ((1, "CENTRE", True), (2, "CENTRE", True), (2, "PAIR", True),
                      (1, "PAIR", False)):
    st.mechs.clear()
    z = add("VFOLD")
    z.shape, z.faces_n, z.bite, z.bite_at, z.bite_len = "ZIGZAG", faces, True, at, 15.0
    M = model()
    bites = [n for n in M.panels if ".Bite" in n and n[-1] in "LR"]
    if ok:
        assert len(bites) == (2 if at == "CENTRE" else 4), (faces, at, bites)
    else:
        assert not bites and any("two faces" in w for w in M.warnings), M.warnings
print("zig-zag bites: centre, or mirrored either side")

# ---- a jack in the box glued by tabs
st.mechs.clear()
j = add("JACK", variant="FLAT")
assert j.jack_tabs
M = model()
assert not M.warnings, M.warnings
assert f"Jack{j.uid}B.TabL" in M.panels and f"Jack{j.uid}B.L" not in M.panels
j.jack_tabs = False  # (as made before: its flat body)
M = model()
assert f"Jack{j.uid}B.L" in M.panels
print("jack in the box: tabs, or its flat body")

addon.unregister()
print("V991 OK")
