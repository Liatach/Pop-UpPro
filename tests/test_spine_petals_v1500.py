"""The lily bouquet's petals along the fold are cut shorter, so they clear the crease.
# families: lily
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import popup_pro  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

popup_pro.register()
st = bpy.context.scene.popup
bpy.ops.popup.add(kind="BOUQUET")
m = st.mechs[-1]
assert abs(m.lily_spine - 0.75) < 1e-6


def reach():
    """How far up the fold and out from it each petal tip piece reaches, laid flat."""
    M = Model(st.card_dict(), [m.to_dict()])
    out = {}
    for n, p in M.panels.items():
        if ".Q" in n:
            out[n] = max((x * x + y * y) ** 0.5 for poly in p.polys for x, y in poly)
    return out


short = reach()
m.lily_spine = 1.0
full = reach()
cut = [n for n in full if full[n] - short[n] > 1.0]
assert len(cut) == 4, cut
assert all(abs(full[n] - short[n]) < 1e-6 for n in full if n not in cut)
print("V1500 SPINE PETALS OK")
