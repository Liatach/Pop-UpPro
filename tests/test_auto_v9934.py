"""v0.99.34: strips the page works by itself, and the shutter scene
(Birmingham 116, 117, 119),
and the sawing blade (120)."""
# families: flaps, slots, export
import math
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

bpy.ops.popup.add(kind="PULLSLIDE")
m = st.mechs[-1]
uid = m.uid


def model(q=0.0):
    M = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
    M.pull[uid] = q
    return M


def on_page(M, piece, i, x, y, t):
    """A point of panel i of a piece, in the right page's frame at opening t."""
    name = M.pieces[f"Auto{uid}{piece}"].panels[i]
    return M.panels["Page.R"].asm(t).inverted() @ (M.panels[name].asm(t) @ Vector((x, y, 0.0)))


def length(M, piece):
    return max(q[0] for n in M.pieces[f"Auto{uid}{piece}"].panels
               for q in M.panels[n].polys[0])


# 116: the strip is drawn in by twice its glue's distance from the spine
m.slide_style = "AUTOSTRIP"
M = model()
assert not M.warnings, M.warnings
L = length(M, "Strip")
last = len(M.pieces[f"Auto{uid}Strip"].panels) - 1
end = [on_page(M, "Strip", last, L, 0.0, t).x for t in (0.0, 180.0)]
assert abs(end[0] - end[1] - 2 * m.auto_reach) < 0.05, end

# its flap turns as far as asked, the strip's end staying on it
m.slide_style = "AUTOFLAP"
for turn in (90.0, 130.0, 170.0):
    m.slide_turn = turn
    m.slide_h = 40.0
    M = model()
    assert not M.warnings, (turn, M.warnings)
    for t, want in ((0.0, 0.0), (180.0, turn)):
        d = on_page(M, "Flap", 0, 40.0, 0.0, t) - on_page(M, "Flap", 0, 0.0, 0.0, t)
        got = math.degrees(math.atan2(d.z, d.x))
        assert abs(got - want) < 0.5, (turn, t, got)
    L = length(M, "Strip")
    last = len(M.pieces[f"Auto{uid}Strip"].panels) - 1
    for t in (0.0, 90.0, 180.0):
        tip = on_page(M, "Strip", last, L, 0.0, t)
        a = on_page(M, "Flap", 0, 0.0, 0.0, t)
        u = (on_page(M, "Flap", 0, 40.0, 0.0, t) - a).normalized()
        off = (tip - a) - u * (tip - a).dot(u)
        assert off.length < 1.5, (turn, t, off.length)  # (bands are 3 mm)

# 117: the free end comes in and the piece bows up, its length kept
m.slide_style = "BOW"
m.slide_h = 40.0
M = model()
assert not M.warnings, M.warnings
n = len(M.pieces[f"Auto{uid}Bow"].panels)
step = 40.0 / n
for t, want in ((0.0, 40.0), (180.0, 40.0 - 2 * m.auto_reach)):
    a = on_page(M, "Bow", 0, 0.0, 0.0, t)
    b = on_page(M, "Bow", n - 1, n * step, 0.0, t)
    assert abs((b - a).x - want) < 0.05 and abs((b - a).z) < 0.05, (t, b - a)
top = max(on_page(M, "Bow", i, (i + 0.5) * step, 0.0, 180.0).z for i in range(n))
assert top > 8.0, top

# 119: the walls stand back as the shutters part; folded creases meet
m.slide_style = "SHUTTERS"
B = 0.5 * m.slide_w
for q in (0.0, 0.3, 0.7, 1.0):
    M = model(q)
    assert not M.warnings, M.warnings
    for i, x in enumerate((-2 * B, -B, B, 2 * B)):
        a = on_page(M, "Main", i, x, 0.0, 180.0)
        b = on_page(M, "Main", i + 1, x, 0.0, 180.0)
        assert (a - b).length < 0.6, (q, i, (a - b).length)
