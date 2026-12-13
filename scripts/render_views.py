"""Render a mechanism at three openings, side by side, for the guide.

    python scripts/render_views.py              all the pictures below
    python scripts/render_views.py loop_cone    just that one

Needs a Python with bpy (`pip install bpy`); renders with Cycles on the CPU,
so it works without a screen. Writes docs/images/<name>.jpg (about 30 KB
each). To picture something new, add a function to SCENES that builds it and
returns where to look (x, y, z in mm; the fold runs up y from 0) and from
how far (mm).
"""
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
from popup_pro import build  # noqa: E402

OPENINGS = (175.0, 115.0, 55.0)
SIZE = (427, 400)  # each view, pixels
PAPER = (0.90, 0.66, 0.38, 1.0)  # a card colour, so the folds show
VIEW = Vector((0.3, -0.8, 0.55)).normalized()  # camera's side of the target

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def add(kind, **kw):
    assert bpy.ops.popup.add(kind=kind, **kw) == {"FINISHED"}, kind
    return st.mechs[-1]


def collar_tiers():
    t = add("TUBE")
    t.y, t.x, t.depth, t.height = 105.0, 30.0, 40.0, 25.0
    t.front = t.back = 30.0
    m = add("BOX", host=t.uid, fold="KFL")
    m.height = m.depth = 18.0
    m.width = 75.0
    m.collar = True
    m.collar_below, m.collar_width, m.collar_slope = 30.0, 9.0, 60.0
    m.collar_rail, m.collar_tiers, m.collar_crenels = 5.0, 3, True
    return (-8, 100, 50), 200


def loop_cone():
    a = add("TUBE", variant="LOOP")
    a.y = 70.0
    b = add("TUBE", variant="LOOP")
    b.y, b.height, b.cone_top = 140.0, 30.0, 14.0
    return (0, 105, 12), 250


def cone_lid():
    a = add("TUBE", variant="LOOP")
    a.y, a.height, a.depth = 55.0, 30.0, 20.0
    a.cone_lean, a.roof = 20.0, "FLAT"
    b = add("TUBE", variant="LOOP")
    b.y, b.height, b.depth = 135.0, 30.0, 20.0
    b.cone_lean, b.roof, b.roof_fold = 20.0, "FLAT", "DIP"
    return (0, 95, 18), 240


def angled_box():
    a = add("BOX", variant="ANGLED")
    a.y = 60.0
    b = add("BOX", variant="ANGLED")
    b.y, b.fan_creases = 135.0, "THREE"
    return (0, 105, 15), 270


def angled_three():
    b = add("BOX", variant="ANGLED")
    b.y, b.fan_creases = 90.0, "THREE"
    return (0, 100, 15), 200, (0.6, -0.4, 0.7), (165.0, 130.0, 95.0)


def vfold_on_cube():
    c = add("CUBE")
    c.y = 70.0
    add("VFOLD", host=c.uid)
    return (0, 85, 15), 230, (0.5, -0.6, 0.6)


def flaps():
    for y, var in ((150.0, ""), (85.0, "ROW"), (15.0, "DECK")):
        m = add("FLAP", variant=var) if var else add("FLAP")
        m.hinge, m.y, m.x = "RIGHT", y, 85.0
    return (65, 105, 10), 340, (0.15, -0.75, 0.75), ((180.0, 0.0), (180.0, 0.5), (180.0, 1.0))


def flap_gully():
    f = add("FLAP")
    f.hinge, f.x, f.y, f.width, f.length = "RIGHT", 105.0, 25.0, 80.0, 60.0
    add("VFOLD", host=f.uid)
    s = add("STANDUP", host=f.uid)
    s.y, s.width = 3.0, 25.0
    return (70, 65, 15), 240, (0.1, -0.8, 0.6), ((180.0, 0.0), (180.0, 0.5), (180.0, 1.0))


def zig_bites():
    a = add("VFOLD")
    a.shape, a.y = "ZIGZAG", 110.0
    a.bite, a.bite_len = True, 15.0
    b = add("VFOLD")
    b.shape, b.y, b.faces_n = "ZIGZAG", 20.0, 2
    b.bite, b.bite_at, b.bite_len, b.bite_angle = True, "PAIR", 15.0, 10.0
    return (0, 75, 35), 230, (0.35, -0.75, 0.55), (165.0, 130.0, 100.0)


