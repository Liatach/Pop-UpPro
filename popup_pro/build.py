"""Turn the mechanism settings into Blender data.

* "Pop-up Card"   one mesh holding every panel, deformed by the rig
* "Pop-up Layout" the same mesh with no modifiers: the flat print sheets
* "Pop-up Rig"    one bone per panel. Hinged bones turn about their local Y
                  axis with a driver on rotation_euler[1] (simple expressions
                  only, no Python auto-run needed). Glued tabs are fixed.

The mesh rest shape *is* the print layout, so editing or painting the Layout
object edits the flat paper, and the folded card follows.
"""

import json

import bmesh
import bpy
from mathutils import Matrix, Vector

from .naming import N

from .core.geom import frame, scaled, v3
from .core.layout import build_layout
from .core.model import Model

COLL = "Pop-up Card"
ART_UV = "PopupArt"
TILE_MM = 297.0
BONE_MM = 12.0


# ------------------------------------------------------------------ model
def make_model(scene):
    st = scene.popup
    mechs = [m.to_dict() for m in st.mechs]
    from .core import lilysolve
    for m in st.mechs:  # (bouquets' movements worked out before, kept in the file)
        if m.kind == "BOUQUET" and "lily_key" in m and "lily_xs" in m:
            lilysolve.preload(m["lily_key"], list(m["lily_xs"]))
    model = Model(st.card_dict(), mechs)
    for m in st.mechs:
        info = model.bouquets.get(m.uid) if m.kind == "BOUQUET" else None
        if info and info.get("key") and m.get("lily_key") != info["key"]:
            try:
                m["lily_key"] = info["key"]
                m["lily_xs"] = [float(v) for v in info["all_xs"].ravel()]
            except (AttributeError, RuntimeError, TypeError):
                pass  # (not writable here: kept next time)
    model.check_fit()
    layout = build_layout(model)
    return model, layout


def art_uv(model, piece, q):
    """UDIM tile per piece (slot): stable when other pieces move around."""
    pc = model.pieces[piece]
    k = pc.slot
    tu, tv = k % 10, k // 10
    if pc.is_card:
        W, H = model.W, model.H
        # (kept inside the tile: its right and top edges would land on the
        # next tile, which a UDIM image shows magenta)
        return (tu + min(max((q[0] + W) / (2 * W), 0.0), 0.999),
                tv + min(max(q[1] / H, 0.0), 0.999))
    ax, ay = pc.anchor
    u = 0.5 + (q[0] - ax) / TILE_MM
    v = 0.5 + (q[1] - ay) / TILE_MM
    return (tu + min(max(u, 0.0), 0.999), tv + min(max(v, 0.0), 0.999))


TILE_UV = "PopupTile"  # each piece's own place in the art (bake target, export)
T_SHARE = 5.0  # degrees: folds checked closed from here up to full open


def tab_art(model):
    """Outside tabs: glue tabs whose printed side faces out, on the front
    of the part they glue to, so it shows. They carry that part's art where
    they land (as Papercraft Pro's outside tabs do) and blend into it.
    {tab: (host piece, tab pattern -> host pattern)}"""
    out = {}
    t = model.t_ref
    z = Vector((0.0, 0.0, 1.0))
    for name in model.order:
        p = model.panels[name]
        if p.kind != "tab" or not p.parent:
            continue
        host = model.panels[p.parent]
        R = host.asm(t).inverted() @ p.asm(t)
        if (R.to_3x3() @ z).z > 0.9 and R.to_translation().z > -1e-6:
            out[name] = (host.piece, R)
    return out


def tab_back_art(model):
    """Inside tabs: glue tabs lying on the part they glue to with their
    back facing out (folded in under a piece, printed side down). Their
    back shows, so the reverse sheet prints the art of that part on it,
    where they land. {tab: (host piece, tab pattern -> host pattern)}"""
    out = {}
    t = model.t_ref
    z = Vector((0.0, 0.0, 1.0))
    for name in model.order:
        p = model.panels[name]
        if p.kind != "tab" or not p.parent:
            continue
        host = model.panels[p.parent]
        R = host.asm(t).inverted() @ p.asm(t)
        if (R.to_3x3() @ z).z < -0.9 and R.to_translation().z > -1e-6:
            out[name] = (host.piece, R)
    return out


def panel_frame(panel):
    """Bone frame in the panel's own pattern: the hinge, or (for glued tabs)
    an axis-aligned frame at the first corner."""
    if panel.hinge is not None:
        return panel.hinge.Fc
    if not panel.polys:  # (a helper bone with no paper of its own)
        return Matrix.Identity(4)
    q = panel.polys[0][0]
    return frame(v3(q), (1, 0, 0), (0, 1, 0))


