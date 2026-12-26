"""v0.99.19: the movement test can turn the card like a page: shut with one
page on the table, open, and shut with the other."""
# families: ui_draw
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
assert bpy.ops.popup.build() == {"FINISHED"}
st.mechs.clear()
assert bpy.ops.popup.add(kind="VFOLD") == {"FINISHED"}
build.rebuild(sc, force=True)
rig = st.rig


def pages(f):
    """Where the left and right pages point from the spine at a frame."""
    sc.frame_set(f)
    bpy.context.view_layer.update()
    ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = []
    for name, x in (("Page.L", -40.0), ("Page.R", 40.0)):
        pb, bone = ev.pose.bones[name], ev.data.bones[name]
        rest = Vector((x / st.mm_per_unit, 0.1, 0.0))
        out.append((ev.matrix_world @ pb.matrix @ bone.matrix_local.inverted() @ rest))
    return [v.xz.normalized() for v in out]


def near(v, x, z):
    return (v - Vector((x, z))).length < 0.08  # (paper keeps it a little open)


def animate(turn, mode="CYCLE"):
    st.anim_turn = turn
    assert bpy.ops.popup.animate(mode=mode) == {"FINISHED"}
    return sc.frame_start, sc.frame_end


# the usual test, as the card was (picture book): no extra root
f0, f1 = animate("NONE")
assert "pop_turn" not in rig.data.bones
L, R = pages(f0)
assert near(L, 0, 1) and near(R, 0, 1), (L, R)
print("plain test unchanged")

mid = st.anim_open * sc.render.fps
for hold in ("SYM", "RIGHT", "LEFT"):
    st.hold = hold
    build.rebuild(sc, force=True)
    for turn, was, then in (("LEFT", 1, -1), ("RIGHT", -1, 1)):
        f0, f1 = animate(turn)
        assert "pop_turn" in rig.data.bones
        L, R = pages(f0)
        assert near(L, was, 0) and near(R, was, 0), (hold, turn, L, R)  # shut on one side
        L, R = pages(f0 + int(mid))
        assert near(L, -1, 0) and near(R, 1, 0), (hold, turn, L, R)  # flat open
        L, R = pages(f1)
        assert near(L, then, 0) and near(R, then, 0), (hold, turn, L, R)  # shut on the other
        # the page on the table stays there while the other moves
        L, R = pages(f0 + int(mid) // 2)
        assert near((R if was > 0 else L), was, 0), (hold, turn, L, R)
        L, R = pages((f0 + int(mid) + f1) // 2 + 15)
        assert near((L if was > 0 else R), then, 0), (hold, turn, L, R)
print("turns both ways, whichever way the card opens")

# survives a rebuild; off again takes the root away
build.rebuild(sc, force=True)
L, R = pages(sc.frame_end)
assert near(L, 1, 0) and near(R, 1, 0), (L, R)
animate("NONE")
assert "pop_turn" not in rig.data.bones and "pop_flat" not in rig
print("kept through a rebuild, gone when off")

# a card that stands part open tips over while it is held, without a jump
st.hold, st.opens_to, st.anim_hold = "RIGHT", 90.0, 0.0
build.rebuild(sc, force=True)
f0, f1 = animate("LEFT")
last, worst = None, 0.0
for f in range(f0, f1 + 1):
    R = pages(f)[1]
    if last is not None:
        worst = max(worst, (R - last).length)
    last = R
assert worst < 0.2, worst
print("part-open card tips over smoothly")

addon.unregister()
print("V9919 TURN OK")