def jack_tabs():
    add("JACK", variant="FLAT")
    return (0, 115, 25), 200, (0.3, -0.7, 0.65), (170.0, 130.0, 90.0)


def forcefield():
    f = add("FORCEFIELD")
    f.ff_taper = float(__import__("os").environ.get("FF_TAPER", "0.15"))
    f.ff_rings = int(__import__("os").environ.get("FF_RINGS", "1"))
    f.ff_width = float(__import__("os").environ.get("FF_WIDTH", "30"))
    return (0, 105, 20), 200, (0.0, -0.75, 0.65), (175.0, 130.0, 90.0)


def forcefield_rings():
    f = add("FORCEFIELD")
    f.ff_rings, f.ff_width, f.ff_length, f.ff_taper = 2, 22.0, 11.0, 0.15
    return (0, 105, 20), 230, (0.0, -0.75, 0.65), (175.0, 130.0, 90.0)


def bouquet():
    add("BOUQUET")
    return (0, 105, 25), 240, (0.0, -0.75, 0.65), (175.0, 130.0, 90.0)


def xfold():
    add("XFOLD")
    return (0, 75, 20), 190, (0.35, -0.75, 0.55), (175.0, 130.0, 90.0)


def vpleats():
    v = add("VFOLD")
    v.phi_l, v.alpha_l, v.glue, v.height = 60.0, 75.0, 30.0, 75.0
    v.y = 30.0
    v.vpleats, v.vpleat_from, v.vpleat_gap = 2, 35.0, 16.0
    return (0, 75, 35), 230, (0.25, -0.85, 0.45), (175.0, 130.0, 90.0)


def vpleats_fwd():
    v = add("VFOLD")
    v.phi_l, v.alpha_l, v.glue, v.height = 60.0, 75.0, 30.0, 75.0
    v.y = 30.0
    v.vpleats, v.vpleat_from, v.vpleat_gap = 1, 48.0, 14.0
    v.vpleat_fwd[0] = True
    return (0, 75, 35), 230, (0.6, -0.65, 0.45), (175.0, 130.0, 90.0)


def cross_host():
    r = add("RISER")
    c = add("CROSS", host=r.uid, fold="A")
    c.foot_size = 30.0
    v = add("VFOLD", host=c.uid, fold="A")
    v.glue = v.height = 12.0
    b = add("BOX", host=c.uid, fold="A")
    b.side = "L"
    return (0, 95, 10), 110, (0.45, -0.75, 0.5), (175.0, 130.0, 90.0)


def vplat_stack():
    a = add("VPLAT")
    b = add("VPLAT", host=a.uid)
    add("VPLAT", host=b.uid)
    return (0, 70, 45), 300, (0.45, -0.7, 0.55), (175.0, 120.0, 80.0)


def fan():
    v = add("VFOLD")
    v.shape, v.y = "FAN", 40.0
    return (0, 80, 30), 260, (0.2, -0.75, 0.6), (175.0, 130.0, 90.0)


def box_out_tabs():
    b = add("BOX")
    b.tab_side, b.y = "OUT", 60.0
    return (0, 75, 15), 200, (0.35, -0.7, 0.6), (175.0, 120.0)


def box_roll():
    b = add("BOX")
    b.box_roll, b.y = True, 60.0
    return (0, 75, 15), 200, (0.35, -0.7, 0.6), (175.0, 120.0, 60.0)


def pivots():
    a = add("PIVOT")
    a.pic_x, a.pic_y, a.img_w = -10.0, 140.0, 70.0
    a.pivot_handle, a.pic_turn, a.pivot_window = 18.0, -90.0, True
    b = add("PIVOT")
    b.pic_x, b.pic_y, b.img_w, b.pivot_style = 0.0, 50.0, 60.0, "FASTENER"
    bpy.ops.popup.build()
    st = bpy.context.scene.popup
    st.active = next(i for i, m in enumerate(st.mechs) if m.uid == b.uid)
    pc = add("PICTURE", host=b.uid)
    pc.face, pc.pic_x, pc.pic_y, pc.img_w, pc.img_h = f"Pivot{b.uid}.Disc", -6.0, 36.0, 12.0, 22.0
    return (60, 95, 5), 280, (0.1, -0.5, 0.86), ((180.0, 0.0), (180.0, 0.5), (180.0, 1.0))


