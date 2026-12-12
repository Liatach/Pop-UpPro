"""Work out the default lily bouquet's movement and keep it with the add-on
(popup_pro/core/lily_default.npz), so adding one is instant and any new
settings have a stand-in while they are worked out. Run after changing the
solver or the bouquet's defaults."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "popup_pro", "core"))
import numpy as np  # noqa: E402

import lilysolve as L  # noqa: E402

args = (40.0, 0.35, 60.0, 1, tuple(L.DEFAULT_TS), 0.42, 0.4)
b, ts, xs, cs = L._work(*args)
np.savez_compressed(os.path.join(ROOT, "popup_pro", "core", "lily_default.npz"),
                    key=np.array(repr(L._key(*args))), xs=xs)
print("saved", xs.shape, max(sum(b.strain(x, t)) for x, t in zip(xs, ts)))
