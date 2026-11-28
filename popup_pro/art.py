"""Artwork that stays on the paper while the card moves.

* Paint texture: a UDIM image ("Pop-up Art") on the PopupArt UV map, one
  tile per piece (tile 1001 is the card). Paint it on the flat Layout or the
  folded card in Texture Paint mode, or point paint layers of your own at
  the PopupArt UV map. "Bake Art" flattens any material into "Pop-up Print" for
  export.
* Sketch layers: one Grease Pencil object ("Pop-up Sketch") with a layer per
  panel, each layer parented to that panel's bone, so strokes ride along.
"""

import math
import os
import tempfile

import bpy
from mathutils import Matrix, Vector

from . import live
from .naming import N
from .build import ART_UV, TILE_MM

ART_IMAGE = "Pop-up Art"
INK_OVER = "Pop-up Ink Over"  # ink layers drawn over placed images (see the ink module)
PRINT_IMAGE = "Pop-up Print"
SKETCH = "Pop-up Sketch"
INK = "Pop-up Ink"
CUT_INK = "Pop-up Cut"
CUT_SUFFIX = " cut"  # sketch layers ending so are cut out as holes


# ---------------------------------------------------------------- textures
def _tile_size(meta, slot, dpi):
    px = lambda mm: max(16, int(round(mm / 25.4 * dpi)))
    for p in meta["pieces"].values():
        if p["slot"] == slot and p["is_card"]:
            return px(2 * meta["W"]), px(meta["H"])
    return px(TILE_MM), px(TILE_MM)


def make_tiled_image(name, meta, dpi, color=(1, 1, 1, 1)):
    """Create (or extend) a packed UDIM image with one tile per piece. Tiles
    are written as PNG files, loaded as a tiled image and packed into the
    .blend, so nothing depends on files outside it."""
    slots = sorted({p["slot"] for p in meta["pieces"].values()})
    img = bpy.data.images.get(name)
    have = {t.number for t in img.tiles} if img is not None else set()
    need = [s for s in slots if 1001 + s not in have]
    if img is not None and not need:
        return img
    tmp = tempfile.mkdtemp(prefix="popup_art_")
    base = os.path.join(tmp, "art")
    # keep existing tiles' pixels
    if img is not None:
        img.filepath_raw = base + ".<UDIM>.png"
        img.file_format = "PNG"
        img.save()
    for s in need:
        w, h = _tile_size(meta, s, dpi)
        t = bpy.data.images.new("_pop_tile", w, h, alpha=True)
        t.generated_color = color
        t.filepath_raw = f"{base}.{1001 + s}.png"
        t.file_format = "PNG"
        t.save()
        bpy.data.images.remove(t)
    first = min(slots + [s - 1001 for s in have])
    new = bpy.data.images.load(f"{base}.{1001 + first}.png")
    new.source = "TILED"
    new.filepath = base + ".<UDIM>.png"
    new.reload()
    new.pack()
    new.filepath = ""
    if img is not None:
        img.user_remap(new)
        bpy.data.images.remove(img)
    new.name = name
    return new


def _art_nodes(mat):
    nt = mat.node_tree
    tex = nt.nodes.get("Pop-up Art")
    return nt, tex


def refresh_material(scene):
    """Hook the art image into the paper material if it exists."""
    mat = bpy.data.materials.get(N(scene, "Pop-up Paper"))
    img = bpy.data.images.get(N(scene, ART_IMAGE))
    if mat is None or img is None or not mat.use_nodes:
        return
    nt, tex = _art_nodes(mat)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    if tex is None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name = tex.label = "Pop-up Art"
        tex.location = bsdf.location + Vector((-700, 0))
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = ART_UV
        uv.location = tex.location + Vector((-220, -60))
        nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.location = tex.location + Vector((0, 260))
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.name = "Pop-up Back"
        mix.location = bsdf.location + Vector((-250, 0))
        mix.inputs["B"].default_value = (0.95, 0.93, 0.88, 1.0)  # back of the paper
        nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
        nt.links.new(tex.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    tex.image = img
    nt.nodes.active = tex
    from . import images
    nt["pop_images"] = ""  # the art's mix is new: put the images back over it
    images.sync(scene)
    # painted transparency shows as see-through (Cut Painted Holes makes it real)
    if bsdf.inputs.get("Alpha") is not None and not bsdf.inputs["Alpha"].is_linked:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])