# ------------------------------------------------------------- objects
def _collection(scene):
    name = N(scene, COLL)
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
    if coll.name not in scene.collection.children:
        try:
            scene.collection.children.link(coll)
        except RuntimeError:
            pass
    return coll


def folded_collection(scene):
    """Where the folded card, its rig and sketches live. A carousel stage keeps
    them in a child collection of their own, which the carousel instances
    round its spine (the flat layout stays out of it)."""
    coll = _collection(scene)
    if scene.popup.stage_master is None:
        return coll
    name = N(scene, "Pop-up Folded")
    sub = bpy.data.collections.get(name)
    if sub is None:
        sub = bpy.data.collections.new(name)
    if sub.name not in coll.children:
        coll.children.link(sub)
    return sub


def _place(obj, coll, scene):
    """Link obj to coll only (out of the scene's other Pop-up collections)."""
    for c in (_collection(scene), folded_collection(scene)):
        if c != coll and obj.name in c.objects:
            c.objects.unlink(obj)
    _link(obj, coll)


def _link(obj, coll):
    if obj.name not in coll.objects:
        coll.objects.link(obj)


def layout_in_renders(scene):
    """Does the flat print layout show in renders (a carousel's stages follow
    the carousel's own setting)?"""
    st = scene.popup
    src = st.stage_master.popup if st.stage_master is not None else st
    return bool(src.layout_in_render)