def cube_tower():
    c = add("CUBE")
    c.y, c.size, c.height = 105.0, 30.0, 45.0
    c.roof, c.roof_height = "POINTED", 20.0
    c.collar = True
    c.collar_below, c.collar_width, c.collar_slope, c.collar_rail = 14.0, 10.0, 60.0, 5.0
    return (0, 103, 34), 165


def house():
    m = add("CUBE")
    m.y, m.size, m.size_r, m.height = 70.0, 45.0, 65.0, 35.0
    m.roof, m.roof_height, m.eave, m.gable_turn = "GABLE", 20.0, 5.0, True
    return (0, 115, 25), 260, (0.45, -0.75, 0.5), (175.0, 100.0, 60.0)


def slotted_sheet():
    a = add("RISER")
    a.y, a.width, a.height = 50.0, 70.0, 30.0
    au = a.uid
    c = add("CROSS", host=au, fold="A")
    c.cross_height, c.cross_width = 55.0, 46.0
    b = add("RISER")
    b.y, b.width, b.height = 120.0, 80.0, 45.0
    bu = b.uid
    c = add("CROSS", host=bu, fold="A")
    c.cross_pos, c.cross_height, c.cross_width = -18.0, 75.0, 30.0
    c = add("CROSS", host=bu, fold="A")
    c.cross_pos, c.cross_height, c.cross_width, c.feet = 20.0, 50.0, 18.0, "LEFT"
    return (0, 115, 20), 270


def box_ends():
    a = add("BOXEND")
    a.y = 40.0
    b = add("BOXEND")
    b.y, b.box_side, b.depth, b.height, b.box_ends = 125.0, "L", 30.0, 30.0, "FRONT"
    return (0, 105, 12), 270, (0.3, -0.8, 0.55), (175.0, 135.0, 95.0)


def animal_face():
    a = add("TUBE", variant="FACE")
    a.y = 80.0
    return (0, 85, 20), 170, (0.25, -0.75, 0.6), (175.0, 130.0, 80.0)


def vfold_bite():
    a = add("VFOLD")
    a.y, a.height, a.glue = 60.0, 70.0, 45.0
    a.bite, a.bite_len, a.bite_angle = True, 25.0, 18.0
    return (0, 85, 30), 240, (0.7, -0.6, 0.4), (170.0, 125.0, 100.0)


def bite_steps():
    a = add("VFOLD")
    a.y, a.height, a.glue = 60.0, 70.0, 45.0
    a.bite, a.bite_len, a.bite_angle = True, 42.0, 10.0
    for ln, tn in ((16.0, 10.0), (13.0, 12.0), (11.0, 14.0)):  # (a hooked beak)
        st_ = a.bite_more.add()
        st_.length, st_.angle = ln, tn
    return (0, 85, 30), 240, (0.7, -0.6, 0.4), (170.0, 125.0, 100.0)


def beak_bite():
    a = add("VFOLD")
    a.shape, a.y, a.height, a.glue = "TRI", 60.0, 75.0, 45.0
    a.bite, a.bite_len, a.bite_angle = True, 45.0, 10.0
    for ln, tn in ((16.0, 12.0), (13.0, 14.0)):
        st_ = a.bite_more.add()
        st_.length, st_.angle = ln, tn
    return (0, 85, 30), 240, (0.7, -0.6, 0.4), (170.0, 125.0, 100.0)


def jack_flat():
    bpy.ops.popup.add(kind="JACK", variant="FLAT")
    return (0, 115, 25), 260, (0.25, -0.75, 0.6), (175.0, 130.0, 90.0)


def strut_lid():
    a = add("CUBE")
    a.size, a.size_r, a.height, a.lid = 55.0, 28.0, 32.0, "STRUT"
    return (0, 105, 25), 250, (-0.35, 0.75, 0.55), (178.0, 140.0, 100.0)


def rect_lid():
    a = add("CUBE")
    a.size, a.size_r, a.height, a.lid = 55.0, 28.0, 32.0, "DIP"
    return (0, 105, 25), 250, (0.35, -0.75, 0.55), (178.0, 140.0, 100.0)


