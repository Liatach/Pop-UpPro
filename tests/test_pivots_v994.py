"""v0.99.4: pivots, a disc turning on a face held by a paper hub (a hub
with arms and a cap, or a four pac-man paper fastener), worked by its Turn
slider with the spread open; paste-ons glued on its disc turn with it."""
# families: pivots, animation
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
from popup_pro.ops import pull_status  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def add(kind, **kw):
    assert bpy.ops.popup.add(kind=kind, **kw) == {"FINISHED"}, (kind, kw)
    return st.mechs[-1]


a = add("PIVOT")
a.pic_x, a.pic_y, a.img_w = -10.0, 140.0, 70.0
a.pivot_handle, a.pic_turn, a.pivot_window = 18.0, -90.0, True
b = add("PIVOT")
b.pic_x, b.pic_y, b.pivot_style = 0.0, 50.0, "FASTENER"
assert bpy.ops.popup.build() == {"FINISHED"}
st.active = next(i for i, m in enumerate(st.mechs) if m.uid == b.uid)
pc = add("PICTURE", host=b.uid)
pc.face = f"Pivot{b.uid}.Disc"
pc.pic_x, pc.pic_y, pc.img_w, pc.img_h = -6.0, 36.0, 12.0, 22.0
st.keep_open = False
assert bpy.ops.popup.build() == {"FINISHED"}
model = build.rebuild(sc, force=True)
assert not model.warnings, model.warnings
assert {f"Hub{a.uid}.Base", f"Hub{a.uid}.Arms", f"HubCap{a.uid}.Cap"} <= set(model.panels)
assert sum(n.startswith(f"Pac{b.uid}_") and n.endswith(".Tab") for n in model.panels) == 2
assert set(model.pivots) == {a.uid, b.uid}

# ---- it turns only with the spread open, as far as Turn
disc = model.panels[f"Pivot{a.uid}.Disc"]


def heading(p, t):
    v = p.asm(t).to_3x3() @ Vector((0.0, 1.0, 0.0))
    page = model.panels["Page.R"].asm(t).to_3x3().inverted() @ v
    return math.degrees(math.atan2(page.x, page.y))


model.pull[a.uid] = 1.0
assert abs(heading(disc, 90.0) - heading(disc, 120.0)) < 0.5  # (not turned yet)
assert abs(abs(heading(disc, 180.0) - heading(disc, 90.0)) - 90.0) < 0.5
# the hub stays put; the paste-on turns with its disc
model.pull[b.uid] = 1.0
hub = model.panels[f"Pac{b.uid}_3.Body"]
assert abs(heading(hub, 180.0) - heading(hub, 90.0)) < 0.5
pic = model.panels[f"Pic{pc.uid}.Face"] if f"Pic{pc.uid}.Face" in model.panels else \
    next(model.panels[n] for n in model.panels if n.startswith(f"Pic{pc.uid}."))
assert abs(abs(heading(pic, 180.0) - heading(pic, 90.0)) - 90.0) < 0.5
# a hole for the hub (and a window) cut in the disc
assert len(disc.polys) > 2
print("pivots turn with the spread open; the hub stays, a paste-on turns")

# ---- the rig follows
rig, card = st.rig, st.card
s = 1 / st.mm_per_unit
me = card.data
lay = build_layout(model)
worst = 0.0
for t, q in ((90.0, 1.0), (165.0, 0.5), (180.0, 1.0)):
    rig["pop_open"] = t
    for u in (a.uid, b.uid):
        rig[f"pop_pull_{u}"] = q
        model.pull[u] = q
    rig.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = card.evaluated_get(dg).data
    attr = me.attributes["pop_panel"]
    for poly in me.polygons:
        p = model.panels[model.order[attr.data[poly.index].value]]
        D = p.asm(t) @ lay["prints"][p.piece].inverted()
        for vi in poly.vertices:
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
assert worst < 0.05, worst
print(f"rig matches within {worst:.4f} mm")

# ---- the movement test turns it
assert pull_status(sc, a.uid) == "NONE"
st.anim_hold = 0.0
assert bpy.ops.popup.animate(mode="CYCLE") == {"FINISHED"}
assert pull_status(sc, a.uid) == "OK"
addon.unregister()
print("V994 PIVOTS OK")