def ensure_objects(scene):
    st = scene.popup
    coll = _collection(scene)
    if st.rig is None or st.rig.name not in bpy.data.objects:
        arm = bpy.data.armatures.new(N(scene, "Pop-up Rig"))
        st.rig = bpy.data.objects.new(N(scene, "Pop-up Rig"), arm)
        arm.display_type = "STICK"
    fold = folded_collection(scene)
    _place(st.rig, fold, scene)
    rig = st.rig
    if "pop_open" not in rig:
        rig["pop_open"] = 90.0
    ui = rig.id_properties_ui("pop_open")
    top = 180.0 if st.stage_master is not None else st.opens_to  # (a carousel drives its stages)
    ui.update(min=0.0, max=top, soft_min=0.0, soft_max=top, subtype="NONE",
              description="How far the card is open, in degrees (0 closed; Opens To is "
                          "as far as it goes, 180 flat)")
    if rig["pop_open"] > top:
        rig["pop_open"] = top
    if st.card is None or st.card.name not in bpy.data.objects:
        me = st.layout.data if st.layout else bpy.data.meshes.new(N(scene, "Pop-up Paper"))
        st.card = bpy.data.objects.new(N(scene, "Pop-up Card"), me)
    _place(st.card, fold, scene)
    if st.layout is None or st.layout.name not in bpy.data.objects:
        st.layout = bpy.data.objects.new(N(scene, "Pop-up Layout"), st.card.data)
    _place(st.layout, coll, scene)
    if st.layout.data != st.card.data:
        st.layout.data = st.card.data
    st.layout.hide_render = not layout_in_renders(scene)
    mod = st.card.modifiers.get("Pop-up Rig")
    if mod is None:
        mod = st.card.modifiers.new("Pop-up Rig", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True
    mod.show_in_editmode = True
    mod.show_on_cage = True
    for m in list(st.layout.modifiers):
        if m.type == "ARMATURE":
            st.layout.modifiers.remove(m)
    return rig, st.card, st.layout


def ensure_solid(card, st):
    """Solid Paper: thickness behind the printed side (after the rig)."""
    mod = card.modifiers.get("Pop-up Paper")
    if not st.solid_paper:
        if mod is not None:
            card.modifiers.remove(mod)
        return
    if mod is None:
        mod = card.modifiers.new("Pop-up Paper", "SOLIDIFY")
    mod.thickness = st.paper_thickness / st.mm_per_unit
    mod.offset = -1.0
    # folds are shared edges now: plain offsets meet at each fold without
    # Even Thickness's long spikes where the card shuts a fold flat
    mod.use_even_offset = False
    mod.use_rim = True


def ensure_material(mesh, scene=None):
    name = N(scene, "Pop-up Paper")
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.95, 0.93, 0.88, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
        mat.diffuse_color = (0.95, 0.93, 0.88, 1.0)
    if not mesh.materials:
        mesh.materials.append(mat)
    return mat


# ----------------------------------------------------------------- mesh
def mesh_hash(mesh):
    n = len(mesh.vertices)
    s = 0.0
    for v in mesh.vertices:
        s += v.co.x * 1.3 + v.co.y * 1.7 + v.co.z * 2.9
    return f"{n}:{len(mesh.polygons)}:{s:.4f}"


def build_mesh(mesh, model, layout, s, holes=None):
    from .holes import cut
    holes = holes or {}
    bm = bmesh.new()
    lay = bm.faces.layers.int.new("pop_panel")
    mlay = bm.faces.layers.int.new("pop_mech")  # its mechanism's uid (0: the card)
    uvl = bm.loops.layers.uv.new(ART_UV)
    tile = bm.loops.layers.uv.new(TILE_UV)
    carry = tab_art(model)
    groups = {}
    # Panels of one piece meeting along a fold share the fold's vertices, so
    # the paper is one surface there: Solid Paper then mitres each fold (no
    # slab poking through the panel next to it, no slit along a crease).
    # Each shared vertex is in both panels' groups; the two bones agree on
    # the fold line, so the rig keeps it exact. Glue tabs stay apart (they
    # fold right back on themselves), and so does anything that doesn't
    # keep its fold closed all the way (a sliding bend, a lifted strip).
    shared = {}  # piece -> pattern point -> [(vertex, {panels})]
    ok_pair = {}
    ts = sorted({max(T_SHARE, 0.25 * model.tmax), model.t_ref, 0.75 * model.tmax,
                 model.tmax})

    def joins(a, b, q):
        k = (a, b) if a < b else (b, a)
        got = ok_pair.get(k)
        if got is None:
            pa, pb = model.panels[a], model.panels[b]
            got = (pa.kind != "tab" and pb.kind != "tab" and abs(pa.zoff - pb.zoff) < 1e-9
                   and frozenset(k) not in model.soft)
            ok_pair[k] = got
        if not got:
            return False
        # (flaps part way up: what stands in their gullies opened)
        was = dict(model.pull)
        model.pull.update({u: 0.7 for u in model.pull})
        try:
            return all((model.point(a, q, t) - model.point(b, q, t)).length < 2e-4
                       for t in ts)
        finally:
            model.pull.update(was)

    from .core.align import uid_of
    for pi, name in enumerate(model.order):
        p = model.panels[name]
        mech_uid = uid_of(name) or 0
        P = layout["prints"][p.piece]
        cache = {}
        pool = shared.setdefault(p.piece, {})
        idx = []
        polys = []
        for poly in p.polys:
            tris = cut(poly, holes[p.piece]) if holes.get(p.piece) else None
            polys += [poly] if tris is None else tris
        for poly in polys:
            vs = []
            for q in poly:
                key = (round(q[0], 5), round(q[1], 5))
                bv = cache.get(key)
                if bv is None:
                    for cand, users in pool.get(key, ()):
                        if all(joins(u, name, q) for u in users):
                            bv = cand
                            users.add(name)
                            break
                    if bv is None:
                        bv = bm.verts.new((P @ Vector((q[0], q[1], p.zoff))) * s)
                        pool.setdefault(key, []).append((bv, {name}))
                    cache[key] = bv
                    if name in model.blend:
                        # a bending panel: shown between its two stiff ones
                        a_, b_ = model.blend[name][:2]
                        u = model.blend_weight(name, q)
                        idx += [(bv, a_, 1.0 - u), (bv, b_, u)]
                    else:
                        idx.append((bv, name, 1.0))
                if not vs or vs[-1] is not bv:
                    vs.append(bv)
            while len(vs) > 1 and vs[0] is vs[-1]:
                vs.pop()  # (two corners within a hair of each other: one vertex)
            if len(set(vs)) < 3 or len(set(vs)) != len(vs):
                continue
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f[lay] = pi
            f[mlay] = mech_uid
            if name in model.blend or name in getattr(model, "smooth_panels", ()):
                f.smooth = True  # bent paper, not facets
            to_host = carry.get(name)
            for loop, q in zip(f.loops, poly):
                own = art_uv(model, p.piece, q)
                loop[tile].uv = own
                if to_host is not None:
                    h = to_host[1] @ Vector((q[0], q[1], 0.0))
                    loop[uvl].uv = art_uv(model, to_host[0], (h.x, h.y))
                else:
                    loop[uvl].uv = own
        groups[name] = idx
    if model.fold_kind:
        # a crease between bent panels stays sharp; facets of a curve don't
        facets = getattr(model, "facets", set())
        for e in bm.edges:
            if len(e.link_faces) == 2:
                pa, pb = (model.order[f[lay]] for f in e.link_faces)
                pair = frozenset((pa, pb))
                if pa != pb and pair not in facets and (
                        model.fold_kind.get(pair, "skip") != "skip"
                        or pa in model.smooth_panels or pb in model.smooth_panels):
                    e.smooth = False
    bm.verts.index_update()
    order = {}  # bone -> [(vertex index, weight)]
    for vs in groups.values():
        for bv, bone, w in vs:
            if w > 1e-6:
                order.setdefault(bone, []).append((bv.index, w))
    bm.to_mesh(mesh)
    bm.free()
    mesh.uv_layers.active = mesh.uv_layers[ART_UV]
    mesh.uv_layers[ART_UV].active_render = True
    mesh.update()
    return order


# ------------------------------------------------------------------ rig
TERM = "{0:.9g}{1:+.9g}*cos(radians(max(T,0.05))){2:+.9g}*sin(radians(max(T,0.05)))"


def open_expr(t0, top=180.0):
    """The real open angle as an expression in the Open slider t: with a
    closing stop t0, Open 0..top maps onto t0..top degrees (top: 180, or
    what the card Opens To)."""
    if t0 <= 1e-6:
        return "t"
    return f"({t0:.6g}{(top - t0) / top:+.9g}*t)"


def _var(d, name, id_type, idb, path):
    v = d.variables.new()
    v.name = name
    v.type = "SINGLE_PROP"
    v.targets[0].id_type = id_type
    v.targets[0].id = idb
    v.targets[0].data_path = path
    return v


def _fresh(fc):
    d = fc.driver
    d.type = "SCRIPTED"
    while d.variables:
        d.variables.remove(d.variables[0])
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    return d


def _driver(rig, pb, hinge, const, t0=0.0, top=180.0):
    """Bone driver. Spherical (V-fold) hinges read three helper properties on
    the armature data, each driven by the open angle, to stay within
    Blender's 256-character expression limit."""
    d = _fresh(pb.driver_add("rotation_euler", 1))
    oe = open_expr(t0, top) if getattr(hinge, "gully", None) is None else "t"
    if hinge.kind == "SPHERICAL":
        arm = rig.data
        for key in "ABD":
            prop = f"pop_{pb.name}_{key}"
            arm[prop] = 0.0
            hd = _fresh(arm.driver_add(f'["{prop}"]'))
            _t_var(rig, hd, hinge, t0, top)
            full = TERM.format(*hinge.parts[key]).replace("T", oe)
            if len(full) > 255:
                raise RuntimeError(f"driver for {pb.name} is too long")
            hd.expression = full
            _var(d, key.lower(), "ARMATURE", arm, f'["{prop}"]')
    elif hinge.kind == "PULL":
        _pull_var(rig, d, hinge.sph["uid"], t0, top)
    else:
        _t_var(rig, d, hinge, t0, top)
    if hinge.kind == "TABLE":
        # The driver gives the real open angle; its curve maps that to the
        # hinge angle solved when the card was built.
        d.expression = oe
        fc = pb.id_data.animation_data.drivers.find(f'pose.bones["{pb.name}"].rotation_euler', index=1)
        kps = fc.keyframe_points
        # New drivers come with placeholder keys (0,0) and (1,1): reuse them
        # (clearing and refilling a driver curve can crash Blender).
        n = len(hinge.table)
        if len(kps) < n:
            kps.add(n - len(kps))
        while len(kps) > n:
            kps.remove(kps[len(kps) - 1], fast=True)
        for kp, (tt, vv) in zip(kps, hinge.table):
            kp.co = (tt, const + vv)
            kp.interpolation = "LINEAR"
        fc.extrapolation = "CONSTANT"
        fc.update()
        return d
    expr = hinge.expr
    if hinge.kind == "LINEAR":
        expr = expr.replace("radians(t)", f"radians({oe})")
    elif hinge.kind == "EXPR":
        expr = expr.replace("radians(T)", f"radians({oe})")
    full = f"{const:.9g}+({expr})"
    if len(full) > 255:  # Blender truncates silently
        raise RuntimeError(f"driver for {pb.name} is too long ({len(full)} characters)")
    d.expression = full
    return d


def _turn_of(K, prev):
    """K's turn as a quaternion, the same way round as prev. (Not Euler angles:
    a part standing at 90 degrees to its parent's axis locks them, and it
    swings wildly between the tabulated values.)"""
    q = K.to_3x3().normalized().to_quaternion()
    if prev is not None:
        q.make_compatible(prev)
    return q


def _free_drivers(rig, pb, model, name, rest, pp, pf, s, t0, top=180.0):
    """A part glued to nothing (a bending strip's far end): its whole pose,
    position and turn, tabulated every degree as seven driver curves."""
    keys = []
    prev = None
    ri = rest.inverted()
    for tt in model.TABLE_T:
        K = scaled(ri @ pp @ model.rel(name, tt) @ pf, s)
        e = _turn_of(K, prev)
        prev = e
        keys.append((tt, K.to_translation(), e))
    for path, k_, size in (("location", 1, 3), ("rotation_quaternion", 2, 4)):
        for i in range(size):
            d = _fresh(pb.driver_add(path, i))
            _var(d, "t", "OBJECT", rig, '["pop_open"]')
            d.expression = open_expr(t0, top)
            fc = rig.animation_data.drivers.find(f'pose.bones["{pb.name}"].{path}', index=i)
            kps = fc.keyframe_points
            n = len(keys)
            if len(kps) < n:
                kps.add(n - len(kps))
            while len(kps) > n:
                kps.remove(kps[len(kps) - 1], fast=True)
            for kp, key in zip(kps, keys):
                kp.co = (key[0], key[k_][i])
                kp.interpolation = "LINEAR"
            fc.extrapolation = "CONSTANT"
            fc.update()


def _planar_drivers(rig, pb, model, name, rest, pp, pf, s, t0, top):
    """A flat part of a pull-strip linkage: its whole pose against the page,
    tabulated over the pull as seven driver curves."""
    uid = model.panels[name].planar
    keys, prev = [], None
    ri = rest.inverted()
    was = model.pull.get(uid, 0.0)
    for i in range(65):
        model.pull[uid] = i / 64.0
        p_ = model.pull_q(uid, model.tmax)
        K = scaled(ri @ pp @ model.rel(name, model.tmax) @ pf, s)
        e = _turn_of(K, prev)
        prev = e
        keys.append((p_, K.to_translation(), e))
    model.pull[uid] = was
    if keys[0][0] > 1e-6:  # (before it rests on its pop-ups)
        keys.insert(0, (0.0,) + keys[0][1:])
    for path, k_, size in (("location", 1, 3), ("rotation_quaternion", 2, 4)):
        for i in range(size):
            d = _fresh(pb.driver_add(path, i))
            _pull_var(rig, d, uid, t0, top)
            d.expression = "p"
            fc = rig.animation_data.drivers.find(f'pose.bones["{pb.name}"].{path}', index=i)
            kps = fc.keyframe_points
            n = len(keys)
            if len(kps) < n:
                kps.add(n - len(kps))
            while len(kps) > n:
                kps.remove(kps[len(kps) - 1], fast=True)
            for kp, key in zip(kps, keys):
                kp.co = (key[0], key[k_][i])
                kp.interpolation = "LINEAR"
            fc.extrapolation = "CONSTANT"
            fc.update()


def pull_prop(uid):
    return f"pop_pull_{uid}"


def _pullg_prop(rig, uid, t0, top):
    """Flap uid's pull as it acts at the current opening (the Pull slider,
    faded out short of fully open; see Model.pull_gate): a helper property
    on the armature data driven by both. Its name."""
    from .core.model import Model as M_
    arm = rig.data
    prop = f"pop_pullg_{uid}"
    if prop not in arm:
        arm[prop] = 0.0
        hd = _fresh(arm.driver_add(f'["{prop}"]'))
        _var(hd, "t", "OBJECT", rig, '["pop_open"]')
        _var(hd, "q", "OBJECT", rig, f'["{pull_prop(uid)}"]')
        a = top - M_.PULL_FROM
        r = _PULL_REST.get(uid, 0.0)
        hd.expression = (f"({r:.9g}+{1 - r:.9g}*max(0,min(1,q)))*max(0,min(1,("
                         f"{open_expr(t0, top)}-{a:.6g})/{M_.PULL_SPAN:.6g}))")
    return prop


def _pull_var(rig, d, uid, t0, top):
    """Driver variable p: flap uid's pull as it acts at the current opening."""
    _var(d, "p", "ARMATURE", rig.data, f'["{_pullg_prop(rig, uid, t0, top)}"]')


def _t_var(rig, d, hinge, t0, top):
    """Driver variable t, and the expression for the angle the hinge was
    solved against: the card's opening, or (standing in a flap's gully) the
    flap's lift, in degrees."""
    g = getattr(hinge, "gully", None)
    if g is None:
        _var(d, "t", "OBJECT", rig, '["pop_open"]')
        return open_expr(t0, top)
    uid, amax, curve = g
    arm = rig.data
    prop = f"pop_gully_{uid}"
    if prop not in arm and curve:  # (a flap the card works: its angle, tabulated)
        arm[prop] = 0.0
        path = f'["{prop}"]'
        hd = _fresh(arm.driver_add(path))
        _var(hd, "t", "OBJECT", rig, '["pop_open"]')
        hd.expression = open_expr(t0, top)
        fc = arm.animation_data.drivers.find(path)
        kps = fc.keyframe_points
        if len(kps) < len(curve):
            kps.add(len(curve) - len(kps))
        while len(kps) > len(curve):
            kps.remove(kps[len(kps) - 1], fast=True)
        for kp, (t, v) in zip(kps, curve):
            kp.co = (t, v)
            kp.interpolation = "LINEAR"
        fc.extrapolation = "CONSTANT"
        fc.update()
    if prop not in arm:
        # (straight from the Open and Pull sliders: a driver reading another
        # helper's driver may run before it and lag a step)
        from .core.model import Model as M_
        arm[prop] = 0.0
        hd = _fresh(arm.driver_add(f'["{prop}"]'))
        _var(hd, "t", "OBJECT", rig, '["pop_open"]')
        _var(hd, "q", "OBJECT", rig, f'["{pull_prop(uid)}"]')
        a = top - M_.PULL_FROM
        r = _PULL_REST.get(uid, 0.0)
        hd.expression = (f"{amax:.9g}*({r:.9g}+{1 - r:.9g}*max(0,min(1,q)))*max(0,min(1,("
                         f"{open_expr(t0, top)}-{a:.6g})/{M_.PULL_SPAN:.6g}))")
    _var(d, "t", "ARMATURE", arm, f'["{prop}"]')
    return "t"


def _slide_drivers(rig, pb, hinge, K, s, t0=0.0, top=180.0):
    """A part that slides along its bone's Y (the pull strip): the pose is
    K @ Translate(0, d, 0), so each location channel is K.t + K.R[:,1] * d."""
    Kt, Kr = K.to_translation(), K.to_3x3()
    for i in range(3):
        d = _fresh(pb.driver_add("location", i))
        _pull_var(rig, d, hinge.sph["uid"], t0, top)
        full = f"{Kt[i]:.9g}{Kr[i][1] * s:+.9g}*({hinge.expr})"
        if len(full) > 255:
            raise RuntimeError(f"driver for {pb.name} is too long ({len(full)} characters)")
        d.expression = full


from .core.model import Model as _M  # noqa: E402
LIFT_FROM, LIFT_SPAN = _M.LIFT_FROM, _M.LIFT_SPAN  # degrees before full open


def _lift_drivers(rig, pb, K, lift, tmax, t0, d=None, top=180.0):
    """Raise a part off the panel it hangs from (along that panel's normal)
    as the card nears fully open: a glued strip shown resting on its tabs,
    folded down level with its hinge while the card closes."""
    v = K.to_3x3() @ (Vector((0.0, 0.0, 1.0)) if d is None else d)
    base = K.to_translation()
    T = open_expr(t0, top)
    for i in range(3):
        if abs(v[i] * lift) < 1e-9:
            continue
        d = _fresh(pb.driver_add("location", i))
        _var(d, "t", "OBJECT", rig, '["pop_open"]')
        d.expression = (f"{base[i]:.9g}{v[i] * lift:+.9g}*max(0,min(1,({T}-"
                        f"{tmax - LIFT_FROM:.6g})/{LIFT_SPAN:.6g}))")


_PULL_REST = {}  # flap uid -> share of its lift it rests at (set per build)


def build_rig(scene, rig, model, layout, s, t0=0.0):
    top = model.tmax  # (the Open slider runs 0..top, onto t0..top)
    _PULL_REST.clear()
    _PULL_REST.update(getattr(model, "pull_rest", {}))
    view_layer = bpy.context.view_layer
    prev_active = view_layer.objects.active
    prev_mode = bpy.context.mode
    if prev_mode != "OBJECT":
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except RuntimeError:
            pass
    if rig.name not in view_layer.objects:
        raise RuntimeError("the rig is hidden from the view layer")
    hidden = rig.hide_get()
    rig.hide_set(False)
    view_layer.objects.active = rig
    # drop old drivers on bones
    if rig.animation_data:
        for fc in list(rig.animation_data.drivers):
            if fc.data_path.startswith("pose.bones"):
                rig.animation_data.drivers.remove(fc)
    if rig.data.animation_data:
        for fc in list(rig.data.animation_data.drivers):
            rig.data.animation_data.drivers.remove(fc)
    for k in [k for k in rig.data.keys() if k.startswith("pop_")]:
        del rig.data[k]
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for b in list(eb):
        eb.remove(b)
    rests = {}
    for name in model.order:
        p = model.panels[name]
        rest = layout["prints"][p.piece] @ panel_frame(p)
        rests[name] = rest
        b = eb.new(name)
        b.head = (0, 0, 0)
        b.tail = (0, BONE_MM * s, 0)
        b.matrix = scaled(rest, s)
        b.use_deform = True
        if p.parent:
            b.parent = eb[p.parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    coll = rig.data.collections.get("Panels") or rig.data.collections.new("Panels")
    for b in rig.data.bones:
        coll.assign(b)

    for name in model.order:
        p = model.panels[name]
        pb = rig.pose.bones[name]
        pb.rotation_mode = "YZX"
        pb.scale = (1, 1, 1)
        rest = rests[name]
        pp = layout["prints"][model.panels[p.parent].piece] if p.parent else Matrix.Identity(4)
        if p.hinge is not None:
            K = rest.inverted() @ pp @ p.hinge.Hp
        else:
            rel = model.rel(name, model.t_ref)
            K = rest.inverted() @ pp @ rel @ panel_frame(p)
        K = scaled(K, s)
        e = K.to_euler("YZX")
        pb.location = K.to_translation()
        pb.rotation_euler = e
        if getattr(p, "free", False) or getattr(p, "planar", None) is not None:
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = _turn_of(K, None)
        if getattr(p, "free", False):
            _free_drivers(rig, pb, model, name, rest, pp, panel_frame(p), s, t0, top)
        elif getattr(p, "planar", None) is not None:
            _planar_drivers(rig, pb, model, name, rest, pp, panel_frame(p), s, t0, top)
        elif p.hinge is not None and p.hinge.kind == "SLIDE":
            _slide_drivers(rig, pb, p.hinge, K, s, t0, top)
        elif p.hinge is not None:
            _driver(rig, pb, p.hinge, e.y, t0, top)
        if getattr(p, "lift", 0.0) and p.hinge is not None:
            _lift_drivers(rig, pb, K, p.lift * s, model.tmax, t0,
                          None if p.lift_dir is None else
                          p.hinge.Hp.to_3x3().inverted() @ p.lift_dir, top)
    rig.hide_set(hidden)
    if prev_active is not None and prev_active.name in view_layer.objects:
        view_layer.objects.active = prev_active
    if prev_mode not in ("OBJECT", "EDIT_ARMATURE"):
        mode = {"POSE": "POSE", "PAINT_TEXTURE": "TEXTURE_PAINT",
                "PAINT_GREASE_PENCIL": "PAINT_GREASE_PENCIL",
                "EDIT_MESH": "EDIT"}.get(prev_mode)
        if mode:
            try:
                bpy.ops.object.mode_set(mode=mode)
            except (RuntimeError, TypeError):
                pass


TURN_BONE = "pop_turn"  # the root the whole card tilts on, for a page turn
TURN_FLAT = {"RIGHT": 0.5, "SYM": 0.0, "LEFT": -0.5}  # which page is on the table


def turn_rig(scene):
    """A page turn: the card opens with one page on the table and shuts with
    the other. Which page is flat only tilts the whole card about its spine,
    so a root bone does it: by (flat - the built card's) x how far shut.
    The rig's "pop_flat" (keyed by the movement test) says which; without it
    there is no root bone at all."""
    st = scene.popup
    rig = st.rig
    want = "pop_flat" in rig
    if not want and TURN_BONE not in rig.data.bones:
        return
    if want:
        rig["pop_hold"] = TURN_FLAT[st.hold]
    view_layer = bpy.context.view_layer
    prev_active = view_layer.objects.active
    prev_mode = prev_active.mode if prev_active is not None else "OBJECT"
    if prev_mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    hidden = rig.hide_get()
    rig.hide_set(False)
    view_layer.objects.active = rig
    if rig.animation_data:
        for fc in list(rig.animation_data.drivers):
            if fc.data_path.startswith(f'pose.bones["{TURN_BONE}"]'):
                rig.animation_data.drivers.remove(fc)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    if want:
        root = eb.get(TURN_BONE) or eb.new(TURN_BONE)
        root.head = (0, 0, 0)
        root.tail = (0, BONE_MM / st.mm_per_unit, 0)  # (along the spine)
        root.roll = 0.0
        root.use_deform = False
        for b in eb:
            if b != root and b.parent is None:
                b.parent = root
    elif TURN_BONE in eb:
        eb.remove(eb[TURN_BONE])
    bpy.ops.object.mode_set(mode="OBJECT")
    if want:
        pb = rig.pose.bones[TURN_BONE]
        pb.rotation_mode = "XYZ"
        d = _fresh(pb.driver_add("rotation_euler", 1))
        for name, prop in (("t", "pop_open"), ("s", "pop_flat"), ("h", "pop_hold")):
            _var(d, name, "OBJECT", rig, f'["{prop}"]')
        d.expression = "radians((s - h) * (180 - t))"
    rig.hide_set(hidden)
    if prev_active is not None and prev_active.name in view_layer.objects:
        view_layer.objects.active = prev_active
    if prev_mode != "OBJECT":
        mode = {"POSE": "POSE", "PAINT_TEXTURE": "TEXTURE_PAINT", "EDIT_ARMATURE": "EDIT",
                "PAINT_GREASE_PENCIL": "PAINT_GREASE_PENCIL",
                "EDIT_MESH": "EDIT"}.get(prev_mode)
        if mode:
            try:
                bpy.ops.object.mode_set(mode=mode)
            except (RuntimeError, TypeError):
                pass


def _piece_bounds(model, piece):
    """The piece's face (tabs left out) in its own pattern: x0, y0, x1, y1."""
    pts = [q for n in model.pieces[piece].panels if model.panels[n].kind != "tab"
           for poly in model.panels[n].polys for q in poly]
    if not pts:
        pts = [q for n in model.pieces[piece].panels for poly in model.panels[n].polys
               for q in poly]
    if not pts:
        return [0.0, 0.0, 1.0, 1.0]
    return [round(min(q[0] for q in pts), 3), round(min(q[1] for q in pts), 3),
            round(max(q[0] for q in pts), 3), round(max(q[1] for q in pts), 3)]


def write_meta(rig, model, layout, s):
    meta = dict(
        version=1,
        mm_per_unit=1.0 / s,
        W=model.W, H=model.H,
        panels=[dict(name=n, piece=model.panels[n].piece, kind=model.panels[n].kind,
                     label=model.panels[n].label, parent=model.panels[n].parent)
                for n in model.order],
        pieces={k: dict(label=p.label, slot=p.slot, sheet=layout["on_sheet"].get(k, 0),
                        anchor=list(p.anchor), is_card=p.is_card,
                        bounds=_piece_bounds(model, k), wrap=p.wrap)
                for k, p in model.pieces.items() if p.panels},
        sheets=[dict(size=list(sh.size), origin=list(sh.origin)) for sh in layout["sheets"]],
        flaps={str(k): v for k, v in model.flaps.items()},
        roofs={str(k): v for k, v in getattr(model, "roofs", {}).items()},
        prints={k: [v for row in layout["prints"][k] for v in row]
                for k, p in model.pieces.items() if p.panels},
    )
    rig["pop_meta"] = json.dumps(meta)


# ---------------------------------------------------------------- rebuild
def rebuild(scene, force=False):
    st = scene.popup
    if scene.get("pop_ink_editing"):  # the ink is out on the layout, which may move
        from . import ink
        ink.absorb(scene)
    s = 1.0 / st.mm_per_unit
    model, layout = make_model(scene)
    rig, card, lay = ensure_objects(scene)
    mesh = card.data
    if bpy.context.mode == "EDIT_MESH" and bpy.context.edit_object in (card, lay):
        st.status = "Leave Edit Mode to rebuild"
        return model
    if not force and mesh.get("pop_hash") and mesh.get("pop_hash") != mesh_hash(mesh):
        st.edited = True
        st.status = "Panels edited by hand: Rebuild resets their shapes"
        st.warnings = "\n".join(model.warnings)
        return model
    from . import holes as _holes
    _holes.follow_layout(scene, model, layout)  # strokes stay on their pieces
    cuts = _holes.collect(scene, model, layout)
    _holes.check_joins(model, cuts)
    groups = build_mesh(mesh, model, layout, s, cuts)
    ensure_material(mesh, scene)
    for obj in (card,):
        obj.vertex_groups.clear()
        for name in model.order:
            vg = obj.vertex_groups.new(name=name)
            by_w = {}
            for i, w in groups.get(name, ()):
                by_w.setdefault(round(w, 6), []).append(i)
            for w, ids in by_w.items():
                vg.add(ids, w, "REPLACE")
    from . import art
    art.release_orphans(scene, set(model.order))
    stage = st.stage_master is not None
    # a stage opens and shuts with the carousel, which never squashes it shut
    t0 = model.close_angle(st.paper_thickness) if st.keep_open and not stage else 0.0
    rig["pop_close"] = t0
    pulled = list(model.flaps) + list(model.pivots) + list(model.slides)
    # (a slider left over from a style that had one: the card works this one now)
    for k in [k for k in rig.keys() if k.startswith("pop_pull_")]:
        if k not in {pull_prop(u) for u in pulled}:
            del rig[k]
    for uid in pulled:
        name = pull_prop(uid)
        try:
            rig[name] = min(1.0, max(0.0, float(rig.get(name, 0.0))))  # keep it a float
        except (TypeError, ValueError):
            rig[name] = 0.0
        rig.id_properties_ui(name).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0,
                                          description="Pull the tab, or turn the "
                                          "pivot (0 to 1: as far as it goes)")
    build_rig(scene, rig, model, layout, s, t0)
    turn_rig(scene)
    ensure_solid(card, st)
    write_meta(rig, model, layout, s)
    from . import materials
    materials.apply(scene)
    from . import art as _art, colours as _colours
    from .ops import stale_paint_view
    _colours.heal(scene)  # flat painting colours never outlast painting
    stale_paint_view(scene)  # nor does painting's flat layout on the card
    try:
        _art.extend_tiles(scene)  # new mechanisms get their own place to paint
    except Exception as ex:  # never stop a rebuild over the paint texture
        print(f"Pop-Up Pro: art tiles not extended: {ex}")
    mesh["pop_hash"] = mesh_hash(mesh)
    st.edited = False
    st.warnings = "\n".join(model.warnings)
    st.status = f"{len(model.panels)} panels on {len(layout['sheets'])} sheet(s)"
    for o in (card, lay, rig):
        o.update_tag()
    from . import art
    art.refresh_material(scene)
    from . import images
    images.sync(scene)
    if stage:
        from . import carousel
        carousel.link_stage(scene)
    from . import debug
    from . import visibility
    visibility.refresh(scene)  # (wire and hidden mechanisms)
    debug.on_rebuild(scene)  # the plan view stays last on the card
    return model
