"""v0.99.22: several windows on one slide, with one sheet behind (Birmingham 85)."""
# families: flaps, export
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.core.base import poly_area  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
st = bpy.context.scene.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def area(M):
    return sum(abs(poly_area(q)) for n in ("Page.L", "Page.R") for q in M.panels[n].polys)


bare = area(model())
bpy.ops.popup.add(kind="PULLSLIDE")
m = st.mechs[-1]
m.x, m.y, m.slide_w, m.slide_h = 55.0, 100.0, 15.0, 18.0
m.slide_cols, m.slide_rows = 2, 2
M = model()
assert not M.warnings, M.warnings
assert abs(bare - area(M) - 4 * 15.0 * 18.0) < 1.0
assert len(M.marks[f"Slide{m.uid}"]) == 8  # two pictures for each window
assert f"Strap{m.uid}b.Bridge" in M.panels  # the sheet's back strap
# no second picture lands on another window's first
boxes = []
for g in M.marks[f"Slide{m.uid}"]:
    xs, ys = [p[0] for p in g], [p[1] for p in g]
    boxes.append((min(xs), max(xs), min(ys), max(ys)))
for i, a in enumerate(boxes):
    for b in boxes[i + 1:]:
        assert min(a[1], b[1]) - max(a[0], b[0]) < 1e-6 or \
            min(a[3], b[3]) - max(a[2], b[2]) < 1e-6, (a, b)
bpy.ops.popup.build()
assert not st.warnings, [w.text for w in st.warnings]
m.slide_gap = 4.0
assert any("runs into the next" in w for w in model().warnings), model().warnings

addon.unregister()
print("V9922 SLIDES OK")