def face_close():
    add("TUBE", variant="FACE")
    return (0, 75, 20), 120, (0.35, -0.75, 0.55), (175.0, 130.0, 85.0)


def head():
    add("HEAD")
    return (0, 95, 30), 190, (0.1, -0.3, 1.0), (178.0, 90.0, 45.0)


def head_close():
    add("HEAD")
    return (0, 95, 50), 210, (0.05, -0.3, 1.0), (30.0, 15.0, 6.0)


def head_side():
    add("HEAD")
    return (0, 95, 50), 170, (0.3, -0.45, 1.0), (60.0, 42.0, 25.0)


def head_goblin():
    a = add("HEAD")
    a.head_base = "GOBLIN"
    return (0, 85, 25), 150, (0.1, -0.35, 1.0), (178.0, 120.0, 70.0)


def head_frown():
    a = add("HEAD")  # (the koala given a goblin's frown: its corner out and down)
    a.mouth_out, a.mouth_down, a.mouth_a = 24.0, 13.0, -30.0
    return (0, 75, 30), 150, (0.1, -0.35, 1.0), (178.0, 120.0, 70.0)


def head_mouths():
    a = add("HEAD")  # (a koala given a goblin's frown: its corner out and down)
    a.y, a.mouth_out, a.mouth_down, a.mouth_a = 70.0, 24.0, 13.0, -30.0
    b = add("HEAD")  # (a goblin given a muzzle and the koala's corner)
    b.head_base = "GOBLIN"
    b.y, b.head_muzzle, b.mouth_out, b.mouth_down = 185.0, 12.0, 34.0, -5.0
    return (0, 125, 20), 240, (0.1, -0.75, 1.0), (178.0, 120.0, 60.0)


def pair():
    a = add("TUBE", variant="PAIR")
    a.y = 80.0
    return (0, 95, 30), 150, (0.55, -0.6, 0.55), (178.0, 130.0, 80.0)


def lid_host():
    a = add("CUBE")
    a.size, a.size_r, a.height, a.lid = 55.0, 28.0, 32.0, "STRUT"
    b = add("VFOLD", host=a.uid)
    b.wall = "NONE"  # (Roof Crease)
    b.y, b.height, b.glue = 8.0, 14.0, 14.0
    return (0, 110, 35), 230, (0.35, -0.75, 0.55), (178.0, 140.0, 100.0)


def strut_cutaway():
    a = add("CUBE")
    a.size, a.size_r, a.height, a.lid = 55.0, 28.0, 32.0, "STRUT"
    return (-5, 85, 15), 170, (-0.2, 0.45, 0.87), (178.0, 145.0, 115.0), \
        ("Cube1.A", "Cube1.D", "Cube1.Close")


def turning_disc():
    bpy.ops.popup.add(kind="BOX", variant="DISC")
    return (20, 105, 30), 280, (0.55, -0.6, 0.55), (178.0, 130.0, 90.0)


def disc_close():
    a = add("BOX")
    a.tri45, a.tri_size, a.tri_disc, a.disc_r = "TOP", 14.0, "FRONT", 18.0
    return (20, 125, 30), 110, (0.35, -0.55, 0.75), (170.0, 130.0, 95.0)


def disc_hidden():
    a = add("BOX")
    a.tri45, a.tri_size, a.tri_disc, a.disc_show = "TOP", 14.0, "FRONT", False
    return (-8, 168, 25), 80, (0.5, -0.4, 0.77), (170.0, 130.0, 95.0)


def turning_wheels():
    bpy.ops.popup.add(kind="BOX", variant="WHEELS")
    return (20, 105, 30), 300, (0.6, -0.2, 0.75), (178.0, 130.0, 90.0)


def swing_arm():
    a = add("SWING")
    a.y, a.arm_len = 60.0, 45.0
    b = add("BOX", host=a.uid, fold="B")
    b.width, b.height, b.depth = 20.0, 12.0, 12.0
    return (40, 90, 10), 280, (0.25, -0.45, 0.86), (178.0, 125.0, 80.0)


def swing_bare():
    a = add("SWING")
    a.y, a.arm_len, a.width, a.height = 60.0, 45.0, 6.0, 6.0  # (a stub of mask)
    return (40, 80, 8), 170, (0.2, -0.55, 0.81), (170.0, 125.0, 80.0)


