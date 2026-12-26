"""v0.99.24: card that comes out through slits: a growing picture (Birmingham
87), one that appears out of nowhere (88) and a venetian blind (93)."""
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
from popup_pro.core.layout import build_layout  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
st.keep_open = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def rig_error(M, lay, uid, t, q):
    """How far the rig's card is from the solver's, in mm."""
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    rig["pop_open"] = float(t)
    rig[f"pop_pull_{uid}"] = q
    M.pull[uid] = q
    rig.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = card.evaluated_get(dg).data
    attr = me.attributes["pop_panel"]
    worst = 0.0
    for poly in me.polygons:
        p = M.panels[M.order[attr.data[poly.index].value]]
        D = p.asm(t) @ lay["prints"][p.piece].inverted()
        for vi in poly.vertices:
            worst = max(worst, (ev.vertices[vi].co - (D @ (me.vertices[vi].co / s)) * s).length / s)
    return worst


def out(M, uid, name, q):
    """How much of a slat is above the page, along the pull."""
    M.pull[uid] = q
    P = M.panels[name]
    inv = M.panels["Page.R"].asm(M.tmax).inverted()
    pts = [inv @ P.asm(M.tmax) @ Vector((x, y, 0)) for x, y in P.polys[0]]
    lo, hi = min(pts, key=lambda p: p.x), max(pts, key=lambda p: p.x)
    if hi.z <= 0:
        return 0.0
    if lo.z >= 0:
        return hi.x - lo.x
    return (hi.x - lo.x) * hi.z / (hi.z - lo.z)


def check(uid, tag):
    R = build.rebuild(sc, force=True) if st.rig is not None else None
    if R is None:
        bpy.ops.popup.build()
        R = build.rebuild(sc, force=True)
    assert not st.warnings, (tag, [w.text for w in st.warnings])
    lay = build_layout(R)
    for t in (180.0, 150.0):
        for q in (0.0, 0.5, 1.0):
            e = rig_error(R, lay, uid, t, q)
            assert e < 0.05, (tag, t, q, e)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))


# the growing picture, and the one that starts out of sight
for show, at_rest, pulled in ((10.0, 10.0, 50.0), (-15.0, 0.0, 25.0)):
    st.mechs.clear()
    bpy.ops.popup.add(kind="PULLSLIDE")
    m = st.mechs[-1]
    m.slide_style, m.x, m.slide_h, m.slide_travel, m.slide_show = "EXTEND", 70.0, 24.0, 40.0, show
    M = model()
    assert not M.warnings, M.warnings
    name = f"Grow{m.uid}.Art"
    assert abs(out(M, m.uid, name, 0.0) - at_rest) < 0.1, out(M, m.uid, name, 0.0)
    assert abs(out(M, m.uid, name, 1.0) - pulled) < 0.1, out(M, m.uid, name, 1.0)
    check(m.uid, show)
    print(f"out at rest {at_rest:.0f} mm, pulled {pulled:.0f} mm")

# the blind: every slat hidden, then each right across its band
st.mechs.clear()
bpy.ops.popup.add(kind="PULLSLIDE")
m = st.mechs[-1]
m.slide_style, m.x, m.slide_w, m.slide_h, m.slide_dir = "BLINDS", 70.0, 40.0, 48.0, "TOP"
m.y = 90.0
M = model()
assert not M.warnings, M.warnings
slats = [n for n in M.order if n.startswith(f"Slat{m.uid}_") and n.endswith(".Art")]
assert len(slats) == 4
for n in slats:
    for q, z_sign in ((0.0, -1), (1.0, 1)):
        M.pull[m.uid] = q
        inv = M.panels["Page.R"].asm(M.tmax).inverted()
        zs = [(inv @ M.panels[n].asm(M.tmax) @ Vector((x, y, 0))).z for x, y in
              M.panels[n].polys[0]]
        assert (max(zs) <= 1e-4) if z_sign < 0 else (max(zs) > 0.2), (n, q, zs)
check(m.uid, "blind")
m.slide_dir, m.slide_w = "SIDE", 48.0
m.slide_h = 40.0
assert not model().warnings, model().warnings
check(m.uid, "upright slats")
print("venetian blind: 4 slats, hidden then across their bands")

addon.unregister()
print("V9924 SLITS OK")
