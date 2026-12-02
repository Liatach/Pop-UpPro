"""v0.99.2: Tab Side for box folds and straps (outside tabs fold out, away
from the box, printed side up, and carry the art of the page they glue on),
and the backs of inside tabs printed with that art on the reverse sheet."""
# families: tabs, box, export
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import build, export_svg  # noqa: E402
from popup_pro.build import tab_art, tab_back_art  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


# ---- outside: the tabs lie past the strip's glue lines, and carry art
for kw in ({}, dict(slant=15.0), dict(peaks=2), dict(strap=True)):
    st.mechs.clear()
    assert bpy.ops.popup.add(kind="BOX") == {"FINISHED"}
    b = st.mechs[-1]
    for k, v in kw.items():
        setattr(b, k, v)
    M_in = model()
    b.tab_side = "OUT"
    M = model()
    assert not M.warnings, (kw, M.warnings)
    base = f"Box{b.uid}"
    carry, back = tab_art(M), tab_back_art(M)
    assert {f"{base}.TabA", f"{base}.TabB"} <= set(carry), (kw, carry)
    assert not back
    assert {f"{base}.TabA", f"{base}.TabB"} <= set(tab_back_art(M_in))
    for tab in ("TabA", "TabB"):
        for t in (60.0, 150.0, 180.0):
            P = M.panels[f"{base}.{tab}"]
            Pi = M_in.panels[f"{base}.{tab}"]
            pg = M.panels[P.parent].asm(t).inverted()

            def off(Q, pg=pg, t=t):  # (how far from the spine, on its page)
                return max(abs((pg @ Q.asm(t) @ Vector((x, y, 0.0))).x) for x, y in Q.polys[0])
            far, far_in = off(P), off(Pi)
            assert far > far_in + 3.0, (kw, tab, t, far, far_in)
print("box fold tabs outside: past the glue lines, carrying the page's art")

# ---- the rig follows
st.mechs.clear()
assert bpy.ops.popup.add(kind="BOX") == {"FINISHED"}
b = st.mechs[-1]
b.tab_side = "OUT"
st.keep_open = False
assert bpy.ops.popup.build() == {"FINISHED"}
mb = build.rebuild(sc, force=True)
from popup_pro.core.layout import build_layout  # noqa: E402
lay = build_layout(mb)
rig, card = st.rig, st.card
s = 1 / st.mm_per_unit
me = card.data
worst = 0.0
for t in (40.0, 90.0, 120.0):  # (near flat the rig lifts the strip off its tabs)
    rig["pop_open"] = t
    rig.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = card.evaluated_get(dg).data
    attr = me.attributes["pop_panel"]
    for poly in me.polygons:
        p = mb.panels[mb.order[attr.data[poly.index].value]]
        D = p.asm(t) @ lay["prints"][p.piece].inverted()
        for vi in poly.vertices:
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
assert worst < 0.05, worst
print(f"rig matches within {worst:.4f} mm")

# ---- inside tabs: the reverse sheet prints the page's art on their backs
b.tab_side = "IN"
build.rebuild(sc, force=True)
bpy.ops.popup.add_art()
img = bpy.data.images["Pop-up Art"]
w, h = img.size
px = np.zeros((h, w, 4), np.float32)
px[..., 1] = 1.0
px[..., 3] = 1.0
img.pixels.foreach_set(px.ravel())
img.update()
out = tempfile.mkdtemp()
files = export_svg.export(sc, os.path.join(out, "v992.svg"), include_reverse=True)
rev = [f for f in files if f.endswith("_reverse.svg")]
assert rev, files
assert any("clip_tabback_" in open(f).read() for f in rev)
print("inside tabs' backs printed on the reverse sheet")

# ---- 0.99.3: a box fold rolled up whole (like a stand-up's rolled tail)
st.mechs.clear()
assert bpy.ops.popup.add(kind="BOX") == {"FINISHED"}
b = st.mechs[-1]
b.box_roll = True
M = model()
assert not M.warnings, M.warnings
base = f"Box{b.uid}"
for n in ("Floor", "Wall", "Close"):
    assert f"{base}.{n}" in M.panels, n
assert f"{base}.TabA" not in M.panels and f"{base}.TabB" not in M.panels
a_, b_ = b.height, b.depth
for t in (20.0, 90.0, 170.0):
    P = M.panels
    # the loop closes: wall up to A where the top starts, floor from B
    assert (P[f"{base}.Wall"].asm(t) @ Vector((2 * a_ + 2 * b_, 0, 0))
            - P[f"{base}.AC"].asm(t) @ Vector((0, 0, 0))).length < 0.5
    assert (P[f"{base}.Floor"].asm(t) @ Vector((a_ + b_, 0, 0))
            - P[f"{base}.CB"].asm(t) @ Vector((a_ + b_, 0, 0))).length < 0.5
b.slant = 10.0
M = model()
assert f"{base}.TabA" in M.panels and any("rolls up" in w for w in M.warnings)
print("box fold rolled up whole")

addon.unregister()
print("V992 TABS OK")
