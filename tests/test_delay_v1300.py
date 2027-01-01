"""v1.3.0: delayed flaps (Birmingham 101)."""
# families: flaps, export
import math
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

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
st.keep_open = False

for side, n in (("R", 2), ("L", 3)):
    st.mechs.clear()
    bpy.ops.popup.add(kind="FLAP")
    m = st.mechs[-1]
    m.side, m.x, m.width, m.length, m.angle = side, (40.0, 34.0)[n - 2], 26.0, 30.0, 120.0
    m.hinge, m.y = ("RIGHT" if side == "R" else "LEFT"), 60.0
    st.card_width = 400.0
    m.flaps, m.flap_step, m.flap_delay, m.pull_stops = n, (52.0, 42.0)[n - 2], (3.0, 2.0)[n - 2], False
    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    lay = build_layout(R)
    bad = [w for w in st.warnings.split("\n") if w and "guide strap" not in w]
    assert not bad, (side, bad)
    names = [f"Flap{m.uid}.Flap"] + [f"Flap{m.uid}_{k}.Flap" for k in range(2, n + 1)]
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    pa = R.panels["Page." + side].asm

    def lift(name, t=180.0):
        M = pa(t).inverted() @ R.panels[name].asm(t)
        e = M.to_3x3() @ Vector((1.0, 0.0, 0.0))
        return math.degrees(math.atan2(e.z, -e.x if side == "R" else e.x))

    seen = []
    for q in (0.0, 0.1, 0.8, 1.0):
        R.pull[m.uid] = q
        rig[build.pull_prop(m.uid)] = q
        rig["pop_open"] = 180.0
        rig.update_tag()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = card.evaluated_get(dg).data
        worst, who = 0.0, None
        for poly in me.polygons:
            p = R.panels[R.order[attr.data[poly.index].value]]
            D = p.asm(180.0) @ lay["prints"][p.piece].inverted()
            for vi in poly.vertices:
                e = (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s
                if e > worst:
                    worst, who = e, p.name
        assert worst < 1.0, (side, q, worst, who)
        seen.append([lift(x) for x in names])
    # the first leads; each next one still flat when the one before is moving
    low = seen[1]
    assert low[0] > 8.0 and all(a < 0.5 for a in low[1:]), (side, low)
    assert all(a > b + 8.0 for a, b in zip(seen[2], seen[2][1:])), (side, seen[2])
    assert all(abs(a - 120.0) < 1.0 for a in seen[3]), (side, seen[3])  # all reach Lift
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(side, n, "flaps lift one after another, rig follows", [round(a) for a in seen[3]])

# the windows leave 5 mm or more of strip either side
under = R.panels[f"Pull{m.uid}.Under"]
rails = [max(y for _, y in q) - min(y for _, y in q) for q in under.polys
         if max(x for x, _ in q) - min(x for x, _ in q) > 60.0]
assert len(rails) >= 2 and min(rails[:2]) >= 5.0, rails

# flaps are never stacked: a tiny Step is opened out, and they close up to fit
# rather than one being dropped
for step, count in ((1.0, 2), (0.0, 3)):
    st.mechs.clear()
    bpy.ops.popup.add(kind="FLAP")
    m = st.mechs[-1]
    m.side, m.hinge, m.x, m.y, m.length, m.flaps, m.flap_step = \
        "R", "RIGHT", 40.0, 60.0, 30.0, count, step
    R = build.rebuild(sc, force=True)
    flaps = [R.panels[n] for n in R.order if n.startswith("Flap") and n.endswith(".Flap")]
    at = sorted((R.panels["Page.R"].asm(180.0).inverted() @ p.asm(180.0).translation).x
                for p in flaps)
    assert len(at) == count and all(b - a > 15.0 for a, b in zip(at, at[1:])), (step, at)
print("catch strip strong, flaps kept apart")

addon.unregister()
print("V1300 DELAY OK")