def swing_shut():
    a = add("SWING")
    a.y, a.arm_len, a.width, a.height = 60.0, 45.0, 6.0, 6.0  # (a stub of mask)
    a.swing_hinge = "SHUT"
    return (35, 75, 10), 210, (0.1, -0.5, 0.86), (175.0, 140.0, 105.0)


def slotted():
    b = add("BOX")
    b.y, b.width, b.height, b.depth = 100.0, 50.0, 40.0, 30.0
    s = add("SLOT", host=b.uid)
    s.face = f"Box{b.uid}.CB"
    s.pic_x, s.pic_y, s.img_w, s.slot_jut, s.slot_strip = 0.0, 20.0, 16.0, 35.0, 10.0
    return (0, 110, 30), 230, (0.45, -0.75, 0.8), (150.0, 90.0, 40.0)


def slot_open():
    b = add("BOX")
    add("SLOT", host=b.uid)
    return (0, 150, 0), 160, (0.3, -0.5, 1.0), (180.0, 175.0, 165.0)


def vfold_arches():
    for y, how in ((20.0, "BOX"), (70.0, "ROUND"), (120.0, "SQUARE"), (170.0, "POINTED")):
        v = add("VFOLD")
        v.y, v.height, v.glue_from, v.arch, v.arch_shape = y, 40.0, 15.0, 22.0, how
    return (0, 105, 20), 330, (0.1, -0.5, 1.0), (178.0, 120.0, 70.0)


def vfold_hole():
    v = add("VFOLD")
    v.y, v.height = 60.0, 70.0
    st.mechs[-1]
    o = st.openings.add()
    o.on_piece, o.face, o.across, o.shape = f"VFold{v.uid}", f"VFold{v.uid}.HalfR", True, "ARCH"
    o.x, o.y, o.width, o.height = -30.0, 10.0, 26.0, 30.0
    return (0, 90, 30), 220, (0.1, -0.5, 1.0), (178.0, 120.0, 70.0)


def slotted_ears():
    v = add("VFOLD")  # (Birmingham 60: ears through slots in a head)
    v.y, v.height = 70.0, 55.0
    for side in ("L", "R"):
        e = add("SLOT", host=v.uid)
        e.face = f"VFold{v.uid}.Half{side}"
        e.slot_page = side
        e.pic_x, e.pic_y, e.img_w, e.slot_jut, e.slot_strip = 0.0, 8.0, 10.0, 30.0, 2.0
    return (0, 100, 30), 230, (0.1, -0.8, 0.8), (150.0, 90.0, 40.0)


def flapping_arms():
    a = add("VFOLD")
    a.y, a.height, a.glue = 40.0, 80.0, 45.0
    au = a.uid
    add("ARMS", host=au, fold="A")
    b = add("BOX")
    b.y, b.width, b.height, b.depth = 140.0, 50.0, 30.0, 30.0
    bu = b.uid
    add("ARMS", host=bu, fold="A")
    return (0, 105, 25), 260, (0.25, -0.9, 0.4), (175.0, 120.0, 70.0)


def on_riser():
    r = add("RISER")
    r.y, r.width, r.height = 60.0, 90.0, 70.0
    ru = r.uid
    add("BOX", host=ru, fold="RR")
    add("VFOLD", host=ru, fold="RL")
    add("BOX", host=ru, fold="RVR")
    return (0, 105, 25), 260, (0.25, -0.9, 0.45), (175.0, 120.0, 70.0)


