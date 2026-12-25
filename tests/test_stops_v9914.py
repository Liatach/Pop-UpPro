"""v0.99.14: a flap's Guide Strap and Stops: a strap glued under the page over
the pull strip, and ears on the strip that meet it at rest and at full pull."""
# families: flaps
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
st = bpy.context.scene.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


# (hinge, side, x, y): pulled to the top edge, and to each outer edge
for hinge, side, x, y in (("TOP", "R", 50.0, 120.0), ("BOTTOM", "R", 50.0, 100.0),
                          ("RIGHT", "L", 60.0, 20.0)):
    st.mechs.clear()
    assert bpy.ops.popup.add(kind="FLAP") == {"FINISHED"}
    f = st.mechs[-1]
    f.hinge, f.side, f.x, f.y = hinge, side, x, y
    plain = model()
    f.pull_stops = True
    M = model()
    assert M.warnings == plain.warnings, (hinge, M.warnings)
    uid = f.uid
    under, bridge = M.panels[f"Pull{uid}.Under"], M.panels[f"Strap{uid}.Bridge"]
    assert len(under.polys) == 5, under.polys
    travel = M.flaps[uid]["travel"]
    t = M.tmax

    def along(P, poly, q):
        """A polygon's extent along the pull, in mm from the card's frame."""
        M.pull[uid] = q
        page = M.panels["Page.L" if side == "L" else "Page.R"].asm(t)
        d = {"TOP": Vector((0, 1, 0)), "BOTTOM": Vector((0, -1, 0)),
             "RIGHT": Vector((1, 0, 0)), "LEFT": Vector((-1, 0, 0))}[hinge]
        xs = [(page.inverted() @ P.asm(t) @ Vector((u, v, 0.0))).dot(d) for u, v in poly]
        return min(xs), max(xs)

    strap = along(bridge, bridge.polys[0], 0.0)
    behind, ahead = under.polys[1], under.polys[3]
    # at rest the ear ahead touches the strap's far side; at full pull the ear
    # behind touches its near side; neither goes through
    assert abs(along(under, ahead, 0.0)[0] - strap[1]) < 0.05, (hinge, strap)
    assert abs(along(under, behind, 1.0)[1] - strap[0]) < 0.05, (hinge, strap)
    for q in (0.0, 0.25, 0.5, 0.75, 1.0):
        assert along(under, behind, q)[1] <= strap[0] + 0.05, (hinge, q)
        assert along(under, ahead, q)[0] >= strap[1] - 0.05, (hinge, q)
    # the ears are wider than the channel, the strip narrower
    ys = [v for u, v in behind] + [v for u, v in ahead]
    inner = max(abs(v) for u, v in bridge.polys[0])
    assert max(abs(v) for v in ys) > inner > 0.5 * float(f.to_dict()["strip"]), (ys, inner)
    assert abs(along(under, behind, 1.0)[0] - along(under, behind, 0.0)[0] - travel) < 0.05
    print(f"strap and stops, hinge {hinge}: travel {travel:.1f} mm")

# no room by the edge: says so, and no strap
st.mechs.clear()
assert bpy.ops.popup.add(kind="FLAP") == {"FINISHED"}
f = st.mechs[-1]
f.y, f.pull_stops = 180.0, True
M = model()
assert any("no room for a guide strap" in w for w in M.warnings), M.warnings
assert not [n for n in M.order if n.startswith("Strap")]
print("no room: said so")

addon.unregister()
print("V9914 STOPS OK")
