"""v0.97: an ink layer can go over the images placed on pieces. Under them
(as before) it is painted into the paper's art; over them it goes on an
image of its own, Pop-up Ink Over, that the paper shows over the images,
and the export lays it over them too."""
# families: drawing, paint, export
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import art, export_svg, images, ink, live  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
assert bpy.ops.popup.add(kind="VFOLD") == {"FINISHED"}
st.mechs[0].y = 60.0
assert bpy.ops.popup.build() == {"FINISHED"}
rig, card = st.rig, st.card
if rig.animation_data:
    rig.animation_data.action = None
rig["pop_open"] = 180.0
rig.update_tag()
bpy.context.view_layer.update()
mm = 1.0 / st.mm_per_unit
meta = live.meta(rig)


def px_of(name):
    img = bpy.data.images.get(name)
    d = tempfile.mkdtemp()
    img.filepath_raw = os.path.join(d, "a.<UDIM>.png")
    img.file_format = "PNG"
    img.save()
    out = {}
    for t in img.tiles:
        im = bpy.data.images.load(os.path.join(d, f"a.{t.number}.png"))
        out[t.number] = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)
        bpy.data.images.remove(im)
    img.filepath = ""
    return out


def at(px, x_mm, y_mm, num=1001):
    t = px[num]
    h, w = t.shape[:2]
    return t[int(y_mm / meta["H"] * h), int((x_mm + meta["W"]) / (2 * meta["W"]) * w)]


def line(x0, y0, x1, y1, n=24):
    return [card.matrix_world @ Vector(((x0 + (x1 - x0) * k / n) * mm,
                                        (y0 + (y1 - y0) * k / n) * mm, 0.25 * mm))
            for k in range(n + 1)]


def draw(world_pts):
    obj, layer = art.free_layer(sc)
    dr = art._drawing_of(layer, sc)
    Wi = (obj.matrix_world @ layer.matrix_local).inverted()
    dr.add_strokes([len(world_pts)])
    s = dr.strokes[len(dr.strokes) - 1]
    for p, w in zip(s.points, world_pts):
        p.position = Wi @ w
        p.radius = 0.4 * mm
        p.opacity = 1.0


# a green picture over the whole card
img = bpy.data.images.new("green", 16, 16, alpha=True)
img.pixels.foreach_set(np.tile([0.1, 0.8, 0.2, 1.0], 256).astype(np.float32))
card_piece = next(k for k, v in meta["pieces"].items() if v["is_card"])
pl = images.add(sc, img, card_piece, "FRONT")
pl.fit = "STRETCH"

draw(line(30, 150, 80, 150))
assert art.paint_free(sc) == (1, 0)
la = ink.layers(sc)[0]
assert not ink.over_images(la)
under = px_of("Pop-up Art")
assert at(under, 55, 150)[:3].max() < 0.3  # under the images: in the art
assert bpy.data.images.get("Pop-up Ink Over") is None
nt = bpy.data.materials.get("Pop-up Paper").node_tree
assert nt.nodes.get("PopImg.inkover.mix") is None
print("ink under the images: painted into the art, as before")

# ---- over the images
assert bpy.ops.popup.ink_layer(action="OVER", index=0) == {"FINISHED"}
assert ink.over_images(la)
art_now = px_of("Pop-up Art")
assert at(art_now, 55, 150)[:3].min() > 0.8  # out of the art
over = px_of("Pop-up Ink Over")
assert sorted(over) == sorted(art_now)  # (a tile for every piece)
c = at(over, 55, 150)
assert c[3] > 0.8 and c[:3].max() < 0.3, c  # the line, solid
assert at(over, 55, 120)[3] < 0.02  # clear round it
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
top = bsdf.inputs["Base Color"].links[0].from_node
assert top.name == "PopImg.inkover.mix", top.name  # over everything else
assert top.inputs["A"].links[0].from_node.name.startswith(f"PopImg.{pl.uid}.")
print("ink over the images: its own image, over them on the paper")

# ---- the export lays it over the placed image
st.export_content = "PRINT"
out = tempfile.mkdtemp()
files = export_svg.export(sc, os.path.join(out, "v97.svg"), **export_svg.settings_from(st))
sheet = next(open(f).read() for f in files if "_sheet" in f and "_reverse" not in f)
art_l = sheet.split('id="art"')[1].split('id="sketch"')[0]
i_img = art_l.find('<image width="1" height="1"')
assert i_img >= 0
assert art_l.count("<image ") >= 3 and art_l.rfind("<image ") > i_img  # (tile over it)
print("exported over the image")

# ---- and back under: Ink Over cleared, the art has it again
assert bpy.ops.popup.ink_layer(action="OVER", index=0) == {"FINISHED"}
assert at(px_of("Pop-up Ink Over"), 55, 150)[3] < 0.02
assert at(px_of("Pop-up Art"), 55, 150)[:3].max() < 0.3

# ---- the panel has the button
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_stub import draw as draw_panel  # noqa: E402
from popup_pro import ui  # noqa: E402
log = draw_panel(ui.POPUP_PT_art)
assert any(e[1] == "operator" and e[2][0] == "popup.ink_layer" and e[3].get("icon") == "IMAGE_DATA"
           for e in log)
addon.unregister()
print("V97 INK OVER OK")
