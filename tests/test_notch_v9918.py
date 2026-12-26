"""v0.99.18: windows stepped out or each at its own distance from the axle, and
a thumb notch in the page edge for a disc behind the page."""
# families: pivots, export
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build, export_svg  # noqa: E402
from popup_pro.core.base import poly_area  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def covered(P, at):
    """Whether there is paper of panel P at a point."""
    return any(all((q[i][0] - q[i - 1][0]) * (at[1] - q[i - 1][1]) -
                   (q[i][1] - q[i - 1][1]) * (at[0] - q[i - 1][0]) > 0 for i in range(len(q)))
               for q in P.polys)


def area(P):
    return sum(abs(poly_area(q)) for q in P.polys)


W = model().W
bare = area(model().panels["Page.R"])
assert bpy.ops.popup.add(kind="PIVOT") == {"FINISHED"}
p = st.mechs[-1]
p.face, p.img_w, p.pic_x, p.pic_y, p.pivot_behind = "Page.R", 80.0, 0.0, 110.0, True
p.pivot_windows, p.pivot_win_w, p.pivot_win_h = 3, 8.0, 6.0
ax = p.pic_x + 0.5 * W  # (X is from the page's middle)


def middles(radii):
    """Each window's middle is a hole, and nothing else was cut."""
    M = model()
    assert not M.warnings, M.warnings
    P = M.panels["Page.R"]
    for k, r in enumerate(radii):
        a = 2.0 * math.pi * k / 3 + 0.5 * math.pi
        for dr, hole in ((0.0, True), (-4.5, False), (4.5, False)):  # (6 mm high)
            at = (ax + (r + dr) * math.cos(a) + 0.013, p.pic_y + (r + dr) * math.sin(a) + 0.017)
            assert covered(P, at) != hole, (k, r, dr, at)
    assert abs(bare - area(P) - 3 * 48.0) < 1.0, bare - area(P)


middles([24.8] * 3)
p.pivot_win_place, p.pivot_win_step = "STEP", 5.0
middles([19.8, 24.8, 29.8])  # (spread about the usual distance)
p.pivot_win_r = 18.0
middles([18.0, 23.0, 28.0])  # (from the first one's)
p.pivot_win_step = -3.0
p.pivot_win_r = 26.0
middles([26.0, 23.0, 20.0])  # (negative: inwards)
p.pivot_win_r = 18.0
p.pivot_win_place = "EACH"
p.pivot_win_r2, p.pivot_win_r3 = 30.0, 22.0
middles([18.0, 30.0, 22.0])  # (0: Out From Axle)
p.pivot_win_r3 = 60.0
assert any("past the disc's edge" in w for w in model().warnings), model().warnings
p.pivot_win_place, p.pivot_win_r, p.pivot_windows = "EVEN", 0.0, 3
print("windows stepped out and set one by one")

# the notch: a half-round out of the nearest edge, the disc's rim showing in it
p.pic_x = 0.5 * W - 45.0  # (the axle 45 mm in from the right edge)
ax = p.pic_x + 0.5 * W
before = area(model().panels["Page.R"])
p.pivot_notch = True
M = model()
assert not M.warnings, M.warnings
P = M.panels["Page.R"]
half = 0.5 * math.pi * 12.0 ** 2
assert abs(before - area(P) - half) < 0.02 * half, before - area(P)
assert not covered(P, (W - 5.0, p.pic_y + 0.01)) and covered(P, (W - 15.0, p.pic_y + 0.01))
# nearer the bottom edge than the side: there instead
p.pic_x, p.pic_y = 0.0, 45.0
ax = 0.5 * W
P = model().panels["Page.R"]
assert not covered(P, (ax + 0.01, 5.0)) and covered(P, (W - 5.0, 45.0))
# too far in, or too near
p.pic_y = 110.0
assert any("doesn't reach the thumb notch" in w for w in model().warnings), model().warnings
p.pic_x = 0.5 * W - 18.0
assert any("notch uncovers the hub" in w for w in model().warnings), model().warnings
p.pic_x, p.pivot_win_at, p.pivot_win_r = 0.5 * W - 45.0, -90.0, 34.0
assert any("into the thumb notch" in w for w in model().warnings), model().warnings
p.pivot_win_at, p.pivot_win_r = 0.0, 0.0
print("thumb notch in the nearest edge")

# built, and on the print sheets
assert bpy.ops.popup.build() == {"FINISHED"}
build.rebuild(sc, force=True)
assert not st.warnings, st.warnings
out = tempfile.mkdtemp()
assert export_svg.export(sc, os.path.join(out, "n.svg"), content="CUT")

addon.unregister()
print("V9918 NOTCH OK")
