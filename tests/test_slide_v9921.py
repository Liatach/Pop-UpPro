"""v0.99.21: the pull-strip slide (Birmingham 84): a window in a page with a
strip under it that swaps one picture for another."""
# families: flaps, export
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
from popup_pro.core.base import poly_area  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def paper(M, name, at):
    """Whether panel name has paper at a point of its pattern."""
    return any(all((q[i][0] - q[i - 1][0]) * (at[1] - q[i - 1][1]) -
                   (q[i][1] - q[i - 1][1]) * (at[0] - q[i - 1][0]) > 0 for i in range(len(q)))
               for q in M.panels[name].polys)


def area(M):
    return sum(abs(poly_area(q)) for n in ("Page.L", "Page.R") for q in M.panels[n].polys)


bare = area(model())
for side, way, x, y in (("R", "SIDE", 80.0, 100.0), ("L", "SIDE", 80.0, 100.0),
                        ("R", "TOP", 70.0, 140.0), ("L", "BOTTOM", 70.0, 70.0)):
    st.mechs.clear()
    assert bpy.ops.popup.add(kind="PULLSLIDE") == {"FINISHED"}
    m = st.mechs[-1]
    m.side, m.slide_dir, m.x, m.y = side, way, x, y
    M = model()
    assert not M.warnings, (side, way, M.warnings)
    W = M.W
    sx = -1.0 if side == "L" else 1.0
    page = "Page.L" if side == "L" else "Page.R"
    assert abs(bare - area(M) - 900.0) < 1.0, bare - area(M)  # (a 30 mm window)
    assert not paper(M, page, (sx * x + 0.013, y + 0.017))
    strip = f"Slide{m.uid}.Strip"
    S = M.panels[strip]
    pdir = {"SIDE": Vector((sx, 0, 0)), "TOP": Vector((0, 1, 0)),
            "BOTTOM": Vector((0, -1, 0))}[way]
    travel = M.slides[m.uid]["travel"]
    assert abs(travel - 34.0) < 1e-6
    for t in (M.tmax, M.tmax - 8.0):
        inv = M.panels[page].asm(t).inverted()
        got = []
        for q in (0.0, 1.0):
            M.pull[m.uid] = q
            got.append(inv @ S.asm(t) @ Vector((0.0, 0.0, 0.0)))
            # always under the page, its printed face up, and behind the window
            assert got[-1].z < 0.0
            assert (inv @ S.asm(t)).to_3x3().col[2].z > 0.999
            local = (inv @ S.asm(t)).inverted() @ Vector((sx * x, y, got[-1].z))
            assert paper(M, strip, (local.x + 0.013, local.y + 0.017)), (q, t)
        d = got[1] - got[0]
        if t == M.tmax:
            assert (d - travel * pdir).length < 1e-3, d
    # both pictures' outlines are on the strip, one window-and-travel apart
    a, b = M.marks[f"Slide{m.uid}"]
    assert abs((a[0][0] - b[0][0]) - travel) < 1e-6
    build.rebuild(sc, force=True) if st.rig is not None else bpy.ops.popup.build()
    assert not st.warnings, [w.text for w in st.warnings]
    assert f"pop_pull_{m.uid}" in st.rig
    print(f"{side} {way}: window cut, strip slides {travel:.0f} mm under it")

# a pull test keys it, and the sheet prints where the pictures go
m = st.mechs[-1]
assert bpy.ops.popup.animate_pull(uid=m.uid) == {"FINISHED"}
with tempfile.TemporaryDirectory() as td:
    export_svg.export(sc, os.path.join(td, "s.svg"))
    text = "".join(open(os.path.join(td, f)).read() for f in os.listdir(td))
    assert "strip" in text
print("pull test keyed, sheets written")

# said when it can't work
st.mechs.clear()
bpy.ops.popup.add(kind="PULLSLIDE")
m = st.mechs[-1]
m.x = 30.0
assert any("reaches past the spine" in w for w in model().warnings), model().warnings
m.x = model().W - 20.0
assert any("guide strap" in w for w in model().warnings), model().warnings
m.x, m.pivot_notch = 80.0, True
assert not model().warnings, model().warnings

addon.unregister()
print("V9921 SLIDE OK")