def extend_tiles(scene):
    """A mechanism added after the paint texture: give its piece a (blank)
    tile, at the same resolution as the others. A UDIM image renders a
    missing tile magenta."""
    meta = live.meta(scene.popup.rig)
    img = bpy.data.images.get(N(scene, ART_IMAGE))
    if meta is None or img is None or img.source != "TILED":
        return None
    have = {t.number for t in img.tiles}
    if all(1001 + p["slot"] in have for p in meta["pieces"].values()):
        return None
    card = next((p for p in meta["pieces"].values() if p["is_card"]), None)
    dpi = 150
    if card is not None and 1001 + card["slot"] in have:
        t = next(t for t in img.tiles if t.number == 1001 + card["slot"])
        if t.size[0] > 0:
            dpi = max(30, min(600, int(round(t.size[0] / (2 * meta["W"] / 25.4)))))
    keep = img.name
    new = make_tiled_image(keep, meta, dpi)
    refresh_material(scene)
    return new


def add_art_texture(scene, dpi=150):
    meta = live.meta(scene.popup.rig)
    if meta is None:
        raise RuntimeError("build the card first")
    img = make_tiled_image(N(scene, ART_IMAGE), meta, dpi)
    refresh_material(scene)
    return img


# ------------------------------------------------------------------- bake
def bake_art(scene, dpi=150):
    """Bake the card's material colour into the Pop-up Print UDIM image on the
    PopupArt UV map (works with any material, layers and all).

    The bake runs on a temporary copy of the flat layout with temporary
    copies of its materials, so your own materials, their active nodes and
    outputs are never touched, and the scene's render settings are put back."""
    import math as _m

    st = scene.popup
    meta = live.meta(st.rig)
    if meta is None:
        raise RuntimeError("build the card first")
    src = st.layout
    img = bpy.data.images.get(N(scene, PRINT_IMAGE))
    if img is not None:
        bpy.data.images.remove(img)
    # transparent until baked: shows whether the bake drew anything
    img = make_tiled_image(N(scene, PRINT_IMAGE), meta, dpi, color=(0, 0, 0, 0))
    margin = max(4, int(_m.ceil(st.bleed / 25.4 * dpi)) + 2)

    mesh = src.data.copy()
    mesh.name = "_pop_bake"
    # bake each piece into its own place (outside tabs show their host's art
    # through PopupArt, and bake it into their own place to print)
    from .build import TILE_UV
    mesh.uv_layers.active = mesh.uv_layers.get(TILE_UV) or mesh.uv_layers[ART_UV]
    mesh.materials.clear()
    copies = []
    for slot in src.material_slots:
        m = slot.material
        if m is None:
            mesh.materials.append(None)
            continue
        c = m.copy()
        c.name = "_pop_bake_" + m.name
        from . import images
        images.mute_in(c)  # placed images go into the export at full size instead
        copies.append(c)
        mesh.materials.append(c)
        if not c.use_nodes:
            c.use_nodes = True
        nt = c.node_tree
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = ART_UV
        nt.links.new(uvn.outputs["UV"], n.inputs["Vector"])
        nt.nodes.active = n
    from . import bakecheck
    # Cycles on some Blender builds doesn't decode sRGB textures (pale
    # prints): check, and bake from linear copies if so
    fixed_groups, fixed_images = [], []
    try:
        decoded = bakecheck.textures_decode(bpy.context)
    except Exception as ex:  # the check must never stop a bake
        print(f"Pop-Up Pro: texture decode check skipped: {ex}")
        decoded = True
    if not decoded:
        fixed_groups, fixed_images = bakecheck.linearize_textures(copies, skip={img})
    bake_art.textures_fixed = bool(fixed_images)
    tmp = bpy.data.objects.new("_pop_bake", mesh)
    tmp.matrix_world = src.matrix_world
    scene.collection.objects.link(tmp)

    engine = scene.render.engine
    cyc = scene.cycles
    keep_cycles = (cyc.samples, cyc.device)
    vl = bpy.context.view_layer
    prev_active = vl.objects.active
    prev_sel = [o for o in vl.objects if o.select_get()]
    try:
        scene.render.engine = "CYCLES"
        cyc.samples = 1
        cyc.device = "CPU"
        for o in prev_sel:
            o.select_set(False)
        tmp.select_set(True)
        vl.objects.active = tmp
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=margin,
                            use_clear=True, target="IMAGE_TEXTURES")
        bake_art.last_pass = "BASE"
        # materials that colour through an emission path (paint add-ons)
        # bake black as base colour: bake their emission instead
        if 0.0 <= bakecheck.tiles_brightness(img) < 0.02:
            bpy.ops.object.bake(type="EMIT", margin=margin, use_clear=True,
                                target="IMAGE_TEXTURES")
            bake_art.last_pass = "EMIT"
    finally:
        scene.render.engine = engine
        cyc.samples, cyc.device = keep_cycles  # never leave render settings changed
        bpy.data.objects.remove(tmp, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        for c in copies:
            bpy.data.materials.remove(c)
        for g in fixed_groups:
            bpy.data.node_groups.remove(g)
        for i in fixed_images:
            bpy.data.images.remove(i)
        for o in prev_sel:
            if o.name in vl.objects:
                o.select_set(True)
        vl.objects.active = prev_active
    img.pack()
    return img


# ---------------------------------------------------------------- sketch
def ink_material():
    mat = bpy.data.materials.get(INK)
    if mat is None:
        mat = bpy.data.materials.new(INK)
        bpy.data.materials.create_gpencil_data(mat)
        mat.grease_pencil.color = (0.05, 0.05, 0.05, 1.0)
        mat.grease_pencil.show_stroke = True
        mat.grease_pencil.show_fill = False
    return mat


def ensure_sketch(scene):
    obj = bpy.data.objects.get(N(scene, SKETCH))
    if obj is None or obj.type != "GREASEPENCIL":
        gp = bpy.data.grease_pencils.new(N(scene, SKETCH))
        obj = bpy.data.objects.new(N(scene, SKETCH), gp)
        # not in a carousel stage's folded collection: Grease Pencil layers
        # parented to bones don't follow them in a collection instance
        from .build import _collection
        _collection(scene).objects.link(obj)
    if not obj.data.materials:
        obj.data.materials.append(ink_material())
    return obj


def cut_material():
    mat = bpy.data.materials.get(CUT_INK)
    if mat is None:
        mat = bpy.data.materials.new(CUT_INK)
        bpy.data.materials.create_gpencil_data(mat)
        mat.grease_pencil.color = (0.9, 0.1, 0.1, 1.0)
        mat.grease_pencil.show_stroke = True
        mat.grease_pencil.show_fill = True
        mat.grease_pencil.fill_color = (0.9, 0.1, 0.1, 0.25)
    return mat


def sketch_layer(scene, panel, cut=False):
    """Layer for one panel, parented to its bone (strokes are stored in the
    bone's space so they move with the panel). cut: the panel's hole layer,
    whose closed strokes are cut out of the paper."""
    st = scene.popup
    obj = ensure_sketch(scene)
    gp = obj.data
    name = panel + CUT_SUFFIX if cut else panel
    if cut:
        mat = cut_material()
        if mat.name not in [m.name for m in gp.materials if m]:
            gp.materials.append(mat)
        obj.active_material_index = [m.name if m else "" for m in gp.materials].index(mat.name)
    elif gp.materials:
        obj.active_material_index = 0
    layer = next((l for l in gp.layers if l.name == name), None)
    if layer is None:
        layer = gp.layers.new(name)
        layer.frames.new(scene.frame_start)
    layer.parent = st.rig
    layer.parent_bone = panel
    layer.use_lights = False
    gp.layers.active = layer
    return obj, layer


def panel_view(scene, panel, offset_mm=0.3):
    """World matrix of a panel's printed face right now (bone frame) and its
    centre, for aligning the view and drawing plane."""
    st = scene.popup
    rig = st.rig
    dg = bpy.context.evaluated_depsgraph_get()
    pb = rig.evaluated_get(dg).pose.bones[panel]
    M = rig.matrix_world @ pb.matrix
    # centre of the panel's faces, in world space, from the deformed card
    card = st.card.evaluated_get(dg)
    me = card.data
    attr = me.attributes.get("pop_panel")
    meta = live.meta(rig)
    idx = [p["name"] for p in meta["panels"]].index(panel)
    pts = []
    if attr is not None:
        for poly in me.polygons:
            if attr.data[poly.index].value == idx:
                pts.extend(card.matrix_world @ me.vertices[v].co for v in poly.vertices)
    centre = sum(pts, Vector()) / len(pts) if pts else M.to_translation()
    normal = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    return M, centre + normal * (offset_mm / st.mm_per_unit), normal


def release_orphans(scene, keep=None):
    """Sketch layers whose panel was deleted keep their strokes where they
    are, unparented and hidden, instead of pointing at a missing bone."""
    obj = bpy.data.objects.get(N(scene, SKETCH))
    rig = scene.popup.rig
    if obj is None or obj.type != "GREASEPENCIL" or rig is None:
        return
    for layer in obj.data.layers:
        names = keep if keep is not None else rig.data.bones
        if layer.parent == rig and layer.parent_bone not in names:
            name = layer.parent_bone
            layer.parent = None
            layer.hide = True
            if not layer.name.endswith("(removed)"):
                layer.name = f"{name} (removed)"


# ------------------------------------------------------ draw anywhere
FREE = "Draw Anywhere"  # a layer of loose strokes, sorted onto panels when done
OFFSET_MM = 0.25  # how far sketch strokes sit off the paper (as Sketch on Panel)
REACH_MM = 4.0  # further than this from any paper: not on the card, dropped


def free_layer(scene, create=True):
    """The loose layer drawn on anywhere: on the folded card or the flat
    layout, across folds, with any Grease Pencil tool."""
    obj = ensure_sketch(scene) if create else bpy.data.objects.get(N(scene, SKETCH))
    if obj is None or obj.type != "GREASEPENCIL":
        return None, None
    gp = obj.data
    layer = next((l for l in gp.layers if l.name == FREE), None)
    if layer is None:
        if not create:
            return obj, None
        layer = gp.layers.new(FREE)
        layer.frames.new(scene.frame_start)
    layer.parent = None
    layer.use_lights = False
    return obj, layer


def _drawing_of(layer, scene):
    fr = layer.current_frame()
    if fr is None:
        fr = layer.frames[0] if len(layer.frames) else layer.frames.new(scene.frame_start)
    return fr.drawing


class _Paper:
    """Where the paper is: the flat rest shape (the card's own mesh, which
    is the print layout) and the card as it stands now, with each face's
    panel, so a point drawn on either can be put on its panel."""

    def __init__(self, scene):
        from mathutils.bvhtree import BVHTree
        st = scene.popup
        self.st = st
        self.rig = st.rig
        meta = live.meta(st.rig)
        self.names = [p["name"] for p in meta["panels"]]
        self.piece = [p["piece"] for p in meta["panels"]]
        me = st.card.data
        at = me.attributes["pop_panel"]
        panel = [0] * len(me.polygons)
        at.data.foreach_get("value", panel)
        # mechanisms drawn as wire or hidden: painted through, onto what's behind
        from .visibility import see_through
        skip = see_through(st)
        keep = list(range(len(me.polygons)))
        am = me.attributes.get("pop_mech")
        if skip and am is not None:
            mech = [0] * len(me.polygons)
            am.data.foreach_get("value", mech)
            keep = [i for i in keep if mech[i] not in skip]
        self.rest_panel = [panel[i] for i in keep]
        self.rest_normal = [me.polygons[i].normal.copy() for i in keep]
        self.rest = BVHTree.FromPolygons([v.co.copy() for v in me.vertices],
                                         [tuple(me.polygons[i].vertices) for i in keep])
        dg = bpy.context.evaluated_depsgraph_get()
        self.rig_ev = st.rig.evaluated_get(dg)
        ev = st.card.evaluated_get(dg)
        m2 = ev.to_mesh()
        try:
            a2 = m2.attributes.get("pop_panel")
            self.now_panel = [0] * len(m2.polygons)
            if a2 is not None and a2.domain == "FACE":
                a2.data.foreach_get("value", self.now_panel)
            Mw = st.card.matrix_world
            self.now = BVHTree.FromPolygons([Mw @ v.co for v in m2.vertices],
                                            [tuple(p.vertices) for p in m2.polygons])
        finally:
            ev.to_mesh_clear()
        # card mesh space -> armature space (the bones' rest frames)
        self.R = st.rig.matrix_world.inverted() @ st.card.matrix_world
        self.Ri = self.R.inverted()
        self.lay = st.layout if st.layout is not None and st.layout.visible_get() else None
        self.unit = 1.0 / st.mm_per_unit  # one mm in model units

    def panel_at(self, r):
        """(panel index, point on the paper, its printed normal) nearest a
        rest point."""
        loc, n, i, d = self.rest.find_nearest(r)
        if i is None:
            return None, r, Vector((0, 0, 1))
        return self.rest_panel[i], loc, self.rest_normal[i]

    def to_rest(self, w):
        """A world point drawn on the folded card or the flat layout -> (rest
        point, panel index), or (None, None) if it's off the paper."""
        best = None
        loc, n, i, d = self.now.find_nearest(w)
        if i is not None:
            best = (d, "CARD", self.now_panel[i])
        if self.lay is not None:
            Li = self.lay.matrix_world.inverted()
            loc2, n2, i2, d2 = self.rest.find_nearest(Li @ w)
            if i2 is not None:
                d2w = (self.lay.matrix_world @ loc2 - w).length
                if best is None or d2w < best[0]:
                    best = (d2w, "LAYOUT", self.rest_panel[i2])
        scale = self.st.card.matrix_world.to_scale()[0]
        if best is None or best[0] > REACH_MM * self.unit * scale:
            return None, None
        if best[1] == "LAYOUT":
            r = self.lay.matrix_world.inverted() @ w
        else:
            name = self.names[best[2]]
            pb = self.rig_ev.pose.bones.get(name)
            if pb is None:
                return None, None
            bone = self.rig.data.bones[name]
            arm = bone.matrix_local @ pb.matrix.inverted() @ self.rig.matrix_world.inverted() @ w
            r = self.Ri @ arm
        k, on, nrm = self.panel_at(r)
        if k is None:
            return None, None
        return on + nrm * (OFFSET_MM * self.unit), k


_STROKE_ATTRS = ("material_index", "softness", "start_cap", "end_cap", "aspect_ratio",
                 "fill_color", "fill_opacity", "hide_stroke")


def _tile_frames(scene):
    """{piece name: (tile number, origin, u edge, v edge)} in the card mesh's
    rest space: where each piece's art tile lies on the flat layout, exactly
    as art_uv lays it (from the piece's print placement)."""
    meta = live.meta(scene.popup.rig)
    if meta is None or "prints" not in meta:
        return {}
    s = 1.0 / scene.popup.mm_per_unit
    W, H = meta["W"], meta["H"]
    out = {}
    for pc, info in meta["pieces"].items():
        flat = meta["prints"].get(pc)
        if flat is None:
            continue
        P = Matrix([flat[0:4], flat[4:8], flat[8:12], flat[12:16]])
        if info["is_card"]:
            o, du, dv = (-W, 0.0), (2 * W, 0.0), (0.0, H)
        else:
            ax, ay = info["anchor"]
            o, du, dv = (ax - TILE_MM / 2, ay - TILE_MM / 2), (TILE_MM, 0.0), (0.0, TILE_MM)
        R = P.to_3x3()
        out[pc] = (1001 + info["slot"], (P @ Vector((o[0], o[1], 0.0))) * s,
                   (R @ Vector((du[0], du[1], 0.0))) * s, (R @ Vector((dv[0], dv[1], 0.0))) * s)
    return out


def _render_strokes(scene, layers, frame, size, materials):
    """Render layers of strokes (rest space) flat, straight down onto one art
    tile, only over the patch they cover: (x0, y0, RGBA pixels (h, w, 4),
    straight alpha), or None. layers: [(layer to take opacity, tint and
    blend from, [(points, stroke attributes, cyclic)])], bottom first;
    materials: what the strokes' material_index counts through."""
    import numpy as np
    num, o, eu, ev = frame
    W_, H_ = size
    # the patch: the strokes' bounds on the tile, with room for the brush
    Lu, Lv = eu.length, ev.length
    us, vs, rad = [], [], 0.0
    for _layer, strokes in layers:
        for pts, _a, _c in strokes:
            for r, rd, _op, _col in pts:
                d = r - o
                us.append(d.dot(eu) / (Lu * Lu))
                vs.append(d.dot(ev) / (Lv * Lv))
                rad = max(rad, rd)
    if not us:
        return None
    pad_u = (4.0 * rad + 0.02 * Lu) / Lu
    pad_v = (4.0 * rad + 0.02 * Lv) / Lv
    x0 = max(0, int(math.floor((min(us) - pad_u) * W_)))
    x1 = min(W_, int(math.ceil((max(us) + pad_u) * W_)))
    y0 = max(0, int(math.floor((min(vs) - pad_v) * H_)))
    y1 = min(H_, int(math.ceil((max(vs) + pad_v) * H_)))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    w, h = x1 - x0, y1 - y0
    tmp = bpy.data.scenes.new("_pop_ink")
    gp = bpy.data.grease_pencils.new("_pop_ink")
    ob = bpy.data.objects.new("_pop_ink", gp)
    cd = bpy.data.cameras.new("_pop_ink")
    cam = bpy.data.objects.new("_pop_ink", cd)
    path = os.path.join(tempfile.mkdtemp(prefix="popup_ink_"), "ink.png")
    try:
        tmp.collection.objects.link(ob)
        tmp.collection.objects.link(cam)
        for m in materials:
            gp.materials.append(m)
        for layer_src, strokes in layers:
            lay = gp.layers.new("ink")
            lay.use_lights = False
            for k in ("opacity", "tint_color", "tint_factor", "radius_offset", "blend_mode"):
                try:
                    setattr(lay, k, getattr(layer_src, k))
                except (AttributeError, TypeError, ValueError):
                    pass
            dr = lay.frames.new(tmp.frame_current).drawing
            put_strokes(dr, strokes)
        # an orthographic camera straight down onto the patch
        x = eu.normalized()
        zc = Vector((0.0, 0.0, 1.0))
        y = zc.cross(x)
        flip = y.dot(ev) < 0  # a mirrored piece: flip the picture back
        cu, cv = 0.5 * (x0 + x1) / W_, 0.5 * (y0 + y1) / H_
        cen = o + cu * eu + cv * ev
        cam.matrix_world = Matrix.Translation(cen + zc * 100.0) @ \
            Matrix((x, y, zc)).transposed().to_4x4()
        cd.type = "ORTHO"
        cd.ortho_scale = max(w / W_ * Lu, h / H_ * Lv)
        cd.clip_start, cd.clip_end = 0.001, 1000.0
        tmp.camera = cam
        r = tmp.render
        r.engine = "BLENDER_WORKBENCH"
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        r.film_transparent = True
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGBA"
        r.image_settings.color_depth = "8"
        tmp.view_settings.view_transform = "Standard"
        tmp.view_settings.look = "None"
        tmp.view_settings.exposure, tmp.view_settings.gamma = 0.0, 1.0
        r.filepath = path
        bpy.ops.render.render(write_still=True, scene=tmp.name)
        img = bpy.data.images.load(path)
        try:
            a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
            img.pixels.foreach_get(a)
            a = a.reshape(img.size[1], img.size[0], 4)
        finally:
            bpy.data.images.remove(img)
        if flip:  # the patch, and where it sits, mirrored top to bottom
            return x0, H_ - y1, np.ascontiguousarray(a[::-1])
        return x0, y0, a
    finally:
        bpy.data.objects.remove(cam)
        bpy.data.cameras.remove(cd)
        bpy.data.objects.remove(ob)
        bpy.data.grease_pencils.remove(gp)
        bpy.data.scenes.remove(tmp)


def put_strokes(drawing, strokes):
    """Add strokes to a drawing: [(points (position, radius, opacity, vertex
    colour), stroke attributes, cyclic)]. Returns the first new stroke's
    index."""
    first = len(drawing.strokes)
    for pts, attrs, cyc in strokes:
        drawing.add_strokes([len(pts)])
        ns = drawing.strokes[len(drawing.strokes) - 1]
        for q, (r, rad, op, col) in zip(ns.points, pts):
            q.position = r
            q.radius = rad
            q.opacity = op
            q.vertex_color = col
        for a_, v in attrs.items():
            try:
                setattr(ns, a_, v)
            except (AttributeError, TypeError, ValueError):
                pass
        ns.cyclic = cyc
    return first


def blank_like(name, img):
    """A packed UDIM image named name with img's tiles, sizes and all, every
    pixel clear (made again if its tiles no longer match)."""
    have = bpy.data.images.get(name)
    want = {t.number: tuple(t.size) for t in img.tiles}
    if have is not None and {t.number: tuple(t.size) for t in have.tiles} == want:
        return have
    tmp = tempfile.mkdtemp(prefix="popup_art_")
    base = os.path.join(tmp, "art")
    for num, (w, h) in want.items():
        t = bpy.data.images.new("_pop_tile", max(1, w), max(1, h), alpha=True)
        t.generated_color = (0.0, 0.0, 0.0, 0.0)
        t.filepath_raw = f"{base}.{num}.png"
        t.file_format = "PNG"
        t.save()
        bpy.data.images.remove(t)
    new = bpy.data.images.load(f"{base}.{min(want)}.png")
    new.source = "TILED"
    new.filepath = base + ".<UDIM>.png"
    new.reload()
    new.pack()
    new.filepath = ""
    new.alpha_mode = "STRAIGHT"
    if have is not None:
        have.user_remap(new)
        bpy.data.images.remove(have)
    new.name = name
    return new


def _paint_tiles(img, layers, under=None, alpha=False):
    """Lay RGBA patches over tiles of a packed UDIM image: {tile: [(x0, y0,
    (h, w, 4))]} (straight alpha; the paper's own alpha, holes and all, is
    kept). under(tile number, pixels (h, w, 4)): called for each tile before
    its patches go on, to change what is underneath (the ink layers put
    back the paper as it was before any ink). alpha: the patches go over
    with their alpha too (an image of ink alone, clear round it)."""
    import numpy as np
    tmpd = tempfile.mkdtemp(prefix="popup_art_")
    base = os.path.join(tmpd, "art")
    img.filepath_raw = base + ".<UDIM>.png"
    img.file_format = "PNG"
    img.save()
    for num, src in layers.items():
        fn = f"{base}.{num}.png"
        if not os.path.exists(fn):
            continue
        t = bpy.data.images.load(fn)
        try:
            w, h = t.size
            dst = np.empty(w * h * 4, dtype=np.float32)
            t.pixels.foreach_get(dst)
            dst = dst.reshape(h, w, 4)
            if under is not None:
                under(num, dst)
            for x0, y0, px in src:
                ph, pw = px.shape[:2]
                ph, pw = min(ph, h - y0), min(pw, w - x0)
                if ph <= 0 or pw <= 0:
                    continue
                d = dst[y0:y0 + ph, x0:x0 + pw]
                a = px[:ph, :pw, 3:4]
                if alpha:
                    da = d[..., 3:4] * (1.0 - a)
                    out = a + da
                    d[..., :3] = (px[:ph, :pw, :3] * a + d[..., :3] * da) / np.maximum(out, 1e-6)
                    d[..., 3:4] = out
                    continue
                d[..., :3] = px[:ph, :pw, :3] * a + d[..., :3] * (1.0 - a)
            t.pixels.foreach_set(dst.ravel())
            t.filepath_raw = fn
            t.file_format = "PNG"
            t.save()
        finally:
            bpy.data.images.remove(t)
    # a packed image reloads its packed copy: load the files as a new image
    # and put it in the old one's place (materials, paint slots and all)
    nums = sorted(t.number for t in img.tiles)
    new = bpy.data.images.load(f"{base}.{nums[0]}.png")
    new.source = "TILED"
    new.filepath = base + ".<UDIM>.png"
    new.reload()
    new.pack()
    new.filepath = ""
    name = img.name
    img.user_remap(new)
    bpy.data.images.remove(img)
    new.name = name
    return new


def _note_colours(scene, drawing):
    """Colours drawn with (Color Attribute strokes) go in the colour history,
    the latest first."""
    from mathutils import Color
    from . import history
    try:
        for s in drawing.strokes:
            if not len(s.points):
                continue
            c = s.points[0].vertex_color
            if c[3] > 0.01:  # (0: the ink's own colour, not one picked)
                history.note(scene, tuple(Color(c[:3]).from_scene_linear_to_srgb()))
    except Exception as ex:  # never get in the way of drawing
        print(f"Pop-Up Pro: colour history: {ex}")


def paint_free(scene):
    """Paint every stroke on the Draw Anywhere layer onto the paper itself:
    each point onto the paper under it (folded card or flat layout), then
    each piece's strokes rendered flat, straight down, into its tile of the
    art (brushes, textures and colours as drawn), so they show on the
    folded card and the flat layout alike and print with the art. Strokes
    are split where they run onto another piece of paper; points off the
    paper are left out. The strokes themselves are kept, on the active ink
    layer (ink.py), and the loose layer is emptied. Returns (strokes
    painted, points dropped)."""
    st = scene.popup
    obj, free = free_layer(scene, create=False)
    if free is None or st.rig is None or st.card is None or live.meta(st.rig) is None:
        return 0, 0
    src = _drawing_of(free, scene)
    if src is None or not len(src.strokes):
        return 0, 0
    if bpy.data.images.get(N(scene, ART_IMAGE)) is None:
        add_art_texture(scene)
    img = bpy.data.images.get(N(scene, ART_IMAGE))
    paper = _Paper(scene)
    W = obj.matrix_world @ free.matrix_local
    dropped = 0
    by_piece = {}  # piece -> [(points, attrs, cyclic)]
    _note_colours(scene, src)
    for s in src.strokes:
        attrs = {k: getattr(s, k) for k in _STROKE_ATTRS if hasattr(s, k)}
        if "fill_color" in attrs:
            attrs["fill_color"] = tuple(attrs["fill_color"])
        segs, prev = [], None
        for p in s.points:
            r, k = paper.to_rest(W @ Vector(p.position))
            if r is None:
                dropped += 1
                prev = None
                continue
            pc = paper.piece[k]
            if prev != pc:
                segs.append([pc, []])
            segs[-1][1].append((r, p.radius, p.opacity, tuple(p.vertex_color)))
            prev = pc
        for pc, pts in segs:
            by_piece.setdefault(pc, []).append((pts, attrs, bool(s.cyclic) and len(segs) == 1))
    frames = _tile_frames(scene)
    sizes = {t.number: tuple(t.size) for t in img.tiles}
    made = 0
    for pc in list(by_piece):
        fr = frames.get(pc)
        if fr is None or fr[0] not in sizes:
            dropped += sum(len(p) for p, _a, _c in by_piece.pop(pc))
        else:
            made += len(by_piece[pc])
    if by_piece:
        # kept as strokes on the active ink layer (so they can be changed,
        # hidden and reordered later), and the paper redrawn where they fell
        from . import ink
        touched = ink.add_strokes(scene, by_piece, list(obj.data.materials))
        ink.update_paper(scene, touched)
    src.remove_strokes()
    return made, dropped
