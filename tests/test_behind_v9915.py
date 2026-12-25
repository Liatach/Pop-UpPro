"""v0.99.15: a pivot Behind the Page: the disc and its hub under a card page,
seen through a window cut in the page."""
# families: pivots
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build  # noqa: E402
from popup_pro.core.base import poly_area  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def card_area(M):
    return sum(abs(poly_area(q)) for n in ("Page.L", "Page.R") for q in M.panels[n].polys)


for face, style in (("Page.R", "HUB"), ("Page.L", "FASTENER")):
    st.mechs.clear()
    bare = model()
    assert bpy.ops.popup.add(kind="PIVOT") == {"FINISHED"}
    p = st.mechs[-1]
    p.face, p.pivot_style, p.img_w, p.pic_y = face, style, 60.0, 110.0
    p.pic_x = 0.0
    on = model()
    p.pivot_behind = True
    M = model()
    assert not M.warnings, (face, M.warnings)
    # the window: cut out of the page, not out of the disc
    cut = card_area(bare) - card_area(M)
    assert abs(cut - 120.0) < 1.0, cut  # (one window, 12 x 10 mm)
    assert abs(card_area(on) - card_area(bare)) < 1e-6
    # everything of it is under its page, at any opening and turn
    names = [n for n in M.order if M.panels[n].label.startswith(p.label)]
    assert len(names) >= 4, names
    for q in (0.0, 1.0):
        M.pull[p.uid] = q
        for t in (M.tmax, 90.0, 10.0):
            inv = M.panels[face].asm(t).inverted()
            for n in names:
                P = M.panels[n]
                zs = [(inv @ P.asm(t) @ Vector((x, y, 0.0))).z
                      for poly in P.polys for x, y in poly]
                assert max(zs) < -0.05, (face, n, t, q, max(zs))
    print(f"behind {face} ({style}): under the page, window {cut:.0f} mm²")

# the disc turns in the rig
assert bpy.ops.popup.build() == {"FINISHED"}
build.rebuild(sc, force=True)
assert not st.warnings, st.warnings

# across the spine, and on something that isn't a page
p = st.mechs[-1]
p.pic_x = 60.0 if p.face == "Page.L" else -60.0
assert any("crosses the spine" in w for w in model().warnings), model().warnings
st.mechs.clear()
assert bpy.ops.popup.add(kind="BOX") == {"FINISHED"}
box = st.mechs[-1]
assert bpy.ops.popup.add(kind="PIVOT", host=box.uid) == {"FINISHED"}
p = st.mechs[-1]
p.pivot_behind = True
if p.face not in ("Page.L", "Page.R"):
    assert any("behind it" in w for w in model().warnings), (p.face, model().warnings)
print("said when it can't go behind")

addon.unregister()
print("V9915 BEHIND OK")
