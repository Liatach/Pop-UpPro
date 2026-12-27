"""v0.99: pop-ups standing in a flap's gully (between the flap and its page,
the flap's hinge their spine), rising as the flap is pulled with the spread
open; a stale or missing pull test shows; a row of flaps is hinged at the
bottom so neither hides the other."""
# families: flaps, hosts, animation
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


def add(kind, variant="", host=0):
    kw = dict(kind=kind, variant=variant)
    if host:
        kw["host"] = host
    assert bpy.ops.popup.add(**kw) == {"FINISHED"}, kw
    return st.mechs[-1].uid


def mech(uid):
    return next(m for m in st.mechs if m.uid == uid)


fu = add("FLAP")
f = mech(fu)
f.hinge, f.x, f.y, f.width, f.length = "RIGHT", 95.0, 40.0, 70.0, 55.0
vu = add("VFOLD", host=fu)
assert mech(vu).host_uid == fu and mech(vu).glue < 30.0  # (fitted to the flap)
bu = add("BOX", host=fu)
mech(bu).y, mech(bu).width = 4.0, 20.0
assert bpy.ops.popup.build() == {"FINISHED"}
model = build.rebuild(sc, force=True)
assert not model.warnings, model.warnings
assert sorted(model.flaps[fu]["gully"]) == sorted([vu, bu])


def nrm(name, t):
    return (model.panels[name].asm(t).to_3x3() @ Vector((0, 0, 1))).normalized()


def ang(a, b, t):
    return math.degrees(nrm(a, t).angle(nrm(b, t)))


halves = [n for n in model.order if n.startswith(f"VFold{vu}.Half")]
assert len(halves) == 2
# closed gully (not pulled, or the card not open): the V-fold lies flat
model.pull[fu] = 0.0
assert ang(halves[0], "Page.R", 180.0) < 2.0 or ang(halves[0], "Page.R", 180.0) > 178.0
model.pull[fu] = 1.0
assert ang(halves[0], "Page.R", 120.0) < 2.0 or ang(halves[0], "Page.R", 120.0) > 178.0
# pulled with the spread open: it stands up between the flap and the page
a = ang(halves[0], halves[1], 180.0)
assert 20.0 < a < 175.0, a
# its tabs ride the page and the flap
tabs = [n for n in model.order if n.startswith(f"VFold{vu}.Tab")]
assert {model.panels[n].parent for n in tabs} == {"Page.R", f"Flap{fu}.Flap"}
print("a V-fold and a box stand in the flap's gully, rising as it is pulled")

# ---- the rig follows (open x pull)
rig, card = st.rig, st.card
s = 1 / st.mm_per_unit
me = card.data
lay = build_layout(model)
st.keep_open = False
model = build.rebuild(sc, force=True)
rig["pop_close"] = 0.0


def rig_error(t, q):
    rig["pop_open"] = float(t)
    rig[f"pop_pull_{fu}"] = q
    model.pull[fu] = q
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


lay = build_layout(model)
worst = max(rig_error(t, q) for t in (90.0, 165.0, 180.0) for q in (0.0, 0.4, 1.0))
assert worst < 0.05, worst
print(f"rig matches over open x pull within {worst:.4f} mm")

# ---- the pull test button knows when it's missing or stale
assert pull_status(sc, fu) == "NONE"
st.anim_hold = 0.0
assert bpy.ops.popup.animate(mode="CYCLE") == {"FINISHED"}
assert pull_status(sc, fu) == "OK"
rig.animation_data.action.fcurves if False else None
sc.frame_set(sc.frame_start)
k = f'["pop_pull_{fu}"]'
rig[f"pop_pull_{fu}"] = 1.0
rig.keyframe_insert(k, frame=sc.frame_start + 2)  # (pulled while still shut)
assert pull_status(sc, fu) == "STALE"
print("pull test status: none / ok / stale")

# ---- the panels draw for things in a gully, and offer the flap as a host
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_stub import draw  # noqa: E402
from popup_pro import props as _props, ui  # noqa: E402
st.active = next(i for i, x in enumerate(st.mechs) if x.uid == vu)
for c in [c for c in ui.classes if hasattr(c, "draw") and "_UL_" not in c.__name__
          and c is not ui.POPUP_MT_add]:
    try:
        if not hasattr(c, "poll") or c.poll(bpy.context):
            draw(c)
    except Exception as ex:
        raise AssertionError(f"{c.__name__}: {ex}")
items = _props.host_items(mech(vu), bpy.context)
assert any(i[0] == str(fu) for i in items)
st.active = next(i for i, x in enumerate(st.mechs) if x.uid == fu)
log = draw(ui.POPUP_PT_card)  # (up with the card's own sliders)
assert any(e[1] == "operator" and e[2][0] == "popup.animate_pull" for e in log)

# ---- a row of flaps comes hinged at the bottom
ru = add("FLAP", "ROW")
assert mech(ru).hinge == "BOTTOM"
addon.unregister()
print("V99 GULLY OK")