SCENES = dict(forcefield_rings=forcefield_rings, forcefield=forcefield, bouquet=bouquet, cross_host=cross_host, xfold=xfold, vpleats=vpleats, vpleats_fwd=vpleats_fwd, pivots=pivots, box_roll=box_roll, fan=fan, box_out_tabs=box_out_tabs, vplat_stack=vplat_stack, jack_tabs=jack_tabs, zig_bites=zig_bites, flap_gully=flap_gully, flaps=flaps, vfold_on_cube=vfold_on_cube, angled_three=angled_three, strut_cutaway=strut_cutaway, rect_lid=rect_lid, strut_lid=strut_lid, turning_disc=turning_disc, disc_close=disc_close, disc_hidden=disc_hidden, lid_host=lid_host, pair=pair, head=head, head_close=head_close, head_side=head_side, head_goblin=head_goblin, head_frown=head_frown, head_mouths=head_mouths, face_close=face_close, turning_wheels=turning_wheels, jack_flat=jack_flat, bite_steps=bite_steps, beak_bite=beak_bite, swing_arm=swing_arm, swing_bare=swing_bare, swing_shut=swing_shut, house=house, on_riser=on_riser, flapping_arms=flapping_arms, slotted=slotted, vfold_hole=vfold_hole, vfold_arches=vfold_arches, slot_open=slot_open, slotted_ears=slotted_ears, vfold_bite=vfold_bite, animal_face=animal_face, box_ends=box_ends, slotted_sheet=slotted_sheet, collar_tiers=collar_tiers, loop_cone=loop_cone, cone_lid=cone_lid,
              angled_box=angled_box, cube_tower=cube_tower)


def tint(card):
    for mat in card.data.materials:
        nt = mat.node_tree
        if "Guide Tint" in nt.nodes:  # (the paper's material is kept between cards)
            continue
        for n in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            base = n.inputs["Base Color"]
            mix = nt.nodes.new("ShaderNodeMix")
            mix.name = "Guide Tint"
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            mix.inputs[7].default_value = PAPER
            if base.is_linked:
                nt.links.new(base.links[0].from_socket, mix.inputs[6])
            else:
                mix.inputs[6].default_value = base.default_value[:]
            nt.links.new(mix.outputs[2], base)


def render(name):
    st.mechs.clear()
    res = SCENES[name]()
    target, dist = res[:2]
    # (a scene can ask for its own viewpoint and openings)
    VIEW = Vector(res[2]).normalized() if len(res) > 2 else globals()["VIEW"]
    OPENINGS = res[3] if len(res) > 3 else globals()["OPENINGS"]
    bpy.ops.popup.build()
    build.rebuild(sc, force=True)
    if st.warnings:
        print(f"{name}: {st.warnings}")
    bpy.ops.popup.setup_scene(look="SHOWCASE", view_camera=False)
    if len(res) > 4:  # (a cutaway: these panels see-through in the picture)
        me = st.card.data
        mat = bpy.data.materials.new("Cutaway")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(tr.outputs[0], out.inputs[0])
        me.materials.append(mat)
        k = len(me.materials) - 1
        idx = {st.card.vertex_groups[n].index for n in res[4] if n in st.card.vertex_groups}
        inv = [any(g.group in idx and g.weight > 0.5 for g in v.groups) for v in me.vertices]
        for poly in me.polygons:
            if all(inv[i] for i in poly.vertices):
                poly.material_index = k
    tint(st.card)
    s = 1.0 / st.mm_per_unit
    cam = sc.camera
    cam.location = Vector(target) * s + VIEW * dist * s
    cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 50
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 48, True
    sc.render.resolution_x, sc.render.resolution_y = SIZE
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.exposure = -0.35
    st.keep_open = False  # Open is exactly the angle asked for
    tmp = tempfile.mkdtemp()
    tiles = []
    for i, t in enumerate(OPENINGS):
        if isinstance(t, tuple):  # (open, pull on every flap)
            t, q = t
            for k in [k for k in st.rig.keys() if k.startswith("pop_pull_")]:
                st.rig[k] = q
        st.rig["pop_open"] = t
        st.rig.update_tag()
        sc.frame_set(sc.frame_current)
        sc.render.filepath = os.path.join(tmp, f"{i}.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        px = np.empty(SIZE[0] * SIZE[1] * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        tiles += [px.reshape(SIZE[1], SIZE[0], 4), np.ones((SIZE[1], 3, 4), np.float32)]
    row = np.concatenate(tiles[:-1], axis=1)
    out = bpy.data.images.new(name, row.shape[1], row.shape[0], alpha=False)
    out.pixels.foreach_set(row.ravel())
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 82
    path = os.path.join(ROOT, "docs", "images", name + ".jpg")
    out.save_render(path, scene=sc)
    print("wrote", os.path.relpath(path, ROOT))


for name in sys.argv[1:] or list(SCENES):
    render(name)
