"""v0.99.33: pull-strip linkages on hubs (Birmingham 105-107, 109-111, 113)."""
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

bpy.ops.popup.add(kind="PULLSLIDE")
m = st.mechs[-1]
uid = m.uid
O = Vector((m.x, m.y, 0.0))
QS = (0.0, 0.3, 0.5, 0.8, 1.0)


def model(q):
    M = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
    M.pull[uid] = q
    return M


def on_page(M, name, x, y):
    """A part's pattern point, in the right page's pattern."""
    return M.panels["Page.R"].asm(180.0).inverted() @ (
        M.panels[name].asm(180.0) @ Vector((x, y, 0.0)))


def flat(v):
    return Vector((v.x, v.y, 0.0))


def hole(M):
    """Where the strip's hole is."""
    pts = M.marks[f"Slide{uid}"][0]
    x = sum(p[0] for p in pts) / len(pts)
    return flat(on_page(M, f"Slide{uid}.Strip", x, 0.0))


def part(M, piece, i=0):
    return M.pieces[f"Link{uid}{piece}"].panels[i]


def through_hole(M, piece, q):
    """The arm from the hub passes through the strip's hole."""
    name = part(M, piece)
    a = flat(on_page(M, name, -10.0, 0.0))
    e = (a - O).normalized()
    h = hole(M) - O
    off = (h - e * h.dot(e)).length
    assert off < 0.05 and h.dot(e) > 0, (piece, q, off)


def joint(M, piece, x, y=0.0):
    return flat(on_page(M, part(M, piece), x, y))


def length(M, piece):
    return max(q[0] for q in M.panels[part(M, piece)].polys[0]) - 4.0


styles = ("PIVOT", "ROCK", "BAR", "RETRACT", "ARMS", "SWOOP", "DANCERS")
for style in styles:
    m.slide_style = style
    first = model(0.0)
    assert not first.warnings, (style, first.warnings)
    for q in QS:
        M = model(q)
        if style in ("PIVOT", "ARMS", "SWOOP"):
            through_hole(M, "Disc", q)
        elif style == "ROCK":
            through_hole(M, "Arm", q)
        elif style == "DANCERS":
            through_hole(M, "Tail", q)
            A = joint(M, "One", max(14.0, 0.7 * m.slide_h))
            assert (joint(M, "Two", 0.0) - A).length < 0.05, (style, q, "A")
            B = joint(M, "Three", max(14.0, 0.7 * m.slide_h))
            far = (joint(M, "Two", 1.0) - joint(M, "Two", 0.0)).normalized()
            d2 = (B - A).dot(far)
            assert (joint(M, "Two", d2) - B).length < 0.05, (style, q, "B")
        elif style == "BAR":
            L = length(M, "Bar")
            assert (joint(M, "Bar", 0.0) - hole(M)).length < 0.05, (style, q, "strip end")
            assert (joint(M, "Bar", L) - joint(M, "HubB", 0.0)).length < 0.05, (style, q)
        elif style == "RETRACT":
            L = length(M, "Bar")
            assert (joint(M, "Bar", 0.0) - hole(M)).length < 0.05, (style, q, "strip end")
            assert (joint(M, "Bar", L) - joint(M, "HubB", 0.0)).length < 0.05, (style, q)
            assert (joint(M, "Image", 0.0) - joint(M, "HubB", 0.0)).length < 0.05, (style, q)

    # what's in front at each end of the pull
    def shown(q, piece):
        M = model(q)
        return sum(on_page(M, n, *M.panels[n].polys[0][0]).z > 0
                   for n in M.pieces[f"Link{uid}{piece}"].panels)

    if style == "RETRACT":
        assert shown(1.0, "Image") > shown(0.0, "Image"), "drawn out as it's pulled"
    if style == "SWOOP":
        assert shown(0.0, "Image") == 0 and shown(1.0, "Image") == len(
            first.pieces[f"Link{uid}Image"].panels), "comes right out of the slit"

    if st.rig is None:
        bpy.ops.popup.build()
    R = build.rebuild(sc, force=True)
    assert not st.warnings, (style, st.warnings)
    if "pop_pull_%d" % uid in st.rig:  # (none left over from another style)
        del st.rig["pop_pull_%d" % uid]
    R = build.rebuild(sc, force=True)
    assert build.pull_prop(uid) in st.rig, (style, "Pull slider")
    lay = build_layout(R)
    rig, card = st.rig, st.card
    me, s = card.data, 1.0 / st.mm_per_unit
    attr = me.attributes["pop_panel"]
    for t, q in ((180.0, 0.0), (180.0, 0.37), (180.0, 1.0), (90.0, 1.0), (10.0, 0.5)):
        rig["pop_open"] = t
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
        assert worst < 0.4, (style, t, q, worst)
    rig[build.pull_prop(uid)] = 0.0
    with tempfile.TemporaryDirectory() as td:
        assert export_svg.export(sc, os.path.join(td, "s.svg"))
    print(style, "joints hold, rig follows the pull")

# the guide strap keeps out from under whatever turns behind the page
for style in ("PIVOT", "ROCK", "ARMS", "SWOOP"):
    st.mechs.clear()
    bpy.ops.popup.add(kind="PULLSLIDE")
    m = st.mechs[-1]
    m.slide_style, m.x, m.y, m.slide_w, m.slide_h = style, 80.0, 100.0, 59.85, 41.91
    m.slide_reach, m.slide_travel, m.pivot_notch = 20.0, 40.23, style == "PIVOT"
    m.pivot_notch_size, m.pivot_notch_depth = 34.02, 3.36
    M = Model(st.card_dict(), [m.to_dict()])
    inv = M.panels["Page.R"].asm(M.tmax).inverted()
    glued = [n for n in M.order if n.startswith("Strap") and ".Glue" in n]
    turning = [n for n in M.order if n.startswith("Link") and M.panels[n].outside and
               M.panels[n].kind != "hub"]
    assert glued and turning, (style, M.warnings)

    def box(n):
        pts = [inv @ M.panels[n].asm(M.tmax) @ Vector((x, y, 0.0))
               for p in M.panels[n].polys for x, y in p]
        return [v.x for v in pts], [v.y for v in pts], pts

    for i in range(11):
        M.pull[m.uid] = i / 10.0
        for g in glued:
            gx, gy, _ = box(g)
            for n in turning:
                for v in box(n)[2]:
                    assert not (min(gx) + 0.1 < v.x < max(gx) - 0.1 and
                                min(gy) + 0.1 < v.y < max(gy) - 0.1), (style, i, n, g)
    print(style, "clears its guide strap")

addon.unregister()
print("V9933 LINKS OK")
