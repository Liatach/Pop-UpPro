"""v0.98: flaps work with the spread open (their pull fades out short of
fully open, so a pulled flap is folded back down before the card closes on
it), the movement test pulls them while it holds open, the pull strip runs
under the page clear of its thickness, and two new flaps: flaps in a row
lifted by one pull strip, and a deck chair flap (a broad strip standing as
a second plane)."""
# families: flaps, animation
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

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def add(kind, variant=""):
    assert bpy.ops.popup.add(kind=kind, variant=variant) == {"FINISHED"}
    return st.mechs[-1].uid


def mech(uid):
    return next(m for m in st.mechs if m.uid == uid)


u1 = add("FLAP")
mech(u1).hinge, mech(u1).y, mech(u1).x = "RIGHT", 150.0, 85.0
u2 = add("FLAP", "ROW")
mech(u2).hinge, mech(u2).y, mech(u2).x = "RIGHT", 85.0, 85.0
u3 = add("FLAP", "DECK")
mech(u3).hinge, mech(u3).y, mech(u3).x = "RIGHT", 15.0, 85.0
assert mech(u2).flaps == 2 and mech(u3).strip > 30.0
assert bpy.ops.popup.build() == {"FINISHED"}
assert not st.warnings, st.warnings
model = build.rebuild(sc, force=True)
assert not model.warnings, model.warnings
assert model.flaps[u2]["count"] == 2
rig, card = st.rig, st.card
s = 1 / st.mm_per_unit
me = card.data
lay = build_layout(model)


def nrm(name, t):
    return (model.panels[name].asm(t).to_3x3() @ Vector((0, 0, 1))).normalized()


def lift(name, t):  # (from its page)
    return math.degrees(nrm(name, t).angle(nrm("Page.R", t)))


# ---- the pull acts only with the spread open
for u in (u1, u2, u3):
    model.pull[u] = 1.0
for t in (60.0, 120.0, 145.0):
    assert lift(f"Flap{u1}.Flap", t) < 1.0, t  # (folded down on its page)
assert lift(f"Flap{u1}.Flap", 180.0) > 140.0
assert 30.0 < lift(f"Flap{u1}.Flap", 160.0) < 140.0  # (on its way)
# both flaps on the one strip lift together
assert abs(lift(f"Flap{u2}.Flap", 180.0) - lift(f"Flap{u2}_2.Flap", 180.0)) < 0.5
# the deck chair's strip stands as a second plane
assert 20.0 < lift(f"Pull{u3}.Link", 180.0) < 160.0
print("flaps work with the spread open; two on one strip lift together")

# ---- the strip under the page clears the page's thickness (both ways)
th = st.paper_thickness
for name in (f"Pull{u1}.Under", f"Pull{u2}.Under", f"Pull{u2}_2.Join"):
    p = model.panels[name]
    zs = [(p.asm(180.0) @ Vector((x, y, 0))).z for poly in p.polys for x, y in poly]
    assert max(zs) < -2 * th + 1e-6, (name, max(zs))
print("pull strips run under the page, clear of it")


# ---- the rig follows the model over open x pull
def rig_error(t, q):
    rig["pop_open"] = float(t)
    for u in (u1, u2, u3):
        rig[f"pop_pull_{u}"] = q
        model.pull[u] = q
    rig.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = card.evaluated_get(dg).data
    attr = me.attributes["pop_panel"]
    worst = 0.0
    for poly in me.polygons:
        p = model.panels[model.order[attr.data[poly.index].value]]
        D = p.asm(t) @ lay["prints"][p.piece].inverted()
        for vi in poly.vertices:
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
    return worst


st.keep_open = False
model = build.rebuild(sc, force=True)
rig["pop_close"] = 0.0
worst = max(rig_error(t, q) for t in (90.0, 155.0, 165.0, 180.0) for q in (0.0, 0.6, 1.0))
assert worst < 0.05, worst
print(f"rig matches over open x pull within {worst:.4f} mm")

# ---- the movement test works the flaps while it holds open
st.anim_hold = 0.0
assert bpy.ops.popup.animate(mode="CYCLE") == {"FINISHED"}
n_open = round(st.anim_open * sc.render.fps)
f_open = sc.frame_start + n_open
mid = f_open + n_open // 2
sc.frame_set(mid)
assert abs(rig["pop_open"] - min(st.anim_to, st.open_max)) < 1e-3
assert rig[f"pop_pull_{u1}"] > 0.99, rig[f"pop_pull_{u1}"]
sc.frame_set(f_open)
assert rig[f"pop_pull_{u2}"] < 1e-3
sc.frame_set(sc.frame_end)
assert rig["pop_open"] < 1e-3 and rig[f"pop_pull_{u3}"] < 1e-3
print("the movement test holds open while the flaps are pulled")

addon.unregister()
print("V98 FLAPS OK")
