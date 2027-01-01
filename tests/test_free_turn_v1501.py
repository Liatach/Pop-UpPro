"""Parts glued to nothing (the lily's petals and tips) follow the solver at every
opening, not swinging wildly between the rig's tabulated values.
# families: lily rig
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import popup_pro  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

popup_pro.register()
sc = bpy.context.scene
st = sc.popup
st.keep_open = False  # (so the Open slider is the card's true angle)
bpy.ops.popup.add(kind="BOUQUET")
bpy.ops.popup.build()
rig = st.rig
M = Model(st.card_dict(), [m.to_dict() for m in st.mechs])
card = bpy.data.objects["Pop-up Card"]
for md in card.modifiers:
    if md.type == "SOLIDIFY":
        md.show_viewport = False
names = {g.index: g.name for g in card.vertex_groups}
by_panel = {}
for v in card.data.vertices:
    by_panel.setdefault(names[v.groups[0].group], []).append(v.index)
S = 0.1  # (the scene is in centimetres, the model in millimetres)
worst = (0.0, None, 0.0)
for t in (0.0, 2.0, 10.0, 24.0, 25.0, 25.5, 40.0, 57.0, 90.0, 180.0):
    rig["pop_open"] = t
    rig.update_tag()
    sc.frame_set(1)
    bpy.context.view_layer.update()
    me = card.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    for n, ids in by_panel.items():
        if "Lily" not in n:
            continue
        A = M.panels[n].asm(t)
        want = [A @ Vector((q[0], q[1], 0.0)) for poly in M.panels[n].polys for q in poly]
        for i in ids:
            g = (card.matrix_world @ me.vertices[i].co) / S
            d = min((w - g).length for w in want)
            if d > worst[0]:
                worst = (d, n, t)
assert worst[0] < 1.0, worst
print("V1501 FREE TURN OK", round(worst[0], 2))