depth = [-on_page(model(q), "Main", 2, 0.0, 0.0, 180.0).z for q in (0.0, 1.0)]
assert depth[1] - depth[0] > B - 1.0, depth
gap = [on_page(model(q), "Main", 4, 2 * B, 0.0, 180.0).x
       - on_page(model(q), "Main", 0, -2 * B, 0.0, 180.0).x for q in (0.0, 1.0)]
assert gap[0] < 1.0 and abs(gap[1] - 2 * B) < 0.05, gap

for style in ("AUTOSTRIP", "AUTOFLAP", "BOW", "SHUTTERS"):
    m.slide_style = style
    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    assert not st.warnings, (style, st.warnings)
    if "pop_pull_%d" % uid in st.rig:  # (none left over from another style)
        del st.rig["pop_pull_%d" % uid]
    R = build.rebuild(sc, force=True)
    assert (build.pull_prop(uid) in st.rig) == (style == "SHUTTERS"), (style, "Pull slider")
    lay = build_layout(R)
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    for t, q in ((180.0, 0.0), (180.0, 0.6), (180.0, 1.0), (90.0, 1.0), (20.0, 0.5)):
        rig["pop_open"] = t
        if build.pull_prop(uid) in rig:
            rig[build.pull_prop(uid)] = q
        rig.update_tag()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = card.evaluated_get(dg).data
        R.pull[uid] = q
        worst = 0.0
        for poly in me.polygons:
            p = R.panels[R.order[attr.data[poly.index].value]]
            D = p.asm(t) @ lay["prints"][p.piece].inverted()
            for vi in poly.vertices:
                worst = max(worst, (ev.vertices[vi].co -
                                    (D @ (me.vertices[vi].co / s)) * s).length / s)
        assert worst < 0.6, (style, t, q, worst)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(style, "moves as it should, rig follows")

# 120: a saw through a box fold's face; the slot slides along the blade
st.mechs.clear()
bpy.ops.popup.add(kind="BOX")
box = st.mechs[-1].uid
bpy.ops.popup.add(kind="SLOT")
m = st.mechs[-1]
uid = m.uid
m.slot_run = "SAW"
for side, page, g in (("AC", "L", 30.0), ("CB", "R", 50.0)):
    m.face = f"Box{box}.{side}"
    m.pic_x, m.pic_y, m.img_w = 0.0, 10.0, 10.0
    m.slot_page, m.slot_strip = page, g
    M = model()
    assert not M.warnings, (side, M.warnings)
    face = M.panels[m.face]
    xs, ys = zip(*M.slots[face.piece][0])
    Q = Vector((sum(xs) / len(xs), sum(ys) / len(ys), 0.0))
    reach = []
    for t in (5.0, 45.0, 90.0, 135.0, 180.0):
        Bi = M.panels[f"Slot{uid}.Blade"].asm(t).inverted()
        at = Bi @ (face.asm(t) @ Q)
        assert abs(at.z) < 0.05 and abs(at.y) < 0.5 * m.img_w, (side, t, at)
        reach.append(at.x)
    assert max(reach) - min(reach) > 5.0, reach  # it saws
    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    lay = build_layout(R)
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    for t in (180.0, 90.0, 20.0):
        rig["pop_open"] = t
        rig.update_tag()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = card.evaluated_get(dg).data
        worst = 0.0
        for poly in me.polygons:
            p = R.panels[R.order[attr.data[poly.index].value]]
            D = p.asm(t) @ lay["prints"][p.piece].inverted()
            for vi in poly.vertices:
                worst = max(worst, (ev.vertices[vi].co -
                                    (D @ (me.vertices[vi].co / s)) * s).length / s)
        assert worst < 1.0, (side, t, worst)  # (a box fold rests lifted on tabs)
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print("SAW", side, "saws through its slot, rig follows")

addon.unregister()
print("V9934 AUTO OK")
