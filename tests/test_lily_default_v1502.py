"""The ready-made lily bouquet: Spread 1.618, and a movement with no jumps.
# families: lily
"""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import popup_pro  # noqa: E402
from popup_pro.core import lilysolve as ls  # noqa: E402

popup_pro.register()
st = bpy.context.scene.popup
bpy.ops.popup.add(kind="BOUQUET")
m = st.mechs[-1]
assert abs(m.lily_spread - 1.618) < 1e-4
key = ls._key(40.0, 0.35, m.lily_spread * 40.0, 1, ls.DEFAULT_TS, 0.42, 0.4)
assert key in ls._CACHE, "the default movement should come ready made"
b, ts, xs, _ = ls._CACHE[key]
out = [b.geom(x)["out"] for x in xs]
steps = [float(np.linalg.norm(c - a, axis=-1).max()) for a, c in zip(out, out[1:])]
assert max(steps) < 10.0, steps
assert max(sum(b.strain(x, t)) for x, t in zip(xs, ts)) < 1.5
print("V1502 LILY DEFAULT OK", round(max(steps), 1))
