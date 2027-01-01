import math
import re

import bpy
from bpy.props import (BoolProperty, BoolVectorProperty, CollectionProperty, EnumProperty,
                       FloatProperty, FloatVectorProperty, IntProperty, PointerProperty,
                       StringProperty)

from . import live
from .images import PopupImage
from .materials import PopupPartMaterial


def _changed(self, context):
    live.schedule(context.scene)


def _head_base(self, context):
    """A new face pattern: its own landmarks, as it was made."""
    from .core.koala import DEFAULTS
    D = DEFAULTS.get(self.head_base)
    if D is not None:
        for k, v in (("head_nose", "nose"), ("head_brow", "brow"), ("head_muzzle", "muzzle"),
                     ("head_chin", "chin"), ("mouth_w", "mouth_w"), ("mouth_d", "mouth_d"),
                     ("head_jaw", "jaw"), ("ear_base", "cheek"), ("ear_size", "ear"),
                     ("mouth_out", "mouth_out"), ("mouth_down", "mouth_down")):
            setattr(self, k, round(D[v]))
        self.mouth_a = 0.0
    _changed(self, context)


def _layout_render(self, context):
    sc = self.id_data
    scenes = [sc]
    if self.is_carousel:
        from . import carousel
        scenes += carousel.stages(sc)
    from .build import layout_in_renders
    for s in scenes:
        lay = s.popup.layout
        if lay is not None:
            lay.hide_render = not layout_in_renders(s)


def _visibility(self, context):
    from . import visibility
    visibility.refresh(self.id_data)


def _redraw(self, context):
    wm = getattr(context, "window_manager", None) if context else None
    for win in (wm.windows if wm else []):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _plan(self, context, fn):
    from . import debug
    getattr(debug, fn)(self, context)


def _sym(self, context):
    if self.symmetric:
        self["phi_r"] = self.phi_l
        self["alpha_r"] = self.alpha_l
    elif self.get("glue_r", 0.0) <= 0.0:
        self["glue_r"] = self.glue  # start the right side as long as the left
    live.schedule(context.scene)


KINDS = [
    ("VFOLD", "V-fold", "Two halves glued along a V across a fold", "MOD_TRIANGULATE", 0),
    ("BOX", "Box fold", "Separate strip glued across a fold (parallel fold)", "MESH_CUBE", 1),
    ("BOXCUT", "Box layer", "Parallel fold cut out of the paper itself", "SNAP_FACE", 2),
    ("MOUTH", "Mouth", "Slit and two pairs of triangles cut into the paper; the jaws "
     "open as the card opens", "MOD_SIMPLEDEFORM", 3),
    ("CUBE", "Cube (180°)", "Box standing on one corner edge on the fold; rises as a "
     "card opens flat", "CUBE", 4),
    ("FLAP", "Flap", "Lift-the-flap worked by a pull tab, with its own Pull control",
     "MOD_CLOTH", 5),
    ("TUBE", "Tube", "Hexagon, box or recessed tube standing on two parallel strips "
     "either side of the fold", "MESH_CYLINDER", 6),
    ("TETHER", "Tether", "Wall from a tube's corner or crease to another tube or to a foot "
     "on a strip; pulled open by the tubes", "LINKED", 7),
    ("PYRAMID", "Pyramid", "Pyramid or tent standing on two parallel strips either side "
     "of the fold", "CONE", 8),
    ("FRAME", "Frame", "Stage frame across a carousel stage, glued to both pages; pulls "
     "flat when the stage is fully open", "IMAGE_PLANE", 9),
    ("FLOOR", "Floor", "Stage floor along the bottom edges of the pages", "TRIA_DOWN_BAR", 10),
    ("CEILING", "Ceiling", "Stage ceiling along the top edges of the pages", "TRIA_UP_BAR",
     11),
    ("STAGE", "Stage Set", "A stage standing in the card as a V-fold, with frames and a "
     "ceiling inside it", "IMAGE_BACKGROUND", 12),
    ("STANDUP", "Stand-up", "A picture held up off the background by a small bridge, or "
     "flat on a leg (a parallelogram stand-up)", "OUTLINER_OB_IMAGE", 13),
    ("ROOF", "Roof", "A peaked roof: the background is cut to a gable and a V-fold glued "
     "along its eaves rises to a ridge, level when the card or stage is fully open",
     "HOME", 14),
    ("PLATFORM", "Platform (45°)", "A raised platform on two legs glued either side of "
     "the fold, its top folding in a valley above the fold, propped square by 45° folds; "
     "it can stand off the centre", "MOD_SOLIDIFY", 15),
    ("RISER", "Rising Sheet (45°)", "A single sheet rising from the fold, held up half way "
     "between the pages by a 45° fold on each face", "OUTLINER_OB_FORCE_FIELD",
     16),
    ("DOUBLE45", "Double 45° Fold", "Two arms rising from one point on the fold, one up the "
     "card and one down it, while the top piece joining their tips twists round",
     "ORIENTATION_GIMBAL", 17),
    ("JACK", "Jack in the Box", "A figure on two pairs of 45° folds cut into a V-fold's "
     "crease, the V-fold its body: the chest leans back into the V as the card closes, "
     "the arms swing forward round it and the head rises",
     "OUTLINER_OB_ARMATURE", 18),
    ("PICTURE", "Paste-on", "A piece of card glued flat on any face: a box's top or front "
     "(a stand-up), a V-fold half, a 45° triangle, a page. It can reach past the face's "
     "edges", "IMAGE_DATA", 19),
    ("ZIGZAG", "Zig-zag Fold", "A strip of walls glued only by its two end walls along "
     "sticking strips set at an angle to the spine, every crease square to its bottom edge: "
     "the walls between zig-zag forward or back to a centre crease",
     "MOD_SCREW", 20),
    ("QUADS", "Multiple Quadrilaterals", "A back zig-zag on angled sticking strips with a "
     "front strip across the spine, joined each side by a side piece into a quadrilateral "
     "that folds flat", "MOD_LATTICE", 21),
    ("BOXEND", "Box with Ends", "A box glued to one page, one wall rising from the fold, "
     "pulled up by a 45° fold from the other page; pairs of 45° folds fill in its ends",
     "MESH_CUBE", 22),
    ("ARMS", "Flapping Arms", "Arms jutting out through slots in a V-fold's halves (or a "
     "box fold's front), glued to a back piece hanging behind it: they swing as the "
     "card opens", "MOD_ARMATURE", 24),
    ("CROSS", "Slotted Cross Piece", "A piece standing square across a rising sheet, "
     "slotted into it, held by a 45° fold onto one page or both",
     "SNAP_PERPENDICULAR", 23),
    ("SWING", "Arm Behind a Mask", "A picture swinging round in its own plane, pivoted on "
     "a small creased hinge hidden behind a mask layer, as the card opens",
     "DRIVER_ROTATIONAL_DIFFERENCE", 25),
    ("SLOT", "Slotted Piece", "A piece glued down on a page by a strip along the spine, "
     "jutting out through a slot cut in a face of another mechanism: the slot rides along "
     "it as the card opens and closes", "SNAP_EDGE", 27),
    ("HEAD", "Animal Face", "A mirrored low-poly face on the fold, glued down by its ears, "
     "facet for facet a hand-made koala's: it stands up as the card opens and crushes flat "
     "as it closes",
     "MONKEY", 26),
    ("PIVOT", "Pivot", "A disc of card turning on a face, held by a paper hub "
     "through a hole at its centre: a hub with arms and a cap, or a four pac-man paper "
     "fastener. It turns with its Turn slider, with the spread open", "DRIVER_ROTATIONAL_DIFFERENCE",
     29),
    ("PULLSLIDE", "Pull Tab Mechs (19 styles)", "A window in a page with a pull strip under it: pulling slides "
     "a second picture into the window in place of the first. With its own Pull control",
     "CON_FOLLOWPATH", 33),
    ("VPLAT", "V-fold Platform", "Two matching V-folds, one behind the other, carrying "
     "a platform on their halves' top edges: the platform stays parallel to the pages, a "
     "raised copy of the card, and another platform can stand on its centre crease",
     "MOD_ARRAY", 28),
    ("XFOLD", "Square on the Fold", "A square of card glued flat across the fold, creased "
     "on both diagonals: its top and bottom triangles stand up as two V-folds facing "
     "each other as the card closes (a box fold's 45° triangles turned inside out)",
     "MOD_TRIANGULATE", 30),
    ("BOUQUET", "Lily Bouquet", "Seven cone flowers in a hexagon across the fold, glued "
     "petal tip to petal tip, squashed flat when the card is shut and pulled open into a "
     "dome by two petal tips glued to the pages", "OUTLINER_OB_POINTCLOUD", 31),
    ("FORCEFIELD", "Force Field", "Seven short hexagonal tubes in a hexagon across the "
     "fold, a little narrower at the card end, glued face to face: squashed flat like "
     "paper honeycomb when shut, a dome of hexagons open", "MESH_ICOSPHERE", 32),
]

POINTS = [
    ("FL", "Front Left", "Front corner of the left side", "", 0),
    ("FR", "Front Right", "Front corner of the right side", "", 1),
    ("BL", "Back Left", "Back corner of the left side", "", 2),
    ("BR", "Back Right", "Back corner of the right side", "", 3),
    ("CF", "Front Crease", "Crease of the front pair, above the fold", "", 4),
    ("CB", "Back Crease", "Crease of the back pair, above the fold", "", 5),
]

_tube_items = []


def tube_items(self, context):
    global _tube_items
    items = [("0", "(pick a tube)", "", "", 0)]
    st = context.scene.popup if context and context.scene else None
    if st is not None:
        for m in st.mechs:
            if m.kind == "TUBE":
                items.append((str(m.uid), m.label, "", "MESH_CYLINDER", m.uid))
    _tube_items = items
    return _tube_items


def _get_from(self):
    return self.from_uid


def _set_from(self, v):
    self.from_uid = v
    live.schedule(bpy.context.scene)


def _get_to(self):
    return self.to_uid


def _set_to(self, v):
    self.to_uid = v
    live.schedule(bpy.context.scene)

FOLDS = [
    ("A", "On Top", "Sits on the box's top, against the back panel (step up)", "TRIA_UP", 0),
    ("B", "In Front", "Sits on the floor panel, against the box's front (step forward)",
     "TRIA_DOWN", 1),
    ("C", "Inset", "Pushed into the box's outer corner: a valley fold, opening inside "
     "the box", "TRIA_LEFT", 2),
    ("V", "Valley", "Between two peaks of a strap with several (Gully picks which)",
     "IPO_EASE_IN_OUT", 3),
]

_host_items = []


def _descendants(mechs, uid):
    out, frontier = set(), {uid}
    while frontier:
        nxt = {m.uid for m in mechs if m.host_uid in frontier and m.uid not in out}
        out |= nxt
        frontier = nxt
    return out


def crease_only(m):
    """A host with only its centre crease to stand on: no glue folds in front
    of or behind a half."""
    return m.kind in ("ZIGZAG", "QUADS") or (m.kind == "VFOLD" and m.shape == "ZIGZAG")


def is_angled(m, mechs):
    """A box fold built with angled glue lines, or with longer sides (a
    quadrilateral): it has no folds to stand on. A tower ignores both, so a
    tower isn't one."""
    if m.kind != "BOX" or (abs(m.fan_angle) <= 0.05 and (m.box_reach <= 0.05 or m.strap)):
        return False
    host = next((h for h in mechs if h.uid == m.host_uid), None) if m.host_uid else None
    return not (host is not None and host.kind == "TUBE" and m.wall.startswith("K"))


def default_fold(m, host):
    """Picked from Stands On: start on a fold of the host this kind can stand
    on (the Add menu picks its own)."""
    cut_in = m.kind in ("BOXCUT", "MOUTH")
    if host.kind in ("VFOLD", "ZIGZAG", "QUADS"):
        if crease_only(host) or cut_in or m.kind == "JACK":
            m["vside"] = 4  # on the crease
            m["on_crease"] = True
    elif host.kind == "BOX" and cut_in:
        # cut-ins need one piece of paper across the fold: a glued box's
        # inset fold, or a valley of a strap with several peaks
        m["fold"] = 3 if host.peaks > 1 else 2
    elif host.kind == "TUBE" and m.wall == "NONE" and not (
            host.roof == "FLAT" and host.roof_fold == "DIP"):
        m["wall"] = 1  # no roof crease to stand on: outside the left wall


def host_items(self, context):
    global _host_items
    items = [("0", "Card Spine", "Sit on the card's centre fold", "SNAP_MIDPOINT", 0)]
    st = context.scene.popup if context and context.scene else None
    if st is not None:
        bad = _descendants(st.mechs, self.uid) | {self.uid}
        cut_in = self.kind in ("BOXCUT", "MOUTH")  # (cut across a fold of one piece of paper)
        for m in st.mechs:
            if self.kind in ("FLAP", "TETHER", "ROOF", "PICTURE", "SLOT", "PIVOT", "XFOLD", "BOUQUET", "FORCEFIELD",
                             "PULLSLIDE") or \
                    m.uid in bad:
                continue
            if self.kind == "ARMS":  # (on a V-fold or a box fold)
                if m.kind in ("VFOLD", "BOX"):
                    items.append((str(m.uid), m.label, f"Through {m.label}",
                                  "MOD_ARMATURE", m.uid))
                continue
            if self.kind == "CROSS":  # (only on rising sheets)
                if m.kind == "RISER":
                    items.append((str(m.uid), m.label, f"Across {m.label}",
                                  "OUTLINER_OB_FORCE_FIELD", m.uid))
                continue
            if m.kind == "CROSS":
                if self.kind in ("STANDUP", "BOX", "VFOLD", "CUBE", "TUBE", "PYRAMID"):
                    items.append((str(m.uid), m.label, f"In the corner of one of "
                                  f"{m.label}'s 45° folds, where it meets the page",
                                  "SNAP_PERPENDICULAR", m.uid))
                continue
            if m.kind == "RISER":
                if self.kind in ("STANDUP", "BOX", "BOXCUT", "VFOLD", "MOUTH", "CUBE",
                                 "TUBE", "PYRAMID", "PLATFORM", "RISER", "SWING"):
                    items.append((str(m.uid), m.label, f"In a corner where {m.label} meets "
                                  f"a page, or on one of its 45° folds",
                                  "OUTLINER_OB_FORCE_FIELD", m.uid))
                continue
            if _flaplike(m):
                if self.kind in ("STANDUP", "BOX", "VFOLD", "CUBE", "TUBE", "PYRAMID"):
                    items.append((str(m.uid), m.label, f"In the gully between {m.label} "
                                  f"and its page, rising as the flap does",
                                  "MOD_PHYSICS", m.uid))
                continue
            if m.kind == "SWING":
                if self.kind in ("STANDUP", "BOX", "VFOLD", "CUBE", "TUBE", "PYRAMID",
                                 "PLATFORM", "SWING"):
                    items.append((str(m.uid), m.label, f"In the corner where {m.label}'s "
                                  f"mask folds off the page", "DRIVER_ROTATIONAL_DIFFERENCE",
                                  m.uid))
                continue
            if self.kind in ("FRAME", "FLOOR", "CEILING"):
                if m.kind == "STAGE":
                    items.append((str(m.uid), m.label, f"Stand in {m.label}",
                                  "IMAGE_BACKGROUND", m.uid))
                continue
            if self.kind == "JACK":  # only on a V-fold's crease (not a fan's)
                if m.kind == "VFOLD" and m.shape != "FAN":
                    items.append((str(m.uid), m.label, f"On {m.label}'s crease",
                                  "MOD_TRIANGULATE", m.uid))
                continue
            if m.kind == "VFOLD" and m.shape == "FAN":
                continue  # a fan's pleats carry nothing
            if m.kind == "VFOLD" and self.kind in ("STANDUP", "BOX", "BOXCUT", "VFOLD",
                                                   "MOUTH", "CUBE", "TUBE", "PYRAMID"):
                if crease_only(m):
                    items.append((str(m.uid), m.label, f"On {m.label}'s centre crease",
                                  "MOD_TRIANGULATE", m.uid))
                else:
                    items.append((str(m.uid), m.label, f"On {m.label}: its crease, or in "
                                  f"front of or behind a half", "MOD_TRIANGULATE", m.uid))
            elif m.kind in ("ZIGZAG", "QUADS") and self.kind in (
                    "STANDUP", "BOX", "BOXCUT", "VFOLD", "MOUTH", "CUBE", "TUBE", "PYRAMID"):
                items.append((str(m.uid), m.label, f"On {m.label}'s centre crease",
                              "MOD_SCREW" if m.kind == "ZIGZAG" else "MOD_LATTICE", m.uid))
            elif is_angled(m, st.mechs):
                continue  # nothing stands on an angled box fold (yet)
            elif m.kind == "STANDUP" and cut_in:
                continue  # a stand-up's folds join separate pieces of paper
            elif m.kind in ("BOX", "BOXCUT", "STANDUP"):
                items.append((str(m.uid), m.label, f"Sit on a fold of {m.label}",
                              "MESH_CUBE" if m.kind != "STANDUP" else "OUTLINER_OB_IMAGE",
                              m.uid))
            elif m.kind == "PLATFORM":
                items.append((str(m.uid), m.label, f"Stand on top of {m.label}, on the "
                              f"valley above the fold", "MOD_SOLIDIFY", m.uid))
            elif m.kind == "VPLAT":
                if self.kind in ("VPLAT", "VFOLD", "BOX", "CUBE", "TUBE", "STANDUP",
                                 "PYRAMID"):
                    items.append((str(m.uid), m.label, f"Stand on top of {m.label}, on its "
                                  f"platform's centre crease", "MOD_ARRAY", m.uid))
            elif m.kind in ("FLOOR", "CEILING") and cut_in:
                continue  # it meets its walls along glue tabs: separate pieces of paper
            elif m.kind in ("FLOOR", "CEILING"):
                items.append((str(m.uid), m.label, f"Sit in the corner where {m.label} "
                              f"meets a wall", "TRIA_DOWN_BAR" if m.kind == "FLOOR"
                              else "TRIA_UP_BAR", m.uid))
            elif m.kind in ("CUBE", "TUBE") and self.kind in ("STANDUP", "BOX", "CUBE",
                                                               "TUBE", "VFOLD", "PYRAMID"):
                items.append((str(m.uid), m.label, f"Stand outside a wall of {m.label}, "
                              f"where it meets the page" + (", or on its roof's crease"
                                                            if m.kind == "TUBE" else ""),
                              "CUBE" if m.kind == "CUBE" else "MESH_CYLINDER", m.uid))
            elif m.kind == "TUBE" and m.roof == "FLAT" and m.roof_fold == "DIP":
                items.append((str(m.uid), f"{m.label} roof", f"Sit on the centre crease of "
                              f"{m.label}'s roof", "MESH_CYLINDER", m.uid))
    _host_items = items
    return _host_items


def _host_get(self):
    return self.host_uid


def _flaplike(m):
    """A mechanism with a gully pop-ups can stand in (see core/model.py)."""
    return m.kind == "FLAP" or m.kind == "PULLSLIDE" and m.slide_style == "AUTOFLAP"


def fit_to_host(m, st):
    """Size a mechanism to sit inside the host-box fold it was just put on:
    half the host's panels, centred along it, so there's paper left round it
    to read as a step or an inset."""
    host = next((h for h in st.mechs if h.uid == m.host_uid), None)
    if host is not None and _flaplike(host):
        # in the gully: its spine the flap's hinge (Width long), its pages
        # the flap and the page under it (Length deep)
        was = st.live
        st["live"] = False
        try:
            # (to one side of the pull strip, which is glued under the
            # middle of the flap)
            auto = host.kind == "PULLSLIDE"
            Wf, Lf = (host.slide_w, host.slide_h) if auto else (host.width, host.length)
            Wf = max(Wf, 22.0) if auto else Wf
            y0 = 0.5 * Wf + 0.5 * min(10.0 if auto else host.strip, Wf - 2.0) + 3.0
            room = max(6.0, Wf - y0 - (7.0 if auto else 3.0))  # (leaving room for tabs)
            k = min(0.45 * Lf, room)
            m.y = round(y0, 1)
            if m.kind == "VFOLD":
                m.glue = m.height = round(k, 1)
            elif m.kind in ("BOX", "STANDUP"):
                m.width = round(k, 1)
                m.height = m.depth = round(min(0.6 * Lf, 0.8 * k), 1)
                if m.kind == "STANDUP":
                    m.img_w, m.img_h = round(1.3 * k, 1), round(1.2 * m.height, 1)
            elif m.kind in ("CUBE", "TUBE", "PYRAMID"):
                m.size = m.height = round(min(0.6 * Lf, k), 1)
            m.tab = min(m.tab, round(0.3 * k, 1))
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "CROSS":
        # small, in the corner of one of its 45° folds
        was = st.live
        st["live"] = False
        try:
            g = host.foot_size or 0.5 * (host.cross_width or 30.0)
            k = 0.25 * g  # (the foot and the cross piece are triangles here)
            m.y = round(0.45 * g, 1)
            if m.kind == "BOX":
                m.width = round(0.5 * g, 1)
                m.height = m.depth = round(k, 1)
            elif m.kind == "VFOLD":
                m.y = round(0.7 * g, 1)
                m.glue = m.height = round(k, 1)
            elif m.kind in ("CUBE", "TUBE", "PYRAMID"):
                m.size = m.height = round(0.8 * k, 1)
                m.x, m.depth = round(0.3 * k, 1), round(k, 1)
                m.front = m.back = round(0.3 * k, 1)
            elif m.kind == "STANDUP":
                m.height, m.depth, m.width = round(0.6 * k, 1), round(0.6 * k, 1), round(k, 1)
                m.img_w, m.img_h = round(1.5 * k, 1), round(1.2 * k, 1)
            m.tab = min(m.tab, round(0.3 * k, 1))
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "RISER" and m.kind != "CROSS":
        # in a corner of the sheet and a page (or on a 45° fold's crease):
        # small, near the sheet's foot, clear of the 45° folds at its ends
        was = st.live
        st["live"] = False
        try:
            k = 0.35 * min(host.height, host.width)
            if m.on_crease:
                k = 0.3 * host.brace_size
            # (along the sheet's foot: card positions; along a 45° fold's crease: its own)
            m.y = round(0.3 * host.brace_size if m.on_crease else host.y + 0.3 * host.width, 1)
            if m.kind in ("BOX", "BOXCUT"):
                m.width = round(0.4 * (host.width if not m.on_crease else host.brace_size), 1)
                m.height = m.depth = round(k, 1)
            elif m.kind in ("VFOLD",):
                m.glue = m.height = round(k, 1)
            elif m.kind == "MOUTH":
                m.jaw = round(0.6 * k, 1)
                m.upper = m.lower = round(0.4 * k, 1)
            elif m.kind in ("CUBE", "TUBE", "PYRAMID"):
                m.size = m.height = round(0.8 * k, 1)
                m.x, m.depth = round(0.3 * k, 1), round(k, 1)
                m.front = m.back = round(0.3 * k, 1)
            elif m.kind == "STANDUP":
                m.height, m.depth, m.width = round(0.6 * k, 1), round(0.6 * k, 1), round(k, 1)
                m.img_w, m.img_h = round(1.5 * k, 1), round(1.2 * k, 1)
            elif m.kind in ("PLATFORM", "RISER"):
                m.height, m.width = round(0.8 * k, 1), round(k, 1)
                m.depth = round(0.5 * k, 1)
            m.tab = min(m.tab, round(0.3 * k, 1))
        finally:
            st["live"] = was
        return
    if m.kind == "ARMS":
        # sized to the fold it goes through: high on a V-fold's crease, the
        # middle of a box fold's front corner
        if host is not None and host.kind in ("VFOLD", "BOX"):
            was = st.live
            st["live"] = False
            from .ops import unique_label
            m.label = unique_label(st.mechs, f"{host.label}: arms", m)
            if host.kind == "VFOLD":
                Lc = host.height
                m.arm_width = round(min(12.0, 0.18 * Lc), 1)
                m.arm_y = round(0.7 * Lc - 0.5 * m.arm_width, 1)
                m.arm_slot = round(max(3.0, min(14.0, 0.3 * host.glue)), 1)
                m.arm_len = round(0.25 * Lc, 1)
                m.arm_back = round(1.5 * m.arm_slot, 1)
            else:
                k = min(host.height, host.depth)
                m.arm_width = round(min(12.0, 0.3 * host.width), 1)
                m.arm_y = round(0.5 * (host.width - m.arm_width), 1)
                m.arm_slot = round(max(3.0, 0.35 * k), 1)
                m.arm_len = round(0.5 * k, 1)
                # (a box fold's corner opens out flat with the card: only a
                # back piece as long as the slots are far folds flat with it)
                m.arm_back = m.arm_slot
            st["live"] = was
        return
    if host is not None and host.kind == "SWING":
        # in the mask's corner: small, low on the mask
        was = st.live
        st["live"] = False
        try:
            g = host.swing_gap
            Hm = host.height if host.height >= 5.0 else g + 24.0
            k = round(0.35 * Hm, 1)
            m.y = round(host.y + 0.5 * g - 0.5 * Hm + 3.0, 1)
            if m.kind == "BOX":
                m.width, m.height, m.depth = round(0.5 * Hm, 1), k, k
            elif m.kind == "VFOLD":
                m.glue = m.height = k
            elif m.kind in ("CUBE", "TUBE", "PYRAMID"):
                m.size = m.height = round(0.8 * k, 1)
                m.x, m.depth = round(0.3 * k, 1), k
                m.front = m.back = round(0.3 * k, 1)
            elif m.kind == "STANDUP":
                m.width, m.height = round(0.5 * Hm, 1), k
                m.depth = min(m.depth, k)
                m.img_w, m.img_h = round(0.7 * Hm, 1), round(1.5 * k, 1)
                m.arm_len = round(0.5 * k, 1)
                m.arm_back = m.arm_slot
            elif m.kind == "SWING":
                m.swing_gap = round(0.4 * k, 1)
        finally:
            st["live"] = was
        return
    if m.kind == "CROSS":
        # across the sheet's middle, or beside the cross pieces already there
        if host is not None and host.kind == "RISER":
            was = st.live
            st["live"] = False
            others = [c.cross_pos for c in st.mechs if c.kind == "CROSS" and c != m
                      and c.host_uid == host.uid]
            from .ops import unique_label
            m.label = unique_label(st.mechs, f"{host.label}: cross piece", m)
            m.cross_width = round(min(m.cross_width, max(10.0, 0.6 * host.height)), 1)
            step = 0.5 * m.cross_width + 4.0
            half = 0.5 * host.width - 3.0
            if others:
                hi, lo = max(others) + step, min(others) - step
                m.cross_pos = round(hi if hi <= half else max(lo, -half), 1)
            st["live"] = was
        return
    if host is not None and host.kind in ("FLOOR", "CEILING"):
        # in the corner: clear of the floor's own tab along the wall
        k = max(host.tab + 12.0 + 3.0, 0.15 * host.depth)
        was = st.live
        st["live"] = False
        try:
            if m.kind in ("BOX", "BOXCUT"):
                m.height = m.depth = k
                m.width = 0.25 * host.depth
                m.y = 0.3 * host.depth
            elif m.kind == "VFOLD":
                m.height = m.glue = 0.8 * k
                m.y = 0.4 * host.depth
            elif m.kind == "CUBE":
                m.size = m.height = 0.6 * k
                m.y = 0.3 * host.depth
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "VFOLD" and m.kind == "JACK":
        was = st.live
        st["live"] = False
        try:
            m["on_crease"] = True  # a jack is cut into the top of the crease
            m["vside"] = 4
            _fit_jack(m, host)
        finally:
            st["live"] = was
        return
    if host is not None and (host.kind in ("ZIGZAG", "QUADS") or
                             host.kind == "VFOLD" and host.shape in ("ZIGZAG", "M")):
        # on the centre crease: its two centre faces (or halves) are the pages
        was = st.live
        st["live"] = False
        try:
            d = host.to_dict()
            widths = [float(x) for x in str(d.get("faces", "30")).split(",") if x.strip()]
            if host.kind == "VFOLD" and host.shape == "M":
                g, L = host.m_inner, host.height
            else:
                g, L = (widths[-1] if widths else 20.0), host.height
            k = 0.35 * min(g, L)
            m.y = round(0.3 * L, 1)
            if m.kind in ("BOX", "BOXCUT"):
                m.width, m.height, m.depth = round(0.4 * L, 1), round(k, 1), round(k, 1)
            elif m.kind == "VFOLD":
                m.glue = m.height = round(k, 1)
            elif m.kind == "MOUTH":  # a small one, half way up, clear of the bottom
                m.jaw = round(0.6 * k, 1)
                m.upper = m.lower = round(min(0.15 * L, 0.6 * k), 1)
                m.y = round(0.5 * L, 1)
            elif m.kind in ("CUBE", "TUBE"):
                m.size = m.height = round(k, 1)
            elif m.kind == "STANDUP":
                m.height = round(k, 1)
            m.tab = min(m.tab, round(0.3 * k, 1))
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "VFOLD":
        # on a half's glue line: the half is the background, the page the floor
        was = st.live
        st["live"] = False
        try:
            g, L = host.glue, host.height
            if m.vside == "V":  # on the crease: the halves are its pages
                k = 0.35 * min(g, L)
                if m.kind in ("BOX", "BOXCUT"):
                    m.height = m.depth = k
                    m.width = 0.35 * L
                    m.y = 0.3 * L
                elif m.kind == "VFOLD":
                    m.glue = m.height = k
                    m.y = 0.3 * L
                elif m.kind == "STANDUP":
                    m.height, m.depth, m.width = 0.6 * k, 0.6 * k, 0.2 * L
                    m.img_w, m.img_h = 0.4 * L, 1.2 * k
                    m.y = 0.4 * L
                elif m.kind == "JACK":  # the V-fold is its body: chest at its top
                    _fit_jack(m, host)
                elif m.kind == "MOUTH":
                    m.jaw = 0.6 * k
                    m.upper = m.lower = 0.15 * L
                    m.y = 0.5 * L
                elif m.kind == "CUBE":  # in the V, up the crease, clear of the page
                    m.size = m.height = 0.7 * k
                    m.y = 0.4 * L
                elif m.kind in ("TUBE", "PYRAMID"):
                    m.x, m.height = 0.25 * k, 0.7 * k
                    m.depth = 0.4 * L
                    m.front = m.back = 0.35 * k
                    m.y = 0.3 * L
                return
            # in front of (or behind) a half: the half is the background, the
            # page the floor, positions out along the glue line
            s_ = 0.25 * min(g, L)
            if m.kind == "CUBE":
                m.size = m.height = s_
                m.y = 0.2 * g
                return
            if m.kind in ("TUBE", "PYRAMID"):
                m.x, m.depth, m.height = 0.1 * g, 0.35 * g, 0.25 * L
                m.front = m.back = 0.15 * g
                m.y = 0.15 * g
                return
            if m.kind == "VFOLD":
                m.glue = m.height = s_
                m.y = 0.3 * g
                # (the half and the page open only as far as the half's own
                # angle: a V leaning out past that pokes through the page)
                m.alpha_l = m.alpha_r = min(m.alpha_l, 55.0)
                return
            if m.kind == "STANDUP":
                m.width = 0.3 * g
                m.y = 0.35 * g
                m.height = 0.35 * L
                m.depth = 0.25 * g
                m.img_w = 0.5 * g
                m.img_h = 0.6 * L
            elif m.kind == "BOX":
                m.width = 0.4 * g
                m.y = 0.3 * g
                m.height = m.depth = 0.25 * min(g, L)
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "TUBE" and m.wall.startswith("K"):
        # a tower up the inside corner: square, a little taller than the walls
        was = st.live
        st["live"] = False
        try:
            k = round(min(0.3 * host.depth, 0.4 * max(host.front, host.x), 25.0), 1)
            m.height = m.depth = k
            m.width = round(1.4 * host.height, 1)
            m.y = 0.0
            m.tab = min(m.tab, round(0.6 * k, 1))
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "CUBE" and m.wall == "NONE" and \
            host.lid in ("DIP", "STRUT") and host.roof == "NONE" and not host.collar:
        # along a dipped lid's crease, from the front corner: small enough
        # to stand in the valley clear of the lid's edges
        was = st.live
        st["live"] = False
        try:
            s_ = min(host.size, host.size_r or host.size)
            k = round(0.3 * s_, 1)
            Lh = s_ * 1.4142
            m.y = round(0.25 * Lh, 1)
            if m.kind == "CUBE":
                m.size, m.size_r, m.height = 0.7 * k, 0.0, 0.7 * k
            elif m.kind in ("BOX", "BOXCUT"):
                m.height = m.depth = k
                m.width = round(0.4 * Lh, 1)
            elif m.kind == "VFOLD":
                m.glue = m.height = k
            elif m.kind == "STANDUP":
                m.height = m.depth = 0.8 * k
                m.width = round(0.3 * Lh, 1)
            elif m.kind in ("TUBE", "PYRAMID"):
                m.x, m.height, m.depth = 0.25 * k, 0.7 * k, round(0.4 * Lh, 1)
                m.front = m.back = 0.35 * k
        finally:
            st["live"] = was
        return
    if host is not None and host.kind in ("CUBE", "TUBE") and not (
            host.kind == "TUBE" and m.wall == "NONE" and host.roof == "FLAT"
            and host.roof_fold == "DIP"):
        # outside a wall, at its foot: the wall the background, the page the floor
        was = st.live
        st["live"] = False
        try:
            if m.wall == "NONE":
                m["wall"] = 1  # the left wall
            if host.kind == "CUBE":
                ww = host.size if m.wall == "L" or host.size_r <= 0 else host.size_r
            else:
                ww = host.depth
            k = 0.3 * min(ww, host.height)
            if m.kind == "CUBE":
                m.size, m.size_r, m.height = k, 0.0, k
            elif m.kind in ("BOX", "BOXCUT"):
                m.height = m.depth = k
                m.width = 0.4 * ww
            elif m.kind == "STANDUP":
                m.height = m.depth = 0.8 * k
                m.width = 0.25 * ww
                m.img_w, m.img_h = 0.5 * ww, 1.4 * k
            elif m.kind == "VFOLD":
                m.glue = m.height = k
                # (a wall's foot opens only square: a V that leans out past
                # it pokes through the page; this stands in the corner)
                m.alpha_l = m.alpha_r = 50.0
            elif m.kind in ("TUBE", "PYRAMID"):
                _fit_tube(m, k, ww, 0.0)
            m.y = 0.3 * ww
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "STAGE":
        was = st.live
        st["live"] = False
        try:
            if m.kind == "FRAME":
                n = sum(1 for x in st.mechs if x.kind == "FRAME" and x.host_uid == host.uid)
                m.x = host.glue - 1.0 if n <= 1 else max(8.0, host.glue * (1 - 0.25 * (n - 1)))
                m.y, m.height = 0.0, host.height
            elif m.kind in ("FLOOR", "CEILING"):
                m.depth = host.glue
        finally:
            st["live"] = was
        return
    if host is not None and host.kind == "VPLAT":
        # on the platform: a smaller one of the same, set back from its front
        was = st.live
        st["live"] = False
        try:
            k = 0.8
            room = host.width * math.sin(math.radians(host.phi_l))
            if m.kind == "VPLAT":
                # the same, each layer pointing the other way, its glue lines
                # (and tabs) kept on the platform under it
                m.phi_l, m.alpha_l = host.phi_l, host.alpha_l
                m.vplat_down = not host.vplat_down
                m.height = round(k * host.height, 1)
                m.tab = min(m.tab, round(0.2 * host.depth, 1))
                ph = math.radians(host.phi_l)
                kt = abs(math.cos(ph)) / max(math.sin(ph), 1e-6)
                # (its tabs fold in towards the way its V-folds point: room for
                # them past the back V-fold, up or down the fold)
                m_lo, m_hi = (m.tab + 1.0, 2.0) if m.vplat_down else (2.0, m.tab + 1.0)
                xh = host.width * math.sin(ph)
                for share in (0.8, 0.7, 0.6, 0.5, 0.4):
                    Dc = share * host.depth
                    room = host.depth - Dc - m_lo - m_hi
                    X = min(k * xh, room / (2 * kt) if kt > 1e-6 else xh)
                    if X >= 0.5 * xh:
                        break
                X = max(X, 5.0)
                m.depth = round(Dc, 1)
                m.width = round(X / math.sin(ph), 1)
                m.tab = min(m.tab, round(0.3 * Dc, 1))
                # (half way along the room left between the glue lines' ends)
                lo = host.y + m_lo + (2 * X * kt if not host.vplat_down and m.vplat_down
                                      else 0.0)
                hi = host.y + host.depth - Dc - m_hi - (2 * X * kt if host.vplat_down and
                                                        not m.vplat_down else 0.0)
                m.y = round(0.5 * (lo + max(lo, hi)), 1)
            else:
                m.y = round(host.y + 0.25 * host.depth, 1)
                if m.kind == "VFOLD":
                    m.glue = m.height = round(0.6 * room, 1)
                elif m.kind in ("BOX", "STANDUP"):
                    m.width = round(0.5 * host.depth, 1)
                    m.height = m.depth = round(0.5 * room, 1)
                elif m.kind in ("CUBE", "TUBE", "PYRAMID"):
                    m.size = m.height = round(0.5 * min(room, host.depth), 1)
                m.tab = min(m.tab, round(0.2 * room, 1))
        finally:
            st["live"] = was
        return
    if host is None or host.kind not in ("BOX", "BOXCUT", "TUBE", "STANDUP", "PLATFORM"):
        return
    if host.kind == "TUBE":  # the roof's crease: a half each side, as long as the tube
        room, w = host.x, host.depth
    elif host.kind == "PLATFORM":  # the valley in its top: a half each side, Out wide
        room, w = min(host.depth, host.depth_r or host.depth), host.width
    else:
        a, b, w = host.height, host.depth, host.width  # left page, right page, along spine
        room = {"A": b, "B": a, "C": min(a, b)}.get(m.fold, min(a, b))
    k = 0.5 * room
    was = st.live
    st["live"] = False
    try:
        if host.kind == "STANDUP":
            w = host.img_w  # the picture is what there is room on (from its bridge's start)
            hy = host.y
        elif host.kind == "PLATFORM":
            hy = host.y
        else:
            hy = host.y
            k_ = math.tan(math.radians(host.slant))  # a slanted strip's folds move up or down
            np_ = max(1, host.peaks) if host.kind == "BOX" else 1
            a_, b_ = host.height, host.depth
            if m.fold == "V" and np_ > 1:
                # a valley between two peaks: x where it lies when flat
                g_ = max(1, min(m.gully, np_ - 1))
                x_ = -a_ + g_ * (a_ + b_) / np_
                room = min(a_, b_) / np_
                k = 0.5 * room
                hy += k_ * x_
            else:
                hy += {"A": -k_ * a_, "B": k_ * b_, "C": k_ * (b_ - a_)}.get(m.fold, 0.0)
                if np_ > 1 and m.fold in ("A", "B"):
                    room = min(room, (b_ if m.fold == "A" else a_) / np_)
                    k = 0.5 * room
        if m.kind in ("BOX", "BOXCUT"):
            m.height = m.depth = k
            m.width = 0.5 * w
            m.y = hy + 0.25 * w
        elif m.kind == "STANDUP":
            m.height = m.depth = k
            m.width = 0.25 * w
            m.img_w = 0.5 * w
            m.img_h = 1.6 * k
            m.y = hy + 0.5 * w - 0.5 * m.width
        elif m.kind == "VFOLD":
            m.height = m.glue = 0.8 * k
            m.y = hy + 0.25 * w
        elif m.kind == "MOUTH":
            m.jaw = 0.6 * k
            m.upper = m.lower = min(0.25 * w, 0.6 * k)
            m.y = hy + 0.5 * w
        elif m.kind == "CUBE":
            m.size = m.height = 0.6 * k
            m.y = hy + 0.25 * w
        elif m.kind in ("TUBE", "PYRAMID"):
            _fit_tube(m, k, w, hy)
        if host.kind == "STANDUP":
            m.tab = min(m.tab, round(0.3 * k, 1))  # (a stand-up's leg is narrow)
    finally:
        st["live"] = was


def _fit_jack(m, host):
    """A jack at the top of a V-fold's crease, as big as its halves allow:
    its chest's folds (G out each side, G down the crease) on the paper."""
    d = host.to_dict()
    L = host.height
    sides = [(d["alpha_l"], d["glue"]), (d["alpha_r"], d.get("glue_r", d["glue"]))]
    G = min(0.4 * L, min(0.7 * g * math.sin(math.radians(a)) for a, g in sides))
    G = max(2.0, G)
    # a half's top edge runs parallel to its glue edge: where it slopes down
    # outwards, start the arms lower so the chest's corners stay on it
    drop = max([0.0] + [-G * math.cos(math.radians(a)) / max(math.sin(math.radians(a)), 1e-3)
                        for a, g in sides])
    m.height = m.depth = round(G, 1)
    m.y = round(max(G + 1.0, L - drop - 0.5), 1)


def _fit_tube(m, k, w, y0):
    """A tube (or pyramid) sized to a host's fold: strips a little either
    side of it."""
    m.x = 0.35 * k
    m.height = 0.8 * k
    m.depth = 0.45 * w
    m.front = m.back = max(m.x, 0.45 * k)
    m.y = y0 + 0.25 * w


def _host_set(self, value):
    self.host_uid = value
    st = bpy.context.scene.popup
    if value:
        host = next((h for h in st.mechs if h.uid == value), None)
        if host is not None:
            default_fold(self, host)
        fit_to_host(self, st)
    live.schedule(bpy.context.scene)


def _face_nose_get(self):
    return max(0.0, self.height - self.face_brow)


def _face_nose_set(self, value):
    self.height = max(2.0, value + self.face_brow)


def _face_brow_set(self, value):
    nose = max(0.0, self.height - self.get("face_brow", 8.0))
    self["face_brow"] = max(0.0, value)
    self.height = max(2.0, nose + self["face_brow"])


def _face_brow_get(self):
    return self.get("face_brow", 8.0)


def _face_dia_get(self):
    return 2.0 * self.x


def _face_dia_set(self, value):
    lean = self.cone_lean
    self.x = max(2.0, 0.5 * value)
    self.cone_lean = lean


def _cone_lean_get(self):
    if self.cone_top <= 0.05:
        return 0.0  # (Top Radius 0: straight up)
    return math.degrees(math.atan2(self.x - self.cone_top, max(self.height, 0.1)))


def _cone_lean_set(self, value):
    if abs(value) < 0.05:
        self.cone_top = 0.0
    else:  # (never to a point: 1 mm across at the least)
        self.cone_top = max(1.0, self.x - self.height * math.tan(math.radians(value)))


def _fold_changed(self, context):
    if self.host_uid:
        fit_to_host(self, context.scene.popup)
    live.schedule(context.scene)


def _ink_in_front_changed(self, context):
    from . import art
    from .naming import N
    obj = bpy.data.objects.get(N(context.scene, art.SKETCH))
    if obj is not None and obj.mode == "PAINT_GREASE_PENCIL":
        obj.show_in_front = self.ink_in_front


def _opens_to_changed(self, context):
    rig = self.rig
    if rig is not None and "pop_open" in rig:
        top = self.open_max
        rig.id_properties_ui("pop_open").update(max=top, soft_max=top)
        if rig["pop_open"] > top:
            rig["pop_open"] = top
    _changed(self, context)


def _vside_changed(self, context):
    # (On the Crease, a floor's or ceiling's checkbox, says the same thing)
    self["on_crease"] = self.vside == "V"
    _fold_changed(self, context)


def _on_crease_changed(self, context):
    if self.on_crease != (self.vside == "V"):
        self["vside"] = 4 if self.on_crease else 0
    _changed(self, context)


@bpy.app.handlers.persistent
def on_load(*_args):
    for scene in bpy.data.scenes:
        sync_folds(scene)


def sync_folds(scene):
    """Older files: On the Crease could be left on, unseen, while Fold showed
    a half (the crease won). Show what is built. And a rising sheet's own
    Slotted Cross Pieces become mechanisms of their own (v0.84)."""
    for m in scene.popup.mechs:
        if m.on_crease and m.vside != "V":
            m["vside"] = 4
    from .ops import split_crosses
    st = scene.popup
    for u in [m.uid for m in st.mechs if m.kind == "RISER" and m.slotted]:
        split_crosses(st, next(x for x in st.mechs if x.uid == u))
    for m in st.mechs:  # (0.86.0's even bite steps: each its own, v0.86.2)
        migrate_bite(m)
        # (before v0.97 a box fold's disc went on both pairs of triangles)
        if "tri_disc_b" not in m and m.tri45 == "BOTH" and m.tri_disc != "NONE":
            m["tri_disc_b"] = 1 if m.tri_disc == "FRONT" else 2


def migrate_bite(m):
    if m.bite_steps > 1 and not len(m.bite_more):
        n, b = m.bite_steps, m.bite_len
        m["bite_len"] = b
        for _ in range(n - 1):
            s = m.bite_more.add()
            s["length"], s["angle"] = b / n, m.bite_step_angle
        m["bite_steps"] = 1


def _line_siblings(ln):
    path = ln.path_from_id()
    try:
        coll = ln.id_data.path_resolve(path[:path.rindex("[")])
    except (ValueError, AttributeError):
        return []
    return [x for x in coll if x.group == ln.group and x != ln]


def _line_expand(self, context):
    if self.group:
        for ln in _line_siblings(self):
            ln["expanded"] = self.expanded


def _line_xform(self, context):
    """Flip, Turn and Move act on the whole shape: every line added with it."""
    if self.group:
        for ln in _line_siblings(self):
            for k in ("flip", "turn", "move_x", "move_y"):
                ln[k] = getattr(self, k)
    live.schedule(context.scene)


class PopupBiteStep(bpy.types.PropertyGroup):
    """A step of a V-fold's bite after the first: creased square across the
    step before's seam, Length further on, its seam turning Turn further."""
    length: FloatProperty(name="Length", description="How far on from the step before's "
                          "crease (along its seam) this step's crease is, in mm",
                          default=10.0, min=1.0, soft_max=100.0, update=_changed)
    angle: FloatProperty(name="Turn", description="How much further this step's seam "
                         "turns than the step before's (the angle cut out each side, on "
                         "top of the steps before), in degrees", default=10.0, min=0.0,
                         max=60.0, update=_changed)


class PopupLine(bpy.types.PropertyGroup):
    """An extra crease or cut on a V-fold piece, in the piece's own pattern:
    x across (the centre fold at 0, the left half negative), y up the centre
    fold from the V point (mm)."""
    kind: EnumProperty(name="Kind", items=[
        ("CREASE", "Crease", "Extra fold line"),
        ("CUT", "Cut", "Slit through the paper"),
        ("JOIN", "Join Tab", "A crease whose far side (towards the centre fold) is a "
         "glue tab: it is glued back to back with its mirror image, joining two parts "
         "cut apart at the centre (a peaked roof from the card)")], update=_changed)
    mirror: BoolProperty(name="Mirror", description="Copy the line onto the other half "
                         "(mirrored across the centre fold)", default=True, update=_changed)
    x0: FloatProperty(name="Start X", description="Across from the centre fold (mm, "
                      "left half negative)", default=0.0, soft_min=-150.0, soft_max=150.0,
                      update=_changed)
    y0: FloatProperty(name="Start Y", description="Up the centre fold from the V point (mm)",
                      default=30.0, soft_min=-50.0, soft_max=200.0, update=_changed)
    x1: FloatProperty(name="End X", default=-20.0, soft_min=-150.0, soft_max=150.0,
                      update=_changed)
    y1: FloatProperty(name="End Y", default=20.0, soft_min=-50.0, soft_max=200.0,
                      update=_changed)
    path: StringProperty(description="Drawn line: its points as JSON (overrides the ends)")
    by_angle: BoolProperty(name="By Angle", default=False, update=_changed,
                           description="Set the line by its start, an angle and a length "
                           "instead of its two ends")
    angle: FloatProperty(name="Angle", description="Angle from straight up the centre fold, "
                         "turning towards the left (degrees): 90 runs straight out to the "
                         "left, over 90 runs down", default=60.0, min=-180.0, max=180.0,
                         update=_changed)
    length: FloatProperty(name="Length", description="How far it runs (mm); running past "
                          "the edge of the paper is fine", default=100.0, min=1.0,
                          soft_max=500.0, update=_changed)

    group: IntProperty(description="Lines added together as one shape (a preset) share it")
    shape_name: StringProperty(name="Shape", description="The shape these lines make")
    expanded: BoolProperty(name="Show Lines", default=False, update=_line_expand,
                           description="Show the shape's lines one by one")
    pivot_x: FloatProperty()  # the shape's centre as added: Turn turns about it
    pivot_y: FloatProperty()
    flip: BoolProperty(name="Flip Across Fold", default=False, update=_line_xform,
                       description="Mirror the shape to the other side of the fold it "
                       "starts from (a box: from over the top to down the front)")
    turn: FloatProperty(name="Turn", subtype="ANGLE", default=0.0, min=-2 * math.pi,
                        max=2 * math.pi, update=_line_xform,
                        description="Turn the shape about its centre")
    move_x: FloatProperty(name="Move X", default=0.0, soft_min=-150.0, soft_max=150.0,
                          update=_line_xform, description="Move the shape across (mm)")
    move_y: FloatProperty(name="Move Y", default=0.0, soft_min=-150.0, soft_max=150.0,
                          update=_line_xform, description="Move the shape along (mm)")

    def base_points(self):
        if self.path:
            import json
            try:
                return [tuple(q) for q in json.loads(self.path)]
            except ValueError:
                pass
        if self.by_angle:
            a = math.radians(self.angle)
            return [(self.x0, self.y0), (self.x0 - self.length * math.sin(a),
                                         self.y0 + self.length * math.cos(a))]
        return [(self.x0, self.y0), (self.x1, self.y1)]

    def points(self):
        pts = self.base_points()
        if not (self.flip or self.turn or self.move_x or self.move_y):
            return pts
        if self.group:
            px, py = self.pivot_x, self.pivot_y
        else:
            px = 0.5 * (min(q[0] for q in pts) + max(q[0] for q in pts))
            py = 0.5 * (min(q[1] for q in pts) + max(q[1] for q in pts))
        if self.flip:
            pts = [(-x, y) for x, y in pts]
            px = -px
        if self.turn:
            c, s_ = math.cos(self.turn), math.sin(self.turn)
            pts = [(px + (x - px) * c - (y - py) * s_, py + (x - px) * s_ + (y - py) * c)
                   for x, y in pts]
        return [(x + self.move_x, y + self.move_y) for x, y in pts]


def _strap(self, context):
    """Strap on: both sides the same, named a strap; off: a box fold again."""
    import re
    from .ops import unique_label
    st = context.scene.popup
    if self.strap:
        self["depth"] = self.height
    base, other = ("Strap", "Box fold") if self.strap else ("Box fold", "Strap")
    if re.fullmatch(re.escape(other) + r" \d+", self.label):
        self.label = unique_label(st.mechs, base, self)
    _changed(self, context)


def _round_changed(self, context):
    """A tube front or back made round starts as a half circle (each wall a
    quarter of the circle through the strips); round both ways, a tube that
    still has a made-up name becomes a cylinder."""
    import math
    import re
    st = context.scene.popup if context and context.scene else None
    if st is not None and self.kind == "TUBE":
        was = st.live
        st["live"] = False
        try:
            half = round(0.5 * math.pi * self.x, 1)
            if self.front_style == "ROUND" and self.front < half - 0.05:
                self.front = half
            if self.back_style == "ROUND" and self.back < half - 0.05:
                self.back = half
            new = "Cylinder" if (self.front_style == "ROUND" and
                                 self.back_style == "ROUND") else "Tube"
            mt = re.fullmatch(r"(Tube|Cylinder) \d+", self.label or "")
            if mt and mt.group(1) != new:
                from .ops import unique_label
                self.label = unique_label(st.mechs, new, self)
        finally:
            st["live"] = was
    _changed(self, context)


SHAPE_NAMES = {"QUAD": "V-fold", "TRI": "Beak", "BEAK_L": "Beak", "BEAK_R": "Beak",
               "PYRAMID": "Pyramid on a V",
               "FAN": "Fan", "M": "M-fold", "ZIGZAG": "Zig-zag"}


def _m_trouble(m, st):
    """What goes wrong with M-fold m as it stands (its own warnings)."""
    from .core.model import Model
    lab = m.label or ""
    try:
        model = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
    except Exception:  # (any failure counts as trouble)
        return ["failed"]
    return [w for w in model.warnings if w.startswith(lab + ":")]


def _settle_m(m, st):
    """A V-fold just made an M-fold: the M's angles only meet over part of
    the range of the V's, so take the first lean and lift (A, B) near the
    stock A 80, B 60 that stands, opens and closes cleanly. On another piece
    its own lean is tried first (it was set to stand clear of that piece's
    corner)."""
    a0 = m.alpha_l
    tries = [(80.0, 60.0)] if not m.host_uid else [(a0, 60.0), (a0, 80.0)]
    tries += [(a, b) for a in (80.0, 70.0, 65.0, 55.0, 50.0) for b in (60.0, 80.0, 70.0, 50.0)
              if (a, b) not in tries]
    m.symmetric = True
    for a, b in tries:
        m.alpha_l, m.phi_l = a, b
        if not _m_trouble(m, st):
            return
    m.alpha_l, m.phi_l = tries[0]


def _shape_changed(self, context):
    """A V-fold given another shape takes that shape's name (if it still has
    a made-up one) and, for an M-fold, angles that stand it up."""
    import re
    st = context.scene.popup if context and context.scene else None
    if self.shape == "M" and st is not None:
        # the M's own lengths sized to this V-fold: still the stock ones (made
        # for a 40 mm glue line), or longer than its glue line or crease, they
        # spawn outer panels out of all proportion to the halves
        g, L = self.glue, self.height
        if (self.m_inner, self.m_outer_len, self.m_outer_h) == (30.0, 30.0, 40.0) \
                or self.m_inner > 0.9 * g or self.m_outer_h > 0.9 * L:
            was = st.live
            st["live"] = False
            try:
                self.m_inner = self.m_outer_len = round(max(3.0, min(30.0, 0.75 * g)), 1)
                self.m_outer_h = round(max(3.0, min(40.0, 0.8 * L)), 1)
            finally:
                st["live"] = was
    new = SHAPE_NAMES.get(self.shape, "V-fold")
    bases = "|".join(re.escape(b) for b in set(SHAPE_NAMES.values()))
    mt = re.fullmatch(rf"({bases}) \d+", self.label or "")
    if st is not None and mt and mt.group(1) != new:
        was = st.live
        st["live"] = False
        try:
            if self.shape == "M":
                # standing well up, opening flat: A 80, B 60, C = D 120, E = F 60
                self.m_d, self.m_e, self.m_free = 120.0, 60.0, False
                _settle_m(self, st)
            elif self.shape == "PYRAMID":
                self.symmetric, self.phi_l = True, 45.0
                self.glue = self.height = 40.0
            elif self.shape == "ZIGZAG":
                # glue lines running down and out, the walls a way out on them
                self.phi_l, self.symmetric = 120.0, True
                self.glue_from = self.glue_from or 20.0
                self.glue = min(self.glue, 25.0)
            from .ops import unique_label
            self.label = unique_label(st.mechs, new, self)
        finally:
            st["live"] = was
    elif st is not None and self.shape == "M" and _m_trouble(self, st):
        # (named by hand: its angles kept unless they don't make an M-fold)
        was = st.live
        st["live"] = False
        try:
            self.m_d, self.m_e, self.m_free = 120.0, 60.0, False
            _settle_m(self, st)
        finally:
            st["live"] = was
    _changed(self, context)


_pic_on_items = []
_pic_face_items = []


def pic_on_items(self, context):
    """What a picture can be glued on: the card, or any other mechanism."""
    global _pic_on_items
    items = [("0", "Card", "A page of the card", "FILE_BLANK", 0)]
    st = context.scene.popup if context and context.scene else None
    if st is not None:
        for m in st.mechs:
            if m.uid != self.uid and m.kind not in ("PICTURE", "SLOT", "PIVOT"):
                items.append((str(m.uid), m.label, f"A face of {m.label}", "MESH_PLANE", m.uid))
    _pic_on_items = items
    return _pic_on_items


def _pic_on_get(self):
    return self.host_uid


def _pic_on_set(self, v):
    self.host_uid = v
    faces = [it[0] for it in pic_face_items(self, bpy.context) if it[0] != "NONE"]
    if faces and self.face not in faces:
        self.face = faces[0]
    live.schedule(bpy.context.scene)


def pic_faces(st, uid):
    """(panel name, label) of the faces a picture can go on, of one
    mechanism (uid 0: the card's pages), from the last build."""
    meta = live.meta(st.rig) if st is not None and st.rig is not None else None
    out = []
    if not meta:
        return out
    from .core.align import uid_of
    ends = {}  # (strips and bows are built in short bands: just the last of each)
    for p in meta["panels"]:
        g = re.match(r"(Auto\d+(?:Strip|Bow))\.P(\d+)$", p["name"])
        if g and p["kind"] != "tab":
            ends[g[1]] = max(ends.get(g[1], 0), int(g[2]))
    for p in meta["panels"]:
        if p["kind"] == "tab" or re.search(r"\.Leg[LR]\d+$|^Auto\d+Woven", p["name"]):
            continue  # (a back-to-back pair's bend: its top takes the pictures)
        g = re.match(r"(Auto\d+(?:Strip|Flap|Bow))\.P(\d+)$", p["name"])
        if g and int(g[2]) != ends.get(g[1], 0):
            continue  # (and only the flap itself, not its tabs)
        u = uid_of(p["name"]) or 0
        if (uid == 0 and p["kind"] == "page") or (uid and u == uid and p["kind"] != "page"):
            label = p["label"].split(": ", 1)[-1]
            if g and g[1] in ends:
                label += "'s end"
            out.append((p["name"], label[:1].upper() + label[1:]))
    return out


def pic_face_items(self, context):
    global _pic_face_items
    st = context.scene.popup if context and context.scene else None
    items = [(n, lab, "", "MESH_PLANE", i + 1)
             for i, (n, lab) in enumerate(pic_faces(st, self.host_uid))]
    _pic_face_items = items or [("NONE", "(build first)", "", "ERROR", 0)]
    return _pic_face_items


def _pic_face_get(self):
    for it in pic_face_items(self, bpy.context):
        if it[0] == self.face:
            return it[4]
    return 0


def _pic_face_set(self, v):
    for it in pic_face_items(self, bpy.context):
        if it[4] == v and it[0] != "NONE":
            self.face = it[0]
            break
    live.schedule(bpy.context.scene)


class PopupMech(bpy.types.PropertyGroup):
    uid: IntProperty()
    kind: EnumProperty(items=KINDS, update=_changed)
    label: StringProperty(name="Name", default="Mechanism")
    y: FloatProperty(name="Position", description="Where it sits along the fold it stands "
                     "on (mm): up the spine from the card's bottom edge; up a V-fold's crease "
                     "from its point; out along a glue line from the V point; along a box "
                     "fold, strap, cube or tube wall from its end", default=70.0, min=0.0, soft_max=300.0,
                     update=_changed)
    visibility: EnumProperty(name="Visibility", default="NORMAL", update=_visibility,
                             items=[("NORMAL", "Normal", "Shown as usual", "HIDE_OFF", 0),
                                    ("WIRE", "Wire", "Outline only, in the viewport: see "
                                     "past it, and Draw Anywhere paints through it onto the "
                                     "paper behind", "SHADING_WIRE", 1),
                                    ("HIDDEN", "Hidden", "Not shown in the viewport: see past "
                                     "it, and Draw Anywhere paints through it onto the paper "
                                     "behind", "HIDE_ON", 2)],
                             description="How it shows in the viewport (renders, prints and "
                             "exports always show it)")
    selected: BoolProperty(name="Select", default=False, update=_redraw,
                           description="Pick it to line up with the active mechanism "
                           "(Align); the active one is always included")
    host_uid: IntProperty(default=0)
    host: EnumProperty(name="Host", description="Fold this mechanism sits on",
                       items=host_items, get=_host_get, set=_host_set)
    fold: EnumProperty(name="Fold", items=FOLDS, update=_fold_changed,
                       description="Which fold of the host box")
    # V-fold
    bite: BoolProperty(name="Bite", description="A wedge cut out of the "
                       "far end of the centre crease, its edges stuck together by a tab, "
                       "sculpts the V-fold's end into a beak. Each side's end is a facet "
                       "creased off its half, from the bite's point to the half's far "
                       "corner", default=False, update=_changed)
    bite_len: FloatProperty(name="Bite Length", description="How far down the centre "
                            "crease from its far end the bite's point is, in mm",
                            default=20.0, min=3.0, soft_max=150.0, update=_changed)
    bite_angle: FloatProperty(name="Bite Angle", description="The angle cut out each side "
                              "of the centre crease. Wider bends the end further, and stops "
                              "the halves opening so far", default=15.0, min=1.0, max=40.0,
                              update=_changed)
    pivot_style: EnumProperty(name="Hub", default="HUB", update=_changed, items=[
        ("HUB", "Hub with Cap", "A small disc glued on the face, two arms cut in it folded "
         "up through the hole and flat again on top, a cap disc glued over them"),
        ("FASTENER", "Paper Fastener", "Four pac-men: two interlocked under the disc, glued "
         "on the face, their tabs up through the hole; two interlocked on top, the tabs "
         "folded down and glued on them. Stronger")])
    pivot_turn: FloatProperty(name="Turn", description="How far the disc turns at the end "
                              "of its slider (degrees; negative: the other way)",
                              default=90.0, min=-360.0, max=360.0, update=_changed)
    pivot_handle: FloatProperty(name="Handle", description="A tab sticking out of the disc's "
                                "edge to turn it by (mm; 0: none). It points the disc's Turn "
                                "angle round from up", default=0.0, min=0.0, soft_max=60.0,
                                update=_changed)
    pivot_window: BoolProperty(name="Window", description="A window cut part way out, up the "
                               "disc: what's on the face under it shows through, changing "
                               "as it turns", default=False, update=_changed)
    pivot_behind: BoolProperty(name="Behind the Page", default=False, update=_changed,
                               description="The disc turns under the page, seen through a "
                               "window cut in the page (a disc on a card page only)")
    pivot_windows: IntProperty(name="Windows", default=1, min=1, max=5, update=_changed,
                               description="How many windows are cut in the page, evenly "
                               "round the axle")
    pivot_win_shape: EnumProperty(name="Window Shape", default="RECT", update=_changed, items=[
        ("RECT", "Rectangle", "Straight sides"),
        ("ARC", "Arched Rectangle", "Top and bottom curved about the axle, ends pointing "
         "to it"),
        ("CIRCLE", "Circle", "Round")])
    pivot_win_w: FloatProperty(name="Window Width", default=12.0, min=2.0, soft_max=80.0,
                               update=_changed, description="Across (an arched one half way "
                               "out; a circle's diameter), in mm")
    pivot_win_h: FloatProperty(name="Window Height", default=10.0, min=2.0, soft_max=60.0,
                               update=_changed, description="Out from the axle (mm)")
    pivot_win_r: FloatProperty(name="Out From Axle", default=0.0, min=0.0, soft_max=100.0,
                               update=_changed, description="From the axle to each window's "
                               "middle (mm); 0: a bit over half way to the disc's edge")
    pivot_win_place: EnumProperty(name="Distances", default="EVEN", update=_changed, items=[
        ("EVEN", "All the Same", "Every window as far from the axle"),
        ("STEP", "Stepped Out", "Each window a step further out than the one before"),
        ("EACH", "Set Each", "Give each window its own distance")])
    pivot_win_step: FloatProperty(name="Step", default=3.0, soft_min=-20.0, soft_max=20.0,
                                  update=_changed, description="How much further from the "
                                  "axle each window is than the one before (mm; negative: "
                                  "nearer)")
    pivot_win_r1: FloatProperty(name="Window 1", min=0.0, soft_max=100.0, update=_changed,
                                description="From the axle to its middle (mm); 0: Out From Axle")
    pivot_win_r2: FloatProperty(name="Window 2", min=0.0, soft_max=100.0, update=_changed,
                                description="From the axle to its middle (mm); 0: Out From Axle")
    pivot_win_r3: FloatProperty(name="Window 3", min=0.0, soft_max=100.0, update=_changed,
                                description="From the axle to its middle (mm); 0: Out From Axle")
    pivot_win_r4: FloatProperty(name="Window 4", min=0.0, soft_max=100.0, update=_changed,
                                description="From the axle to its middle (mm); 0: Out From Axle")
    pivot_win_r5: FloatProperty(name="Window 5", min=0.0, soft_max=100.0, update=_changed,
                                description="From the axle to its middle (mm); 0: Out From Axle")
    pivot_notch: BoolProperty(name="Thumb Notch", default=False, update=_changed,
                              description="A half-round bite out of the page's nearest edge, "
                              "to turn the disc behind it with a thumb")
    pivot_notch_size: FloatProperty(name="Notch Width", default=24.0, min=8.0, soft_max=50.0,
                                    update=_changed, description="Across the bite, on the "
                                    "page's edge (mm)")
    pivot_notch_depth: FloatProperty(name="Notch Depth", default=0.0, min=0.0, soft_max=30.0,
                                     update=_changed, description="How far the bite goes "
                                     "into the page (0: half its width)")
    pivot_win_at: FloatProperty(name="Rotate Around Axle", default=0.0, min=-180.0, max=180.0,
                                update=_changed, description="Turns the windows together round "
                                "the axle: degrees from up, anticlockwise")
    pivot_wavy: BoolProperty(name="Wavy Edge", default=False, update=_changed,
                             description="A scalloped edge on the disc, easier to turn by hand")
    pivot_hub: FloatProperty(name="Hub Size", description="The hub's radius (mm): its hole in "
                             "the disc is a little over half that", default=9.0, min=4.0,
                             soft_max=20.0, update=_changed)
    box_roll: BoolProperty(name="Rolled (glued in whole)", description="A box fold "
                           "made as one loop: its strip runs on past its glue lines along "
                           "the page under it and back up the other, closing on a tab under "
                           "its top. Made up first, then glued in place whole, like a "
                           "stand-up's rolled tail", default=False, update=_changed)
    vpleats: IntProperty(name="45° Pleats", default=0, min=0, max=8, update=_changed,
                         description="Jack in the box style 45° pleats up the V-fold's "
                         "crease: each a pair of chevron creases across both halves, the band "
                         "between them turned inside out, the V above stepped back into the V "
                         "(or out towards you). Other mechanisms can stand on any part's crease")
    vpleat_from: FloatProperty(name="First Pleat", default=20.0, min=1.0, soft_max=200.0,
                               update=_changed, description="How far up the crease from the "
                               "V point the first pleat's point is (mm)")
    vpleat_gap: FloatProperty(name="Pleat Spacing", default=15.0, min=2.0, soft_max=100.0,
                              update=_changed, description="Distance up the crease from one "
                              "pleat's point to the next (mm)")
    vpleat_depth: FloatProperty(name="Pleat Depth", default=6.0, min=1.0, soft_max=40.0,
                                update=_changed, description="Up the crease between each "
                                "pleat's two chevron creases (mm): the band between them turns "
                                "inside out, like the jack in the box's chest")
    vpleat_angle: FloatProperty(name="Pleat Angle", default=45.0, min=20.0, max=70.0,
                                update=_changed, description="Each pleat's crease's angle to "
                                "the centre crease, in degrees (45: the jack in the box's)")
    vpleat_fwd: BoolVectorProperty(name="Forward", size=8, default=(False,) * 8,
                                   update=_changed, description="This pleat's chevrons point up "
                                   "(Λ) and step the part above out, towards you; off, they "
                                   "point down (V) and step it back into the V")
    ff_width: FloatProperty(name="Tube Width", default=30.0, min=8.0, soft_max=100.0,
                            update=_changed, description="Each tube's width across its flat "
                            "sides, at its wide end (mm)")
    ff_length: FloatProperty(name="Tube Length", default=15.0, min=3.0, soft_max=80.0,
                             update=_changed, description="Each tube's length, along its "
                             "corners (mm)")
    ff_taper: FloatProperty(name="Dome Curve", default=0.15, min=0.03, max=0.3,
                            update=_changed, description="How much narrower each tube is at "
                            "the card end than at its open end, as a share: more makes a "
                            "rounder dome")
    ff_spread: FloatProperty(name="Spread", default=1.0, min=0.7, max=1.15, update=_changed,
                             description="How far apart the two page tabs are glued: 1 opens "
                             "the tubes to regular hexagons when the card is flat, less "
                             "leaves them squeezed, more stretches them")
    ff_tab_side: EnumProperty(name="Page Tabs", default="OUT", update=_changed, items=[
        ("OUT", "Out", "Folded out, away from the tubes"),
        ("IN", "In", "Folded in, under the tubes")],
        description="Which way the tabs gluing the end tubes to the pages fold")
    ff_rings: IntProperty(name="Rings", default=1, min=1, max=3, update=_changed,
                          description="How many rings of tubes round the centre one: 1 makes "
                          "7 tubes, 2 makes 19, 3 makes 37")
    ff_tab: FloatProperty(name="Tab Size", default=6.0, min=2.0, soft_max=20.0,
                          update=_changed, description="The page tabs' depth (mm)")
    lily_size: FloatProperty(name="Flower Size", default=40.0, min=10.0, soft_max=120.0,
                             update=_changed, description="Each flower's radius, from its "
                             "centre to a petal's tip, laid flat (mm)")
    lily_split: FloatProperty(name="Petal Split", default=0.35, min=0.15, max=0.7,
                              update=_changed, description="How far out from the centre the "
                              "petals split from the cone, as a share of the flower's size")
    lily_width: FloatProperty(name="Petal Width", default=0.42, min=0.1, max=0.7,
                              update=_changed, description="How wide the petals are at their "
                              "widest, as a share of their length (each stays inside its "
                              "eighth of the flower)")
    lily_spine: FloatProperty(name="Spine Petals", default=0.75, min=0.55, max=1.0,
                              update=_changed, description="Length of the four petals that "
                              "lie along the fold, two at each end, as a share of the others. "
                              "At full length their tips catch in the card's crease as it opens")
    lily_glue: FloatProperty(name="Glued Tips", default=0.4, min=0.3, max=0.5,
                             update=_changed, description="How much of each glued petal's "
                             "end is glued (to the page, or back to back to its neighbour), "
                             "as a share of the petal's length: bigger takes the strain better")
    lily_spread: FloatProperty(name="Spread", default=1.618, min=1.45, max=1.75,
                               update=_changed, description="How far from the fold the two "
                               "outer petal tips are glued, one on each page, as a share of "
                               "the flower size: further pulls the bouquet open wider (and "
                               "strains the joins more)")
    xpairs: EnumProperty(name="Triangles", default="BOTH", update=_changed, items=[
        ("BOTH", "Top and Bottom", "Two V-folds facing each other"),
        ("TOP", "Top", "Only the top triangle stands up"),
        ("BOTTOM", "Bottom", "Only the bottom triangle stands up")],
        description="Which of the square's triangles stand up")
    xslit: BoolProperty(name="Slit the Right Triangle", default=True, update=_changed,
                        description="Cut the glued right triangle across from the centre, as "
                        "the book does, so the square folds flat with the card")
    vplat_down: BoolProperty(name="Points Down the Fold", description="A V-fold "
                             "platform's V-folds point down the fold instead of up it. "
                             "Stacked, each platform pointing the other way to the one under "
                             "it, the stack springs back and forth if opened too far",
                             default=False, update=_changed)
    jack_tabs: BoolProperty(name="Glued by Tabs", description="A jack in the box with no "
                            "V-fold under it: its chest's 45° folds glued straight on to the "
                            "pages by tabs, instead of a body lying flat across the fold",
                            default=False, update=_changed)
    bite_at: EnumProperty(name="Bite In", items=[
        ("CENTRE", "Centre Crease", "One bite, at the top of the centre crease"),
        ("PAIR", "Creases Either Side", "Two bites, mirrored: at the top of the creases "
         "either side of the centre crease (two faces or more each side)")],
        default="CENTRE", update=_changed)
    # (0.86.0's even steps: Bite Length shared out; files are moved on to
    # bite_more by sync_folds)
    bite_steps: IntProperty(name="Bite Steps", default=1, min=1, max=6, update=_changed)
    bite_step_angle: FloatProperty(name="Each Step Turns", default=10.0, min=0.0, max=40.0,
                                   update=_changed)
    bite_more: CollectionProperty(type=PopupBiteStep, name="Bite Steps",
                                  description="The bite's further steps, each creased on "
                                  "from the one before and turning further")
    shape: EnumProperty(name="Shape", items=[
        ("QUAD", "Panels", "Each half is a four-sided panel"),
        ("TRI", "Beak", "Each half is a triangle meeting at a point: beaks and mouths"),
        ("BEAK_L", "Beak Left, Panel Right", "The left half a triangle to the crease's "
         "end, the right half a four-sided panel"),
        ("BEAK_R", "Panel Left, Beak Right", "The left half a four-sided panel, the right "
         "half a triangle to the crease's end"),
        ("FAN", "Fan", "A pleated fan glued along its two end edges: more paper than the "
         "gap it spans (Spread), folding flat pleat on pleat as the card shuts"),
        ("ZIGZAG", "Zig-zag", "Square creases instead of a V. The glue "
         "lines' walls stand up off the page and faces zig-zag in to a centre crease: one "
         "face each side juts like a V, more make a concertina"),
        ("PYRAMID", "Pyramid", "A four-sided pyramid glued by two neighbouring sides: "
         "Glue Length is the base's side, Fold Length its edges"),
        ("M", "M-fold", "The V-fold's halves go on past a crease into "
         "an outer panel each side. Only the outer panels are glued down; the halves "
         "between them ride up on their creases. The centre crease takes other "
         "mechanisms like any V-fold's")],
        update=lambda self, ctx: _shape_changed(self, ctx))
    m_d: FloatProperty(name="Angle D", default=115.0, min=20.0, max=175.0, update=_changed,
                       description="M-fold, on the piece: at the bend in a half's bottom edge, "
                       "between the edge (back towards the centre) and the crease rising off "
                       "it. With Free Angles off, angle C on the page matches it")
    m_e: FloatProperty(name="Angle E", default=45.0, min=5.0, max=150.0, update=_changed,
                       description="M-fold, on the piece: the little panel between that crease "
                       "and crease H. With Free Angles off, the outer panel's angle F "
                       "matches it")
    m_c: FloatProperty(name="Angle C", default=115.0, min=20.0, max=175.0, update=_changed,
                       description="M-fold, on the page: where the glue line bends, between "
                       "its part towards the spine and its outer part")
    m_f: FloatProperty(name="Angle F", default=45.0, min=5.0, max=150.0, update=_changed,
                       description="M-fold, on the piece: the outer panel's corner between "
                       "crease H and its glued edge")
    m_free: BoolProperty(name="Free Angles", default=False, update=_changed,
                         description="M-fold: set C and F yourself. The book's rules (C = D, "
                         "E = F) fold flat; to change them, change both together (if D = C + "
                         "x then E = F + x, with H a mountain fold)")
    m_inner: FloatProperty(name="Inner Length", default=30.0, min=3.0, soft_max=200.0,
                           update=_changed, description="M-fold: along each half's bottom "
                           "edge, from the centre crease to where crease H starts (mm)")
    m_hinge: FloatProperty(name="Crease H Angle", default=50.0, min=5.0, max=175.0,
                           update=_changed, description="M-fold: how far crease H turns up "
                           "from the line of the half's bottom edge, carried on past it "
                           "(degrees, on the piece)")
    m_outer: FloatProperty(name="Outer Angle", default=60.0, min=5.0, max=175.0,
                           update=_changed, description="M-fold: the outer panel's corner "
                           "between crease H and its glued bottom edge (degrees). The "
                           "glue line on the page is worked out to suit")
    m_outer_len: FloatProperty(name="Outer Glue Length", default=30.0, min=3.0,
                               soft_max=200.0, update=_changed,
                               description="M-fold: the outer panel's glued edge (mm)")
    m_outer_h: FloatProperty(name="Crease H Length", default=40.0, min=3.0, soft_max=200.0,
                             update=_changed, description="M-fold: how far crease H runs "
                             "up between the half and the outer panel (mm)")
    m_lean: EnumProperty(name="Outer Panels", items=[
        ("OUT", "Lean Out", "The outer panels fold down outwards as the card closes"),
        ("IN", "Lean In", "The outer panels fold over inwards as the card closes")],
        default="OUT", update=_changed,
        description="M-fold: which way the outer panels go down as the card closes")
    fan_pleats: IntProperty(name="Pleats", default=5, min=1, max=24, update=_changed,
                            description="How many pleats (ridges) the fan has")
    fan_stand: FloatProperty(name="Stand", default=60.0, min=0.0, max=90.0, update=_changed,
                             description="How far the middle of the fan stands up out of "
                             "the plane of its two glued edges when the card is open "
                             "(degrees): 0 lies along it, 90 stands straight up. Shut, it "
                             "lies flat whatever this is")
    fan_spread: FloatProperty(name="Spread", default=180.0, min=20.0, max=340.0,
                              update=_changed,
                              description="How far round the fan's paper reaches, laid flat "
                              "(degrees; 180 is a semicircle). More than the gap between its "
                              "glued edges, so the pleats are what make it fit")
    # cube
    size: FloatProperty(name="Size", description="Width of each wall (mm)", default=40.0,
                        min=5.0, soft_max=150.0, update=_changed)
    wall: EnumProperty(name="Fold", update=lambda self, ctx: _fold_changed(self, ctx), items=[
        ("NONE", "Roof Crease", "On a tube: across its dipped flat roof's centre crease; "
         "on a cube: along its dipped lid's crease, from the front corner"),
        ("L", "Left Wall", "Where the host's left (front-left) wall meets the page, "
         "outside it: the wall as the background"),
        ("R", "Right Wall", "Where the host's right (front-right) wall meets the page, "
         "outside it"),
        ("KFL", "Inside Corner, Front Left", "On a tube: up its inside corner where the "
         "left side meets the front, a tower (box folds only)"),
        ("KFR", "Inside Corner, Front Right", "On a tube: up its inside corner where the "
         "front meets the right side, a tower (box folds only)"),
        ("KBR", "Inside Corner, Back Right", "On a tube: up its inside corner where the "
         "right side meets the back, a tower (box folds only)"),
        ("KBL", "Inside Corner, Back Left", "On a tube: up its inside corner where the "
         "back meets the left side, a tower (box folds only)"),
        ("KF", "Inside Front Crease", "On a tube whose front points out: up the inside of "
         "its front crease, a tower (box folds only)"),
        ("KB", "Inside Back Crease", "On a tube whose back points out: up the inside of "
         "its back crease, a tower (box folds only)")],
        description="On a cube or tube: which wall's foot it stands at")
    depth_r: FloatProperty(name="Out Right", default=0.0, min=0.0, soft_max=150.0,
                           update=_changed,
                           description="Platform: how far out the right leg stands from the "
                           "fold (mm); 0 = the same as the left. Unequal, the platform stands "
                           "off the centre (its valley stays above the fold)")
    brace: EnumProperty(name="45° Folds", update=_changed, default="FRONT", items=[
        ("FRONT", "One per Leg", "A 45° fold in each leg's outer corner, at the front end"),
        ("BOTH", "Both Ends", "45° folds at both ends of each leg"),
        ("NONE", "None", "No props: the legs flop (add your own)")],
        description="The 45° folds that prop the legs square when the card is flat")
    muzzle: BoolProperty(name="Animal Face", description="Loop or tube: the top edge "
                         "carries on up past the front crease as a muzzle, folded back "
                         "over the loop by a dart", default=False,
                         update=_changed)
    face_ear: FloatProperty(name="Ear Size", description="Animal face: its base tabs are "
                            "ears, glued to the pages out from the loop; how far they "
                            "reach from the wall's foot", default=22.0, min=4.0,
                            soft_max=80.0, update=_changed)
    head_base: EnumProperty(name="Pattern", update=_head_base, items=[
        ("KOALA", "Koala", "A hand-made koala's pattern: a long nose, a muzzle, a smiling mouth"),
        ("GOBLIN", "Goblin", "A hand-made goblin's pattern: a frowning mouth turned down past "
         "the nose's tip, a pointed ear")],
        description="Animal face: the hand-made pattern it's built on (choosing one sets "
        "its landmarks as it was made; the mouth's corner and angles then take either to "
        "the other's mouths)")
    head_brow: FloatProperty(name="Forehead", default=48.0, min=5.0, soft_max=120.0,
                             update=_changed, description="Animal face: the forehead's seam "
                             "down the middle, from between the eyes up over the top of the "
                             "head")
    head_nose: FloatProperty(name="Nose", default=38.0, min=5.0, soft_max=120.0,
                             update=_changed, description="Animal face: the nose crease down "
                             "the middle, from between the eyes to the nose's tip")
    head_muzzle: FloatProperty(name="Muzzle", default=26.0, min=0.0, soft_max=80.0,
                               update=_changed, description="Animal face: the muzzle's seam, "
                               "from the nose's tip down to the mouth (0: none, the lip straight off "
                               "the tip)")
    head_chin: FloatProperty(name="Chin", default=16.0, min=2.0, soft_max=80.0,
                             update=_changed, description="Animal face: the chin's seam, from "
                             "the lower lip back under the chin")
    mouth_w: FloatProperty(name="Mouth Width", default=11.0, min=2.0, soft_max=40.0,
                           update=_changed, description="Animal face: how wide the mouth's "
                           "slot is at its corner, inside the cheek")
    mouth_d: FloatProperty(name="Lower Lip", default=25.0, min=3.0, soft_max=60.0,
                           update=_changed, description="Animal face: the lower lip, from "
                           "the mouth's corner out to the chin: how deep the mouth is")
    mouth_out: FloatProperty(name="Mouth Out", default=0.0, min=0.0, soft_max=80.0,
                             update=_changed, description="Animal face: how far out from the "
                             "nose crease the mouth's corner sits (0: where its pattern has it)")
    mouth_down: FloatProperty(name="Mouth Down", default=0.0, soft_min=-40.0, soft_max=40.0,
                              update=_changed, description="Animal face: how far below the "
                              "nose's tip the mouth's corner sits (minus: above it, beside the "
                              "nose; with Mouth Out 0, where its pattern has it)")
    mouth_a: FloatProperty(name="Mouth Angle", default=0.0, min=-45.0, max=45.0,
                           update=_changed, description="Animal face: the lower lip, chin and "
                           "jaw turned about the mouth's corner: a smile one way, a frown "
                           "the other")
    head_jaw: FloatProperty(name="Jaw", default=22.0, min=3.0, soft_max=60.0,
                            update=_changed, description="Animal face: the jaw's length, from "
                            "the mouth's corner back towards the ear")
    ear_clock: FloatProperty(name="Ears At", default=10.0, min=7.0, max=11.5, step=50,
                             update=_changed, description="(no longer used)")
    ear_base: FloatProperty(name="Cheek", default=59.0, min=15.0, soft_max=120.0,
                            update=_changed, description="Animal face: how far out from the "
                            "nose crease the ears' hinges are, round the cheek")
    ear_size: FloatProperty(name="Ear Size", default=39.0, min=0.0, soft_max=100.0,
                            update=_changed, description="Animal face: how far each ear "
                            "reaches out across its page (cut its shape as you like; 0: none)")
    pair: BoolProperty(name="Back-to-Back Pair", default=False, update=_changed,
                       description="Two pieces of card glued back to back, each glued down "
                       "by a tab on a strip and bending up into the joined top")
    pair_bend: FloatProperty(name="Leg Length", default=30.0, min=2.0, soft_max=150.0,
                             update=_changed, description="Back-to-back pair: how long each "
                             "piece's leg is from its tab up to where the pieces are glued "
                             "together; it bends round to reach the strip (at least 1.4 times "
                             "the strip distance)")
    face_brow: FloatProperty(name="Forehead Join", description="Animal face: how far up "
                             "the centre crease from the forehead's edge its two sides are "
                             "joined, a bite stuck closed by a tab; "
                             "0 leaves it an open arch", min=0.0, soft_max=40.0, default=8.0,
                             get=_face_brow_get, set=_face_brow_set, update=_changed)
    face_nose: FloatProperty(name="Nose Crease", description="Animal face: the centre "
                             "crease between the eyes, from the forehead join to the muzzle",
                             min=1.0, soft_max=100.0, get=_face_nose_get, set=_face_nose_set,
                             update=_changed)
    face_dia: FloatProperty(name="Loop Diameter", description="Animal face: how far across "
                            "the loop is at the page (twice the strip distance)", min=4.0,
                            soft_max=200.0, get=_face_dia_get, set=_face_dia_set,
                            update=_changed)
    face_clock: EnumProperty(name="Ears At", update=_changed, default="9", items=[
        ("10", "10 and 2 o'clock", "Ears leaning back, above the face's middle"),
        ("9", "9 and 3 o'clock", "Ears straight out to the sides"),
        ("8", "8 and 4 o'clock", "Ears leaning forward, below the face's middle")],
        description="Where round the face the ears glue down on the pages")
    face_width: FloatProperty(name="Muzzle Width", description="How far the muzzle runs "
                              "along the wall each side of the front crease", default=18.0,
                              min=3.0, soft_max=80.0, update=_changed)
    face_len: FloatProperty(name="Muzzle Length", description="How far the muzzle rises "
                            "past the wall's top, up the front crease's line",
                            default=22.0, min=3.0, soft_max=80.0,
                            update=_changed)
    face_dart: FloatProperty(name="Nose Dart", description="Animal face: the angle cut out "
                             "each side of the front crease's line above the wall; its "
                             "edges stuck together fold the muzzle back over the loop. "
                             "Wider folds it further, and stops the front opening so far",
                             default=15.0, min=0.0, max=60.0, update=_changed)
    box_side: EnumProperty(name="Page", items=[
        ("L", "Left", "The box sits on the left page; the 45° fold pulls from the right"),
        ("R", "Right", "The box sits on the right page; the 45° fold pulls from the left")],
        default="R", description="Which page a box with ends is glued to", update=_changed)
    box_ends: EnumProperty(name="Closed Ends", items=[
        ("BOTH", "Both", "Both ends filled in"),
        ("FRONT", "Front", "Only the end nearest the bottom of the card"),
        ("BACK", "Back", "Only the end nearest the top of the card"),
        ("NONE", "Open", "An open box, pulled up by its 45° fold")],
        default="BOTH", description="Which ends of the box are filled in by pairs of 45° "
        "folds, cut along the end's diagonal", update=_changed)
    far_tab: EnumProperty(name="Far Tab", items=[
        ("OUT", "Outside", "The far wall's foot tab reaches out from the box along the page"),
        ("IN", "Inside", "The far wall's foot tab folds back under the box, out of sight")],
        default="OUT", description="Box with ends: which way the long tab at the far "
        "wall's foot is glued down", update=_changed)
    tucks: BoolProperty(name="Tuck Flaps", description="Box with ends: small flaps on "
                        "the ends' diagonals that tuck behind the opposite triangles "
                        "(the book's C and D), so no gap shows in the ends when it's "
                        "open; bent a little inward so they stay behind as it moves",
                        default=True, update=_changed)
    slotted: BoolProperty(name="Slotted Cross Piece", description="Rising sheet: the two "
                          "45° folds are one piece standing square across the sheet, "
                          "slotted into it (2 mm slots) and free to rise above the "
                          "folds: flowers on stems", default=False, update=_changed)
    cross_height: FloatProperty(name="Cross Piece Height", description="How far the slotted "
                                "cross piece rises from the fold, in mm (0: one and a half "
                                "times the sheet)", default=0.0, min=0.0, soft_max=200.0,
                                update=_changed)
    cross_width: FloatProperty(name="Cross Piece Width", description="Width of the slotted "
                               "cross piece above its 45° folds, in mm (never narrower "
                               "than the two folds)", default=0.0, min=0.0, soft_max=200.0,
                               update=_changed)
    slot_height: FloatProperty(name="Slots Meet At", description="Slotted cross piece: how "
                               "far up from the fold the two slots meet, in mm. The taller "
                               "piece is slotted from its foot up to here, the shorter from "
                               "its top down (0: as far up as the 45° folds)", default=0.0,
                               min=0.0, soft_max=200.0, update=_changed)
    cross_pos: FloatProperty(name="Cross Piece Position", description="Slotted cross pieces: "
                             "where they stand along the sheet, in mm from its middle "
                             "(+ towards the top of the card)", default=0.0,
                             soft_min=-100.0, soft_max=100.0, update=_changed)
    arm_slot: FloatProperty(name="Slots From Crease (E)", description="Flapping arms: how "
                            "far each slot is from the crease, in mm (the same both sides)",
                            default=12.0, min=2.0, soft_max=100.0, update=_changed)
    arm_back: FloatProperty(name="Back Piece Half (G)", description="Flapping arms: each "
                            "half of the back piece, from its crease to a slot, in mm. Longer "
                            "points the arms further forward; it must reach across between "
                            "the slots however far the card opens", default=18.0, min=2.0,
                            soft_max=150.0, update=_changed)
    arm_width: FloatProperty(name="Slot Length (A)", description="Flapping arms: each slot's "
                             "length along the crease, in mm; the arm's neck passes through "
                             "it, its glue end and the back piece's ends are wider",
                             default=12.0, min=3.0, soft_max=100.0, update=_changed)
    arm_len: FloatProperty(name="Arm Length", description="Flapping arms: how far each arm "
                           "juts out from its slot, in mm", default=30.0, min=4.0,
                           soft_max=200.0, update=_changed)
    arm_hand: FloatProperty(name="Arm Width", description="Flapping arms: each arm's width "
                            "past its neck, in mm (0: a little wider than the slot). Shape "
                            "it by erasing its art", default=0.0, min=0.0, soft_max=150.0,
                            update=_changed)
    arm_y: FloatProperty(name="Slots Up the Crease", description="Flapping arms: how far up "
                         "the crease the slots start, in mm", default=20.0, min=0.0,
                         soft_max=300.0, update=_changed)
    foot_size: FloatProperty(name="Foot Size", description="Slotted cross piece: how far "
                             "its 45° feet reach along the fold, in mm (0: half its width, "
                             "so the foot grows with the piece)", default=0.0, min=0.0,
                             soft_max=100.0, update=_changed)
    feet: EnumProperty(name="Feet", items=[
        ("BOTH", "Both", "A 45° fold onto each page"),
        ("LEFT", "Left", "Only onto the left page: the slot holds the rest"),
        ("RIGHT", "Right", "Only onto the right page: the slot holds the rest")],
        default="BOTH", description="Slotted cross piece: which pages its 45° feet "
        "are glued to", update=_changed)
    cross_count: IntProperty(name="Cross Pieces", description="How many slotted cross pieces "
                             "stand across the sheet, each with its own 45° folds",
                             default=1, min=1, max=4, update=_changed)
    cross_gap: FloatProperty(name="Spacing", description="Slotted cross pieces: how far apart "
                             "they stand, in mm (0: spread evenly along the sheet). At least "
                             "the 45° fold size, or their folds overlap",
                             default=0.0, min=0.0, soft_max=200.0, update=_changed)
    brace_size: FloatProperty(name="45° Fold Size", default=15.0, min=2.0, soft_max=60.0,
                              update=_changed,
                              description="Length of each 45° fold's glue edges (mm)")
    size_r: FloatProperty(name="Width Right", default=0.0, min=0.0, soft_max=150.0,
                          update=_changed,
                          description="Cube: width of the front-right (and back-left) walls "
                          "for a rectangular base, mm (0 = square). A rectangle's lid is "
                          "creased at 45 degrees: a triangle on the shorter wall, a "
                          "trapezoid on the longer")
    lid: EnumProperty(name="Lid", items=[
        ("PEAK", "Peaked", "Two-triangle lid that rises to a ridge as the card closes"),
        ("DIP", "Dipped", "Two-triangle lid that sinks into the box as the card closes"),
        ("STRUT", "Dipped, on a Strut", "Dipped, with a strut inside the box (a small V-fold, "
         "as tall as the walls) glued to the page and under the lid's larger part: it pulls "
         "the lid in as the card closes, and holds a long box's lid up"),
        ("NONE", "None", "Open top")], update=_changed)
    strut_side: EnumProperty(name="Lid Hinged On", description="On a strut: the front "
                             "wall the lid is hinged on (its strut stands on the same page)",
                             items=[("L", "Left Wall", ""), ("R", "Right Wall", "")],
                             update=_changed)
    strut_at: FloatProperty(name="Strut In (F)", description="On a strut: how far in "
                            "from the shorter wall's foot the strut's tab C is glued, and as "
                            "far under the lid from its hinge its tab E, in mm (0: about a "
                            "third of the shorter wall)", default=0.0, min=0.0,
                            soft_max=200.0, update=_changed)
    # flap
    side: EnumProperty(name="Page", items=[("R", "Right", ""), ("L", "Left", "")],
                       update=_changed)
    swing_gap: FloatProperty(name="Hinge Size (A)", description="Arm behind a mask: the "
                             "hinge's two squares' size, and how far tab B is glued from the "
                             "fold (the mask's height off the page when it stands), in mm",
                             default=20.0, min=4.0, soft_max=80.0, update=_changed)
    swing_at: FloatProperty(name="Pivot From Fold (F)", description="Arm behind a mask: how "
                            "far from the fold the hinge's tab D is glued, at its fold: the "
                            "arm's pivot (0: just clear of the fold)", default=0.0, min=0.0,
                            soft_max=250.0, update=_changed)
    swing_side: EnumProperty(name="Hinge On", description="Arm behind a mask: the page the "
                             "hinge and mask lie on (tab B goes on the other)",
                             items=[("R", "Right", ""), ("L", "Left", "")], update=_changed)
    swing_dir: EnumProperty(name="Swings", description="Arm behind a mask: which way the arm "
                            "turns as the card opens, seen from the front (a right angle, "
                            "closed to open flat)",
                            items=[("CW", "Clockwise", "", "LOOP_FORWARDS", 0),
                                   ("CCW", "Anticlockwise", "", "LOOP_BACK", 1)],
                            update=_changed)
    swing_hinge: EnumProperty(name="Hinge Lies Flat", description="Arm behind a mask: "
                              "the book's two hinges. Open: flat with the card open flat, "
                              "folded shut. Shut: drawn back to front, tab D nearer the "
                              "fold; flat with the card shut, folded up open flat",
                              items=[("OPEN", "Open", "Flat with the card open flat"),
                                     ("SHUT", "Shut", "Flat with the card shut")],
                              update=_changed)
    swing_angle: FloatProperty(name="Arm Points", description="Arm behind a mask: the arm's "
                               "direction open flat, in degrees: 0 points straight out of the "
                               "hinge's edge beside its pivot (up the page if it swings "
                               "clockwise on the right); + turns it anticlockwise", default=0.0, min=-180.0, max=180.0,
                               update=_changed)
    x: FloatProperty(name="From Spine", description="Distance from the spine (mm): to "
                     "where a flap's hinge starts (its width runs on from there, away from "
                     "the spine or up the card), to a tube's strips, to a frame's glue "
                     "lines", default=70.0, min=0.0, soft_max=300.0,
                     update=_changed)
    hinge: EnumProperty(name="Hinge", description="Which edge of the flap is hinged",
                        items=[("TOP", "Top", ""), ("BOTTOM", "Bottom", ""),
                               ("LEFT", "Left", ""), ("RIGHT", "Right", "")], update=_changed)
    length: FloatProperty(name="Length", description="Hinge to the free edge (mm)",
                          default=35.0, min=5.0, soft_max=200.0, update=_changed)
    angle: FloatProperty(name="Lift", description="How far the flap lifts at full pull "
                         "(degrees)", default=150.0, min=10.0, max=175.0, update=_changed)
    strip: FloatProperty(name="Strip Width", default=10.0, min=3.0, soft_max=40.0,
                         update=_changed)
    glue_at: FloatProperty(name="Glue Point", description="Where the strip is glued under "
                           "the flap, measured from the hinge (mm). Closer lifts further "
                           "for less pull", default=5.0, min=3.0, soft_max=150.0,
                           update=_changed)
    gap: FloatProperty(name="Slit Gap", description="Gap between the hinge tab and the slit "
                       "the strip comes up through (mm)", default=4.0, min=1.0, soft_max=30.0,
                       update=_changed)
    pull_out: FloatProperty(name="Pull Tab", description="How far the strip sticks out "
                            "past the card edge (mm)", default=30.0, min=5.0, soft_max=100.0,
                            update=_changed)
    flaps: IntProperty(name="Flaps", description="Flaps in a row on the one pull strip, "
                       "each further along it towards the pull, all lifting together (each "
                       "with its own slit, its own strip glued on to the pull strip under "
                       "the page)", default=1, min=1, max=4, update=_changed)
    flap_delay: FloatProperty(name="Delay", default=0.0, min=0.0, soft_max=30.0,
                              update=_changed,
                              description="Each further flap starts this much later in "
                              "the pull (0: all lift together)")
    flap_step: FloatProperty(name="Step", description="From one flap's hinge to the next "
                             "one's, along the pull strip (mm; 0: just clear of each other)",
                             default=0.0, min=0.0, soft_max=200.0, update=_changed)
    pull_stops: BoolProperty(name="Guide Strap and Stops", default=False, update=_changed,
                             description="A strap glued under the page over the pull strip, "
                             "and ears on the strip that stop it at full pull and at rest, "
                             "so it can't be over-drawn")
    # tube
    front: FloatProperty(name="Front Width", description="Width of each of the two front "
                         "walls (mm). Equal to the strip distance makes a flat front (box)",
                         default=30.0, min=2.0, soft_max=150.0, update=_changed)
    back: FloatProperty(name="Back Width", description="Width of each of the two back walls",
                        default=30.0, min=2.0, soft_max=150.0, update=_changed)
    front_style: EnumProperty(name="Front", items=[
        ("OUT", "Pointed Out", "The front crease points forward (hexagon)"),
        ("IN", "Pointed In", "The front crease points into the tube (recessed)"),
        ("ROUND", "Round", "The front curves round from the side walls (a "
         "cylinder); tubes only")],
        update=_round_changed)
    back_style: EnumProperty(name="Back", items=[
        ("OUT", "Pointed Out", "The back crease points backward (hexagon)"),
        ("IN", "Pointed In", "The back crease points into the tube"),
        ("ROUND", "Round", "The back curves round from the side walls; tubes only")],
        update=_round_changed)
    roof_slope: FloatProperty(name="Slope", description="Flat tower roof: how far its "
                              "middle stands above its edges (mm); a little, so it "
                              "folds the right way. Below 0: a dish", default=1.5, soft_min=-5.0,
                              soft_max=10.0, update=_changed)
    roof_below: FloatProperty(name="Below Top", description="Flat tower roof: set this "
                              "far down inside the tower, its walls standing round it "
                              "(mm)", default=0.0, min=0.0, soft_max=40.0, update=_changed)
    battlements: BoolProperty(name="Battlements", description="Flat tower roof set below "
                              "the top: notches cut along the walls above it",
                              default=True, update=_changed)
    collar: BoolProperty(name="Collar", description="Tower: a balcony floor round it "
                         "(sloping up and out, V-folds at two corners, slits at the "
                         "other two) that still folds flat", default=False,
                         update=_changed)
    collar_below: FloatProperty(name="Collar Below Top", description="How far down the "
                                "tower the collar's floor is hinged (mm); it must be "
                                "above the castle's walls", default=0.0, min=0.0,
                                soft_max=60.0, update=_changed)
    collar_width: FloatProperty(name="Collar Width", description="How far the collar's "
                                "floor reaches out from the walls, along its slope (mm)",
                                default=8.0, min=2.0, soft_max=40.0, update=_changed)
    collar_slope: FloatProperty(name="Collar Slope", description="The collar floor's "
                                "angle out from the wall (degrees): 0 up the wall, 90 "
                                "level (it can't be quite level and still fold)",
                                default=60.0, min=5.0, max=80.0, update=_changed)
    collar_corner: EnumProperty(name="Free Corners", items=[
        ("SLIDE", "Slide Inside", "At the two free corners the floors stop a mm or two "
         "apart; as it folds one slides inside the other, its end curling out of the way"),
        ("NOTCH", "Notch", "One floor at each free corner is cut back so they never "
         "touch: a wedge-shaped gap there when open")], update=_changed)
    collar_gap: FloatProperty(name="Corner Gap", description="Collar: how far apart the "
                              "floors stop at the free corners (mm)", default=0.75,
                              min=0.0, soft_max=4.0, update=_changed)
    collar_dir: EnumProperty(name="Collar", items=[
        ("OUT", "Balcony", "The floors slope up and out from the walls"),
        ("IN", "Tapered Top", "From the top of the walls the floors lean up and in: a "
         "tapered top (the balcony collar upside down)")], update=_changed)
    collar_rail: FloatProperty(name="Railing", description="Collar: a railing this tall "
                               "on each floor's outer edge (mm), upright like the walls; "
                               "0: none", default=0.0, min=0.0, soft_max=30.0,
                               update=_changed)
    collar_tiers: IntProperty(name="Tiers", description="Collar: another collar hung "
                              "on each one's railing, the same again, this many in all "
                              "(each needs a railing to hang on)", default=1, min=1,
                              max=6, update=_changed)
    collar_alternate: BoolProperty(name="Alternate Out and In", description="Collar "
                                   "tiers: each tier leans the other way from the one "
                                   "below (out, in, out... or in, out, in...)",
                                   default=False, update=_changed)
    collar_crenels: BoolProperty(name="Battlements", description="Collar railing: "
                                 "notches cut along its top", default=False,
                                 update=_changed)
    cone_top: FloatProperty(name="Top Radius", description="Tube with walls all round or "
                            "all straight: how far its side walls' tops are from the "
                            "middle, where their bottoms are the strip distance; smaller "
                            "leans the walls in (a cone or faceted frustum), bigger flares "
                            "them out (a bowl). 0: straight up",
                            default=0.0, min=0.0, soft_max=80.0, update=_changed)
    cone_lean: FloatProperty(name="Lean", description="Tube: how far its side walls lean "
                             "in from upright (a cone), in degrees; less than 0 flares "
                             "them out. Another way to set Top Radius (they change "
                             "together): Top Radius = Strip Distance - Height x tan(Lean)",
                             min=-80.0, max=80.0, soft_min=-45.0, soft_max=45.0,
                             precision=1, get=_cone_lean_get, set=_cone_lean_set)
    strips: IntProperty(name="Strips", description="Tube: its walls cut as one strip of "
                        "paper, or two (left side and front, right side and back) joined "
                        "by a tab, so a big tube or castle fits the print sheet",
                        default=1, min=1, max=2, update=_changed)
    roof: EnumProperty(name="Roof", items=[
        ("NONE", "None", "Open top"),
        ("POINTED", "Pointed", "Pyramid or ridge roof (set Roof Height and Ridge)"),
        ("FLAT", "Flat", "Flat roof creased down the middle above the fold, optionally "
         "overhanging the walls"),
        ("GABLE", "Gabled", "Towers and cubes: gable ends on two faces, a rib between their tips and "
         "a roof stuck only to the rib, overhanging the walls")],
        update=_changed)
    gable_turn: BoolProperty(name="Turn Roof", description="Gabled tower roof: put the "
                             "gables on the other pair of faces, so the ridge runs the "
                             "other way", default=False, update=_changed)
    roof_fold: EnumProperty(name="Fold", items=[
        ("PEAK", "Peak", "The centre crease rises as the card closes"),
        ("DIP", "Dip", "The centre crease sinks into the tube as the card closes (needs "
         "walls at least as tall as the strip distance)")], update=_changed)
    wall_crenels: BoolProperty(name="Battlements", default=False, update=_changed,
                               description="Notches cut along the top of a tube's straight "
                               "walls (a tube without a roof)")
    wall_crenel_depth: FloatProperty(name="Notch Depth", default=5.0, min=1.0,
                                     soft_max=20.0, update=_changed,
                                     description="How deep the battlements' notches are (mm)")
    rib: FloatProperty(name="Centre Rib", description="Length of the rib holding a dipped "
                       "roof up from the spine (mm); 0 for none", default=20.0, min=0.0,
                       soft_max=150.0, update=_changed)
    lead: FloatProperty(name="Point", description="How far a floor's or ceiling's centre "
                        "runs on past the front of the stage (mm). It is shortened if it "
                        "would stick out when shut", default=0.0, min=0.0, soft_max=200.0,
                        update=_changed)
    eave: FloatProperty(name="Overhang", description="How far a roof reaches "
                        "past the walls all round (mm)", default=0.0, min=0.0, soft_max=40.0,
                        update=_changed)
    roof_height: FloatProperty(name="Roof Height", description="How far the roof rises "
                               "above the walls, card open flat (mm)", default=30.0, min=1.0,
                               soft_max=150.0, update=_changed)
    ridge: FloatProperty(name="Ridge", description="Length of the ridge along the fold (mm). "
                         "0 makes a pyramid; the full length makes a tent with upright ends",
                         default=0.0, min=0.0, soft_max=200.0, update=_changed)
    # tether
    from_uid: IntProperty()
    from_tube: EnumProperty(name="From", items=tube_items, get=_get_from, set=_set_from)
    from_pt: EnumProperty(name="Point", items=POINTS, update=_changed)
    to: EnumProperty(name="To", items=[
        ("LEFT", "Left Strip", "A foot glued on the left strip"),
        ("RIGHT", "Right Strip", "A foot glued on the right strip"),
        ("TUBE", "Another Tube", "A point on another tube")], update=_changed)
    to_uid: IntProperty()
    to_tube: EnumProperty(name="Tube", items=tube_items, get=_get_to, set=_set_to)
    to_pt: EnumProperty(name="Point", items=POINTS, default="FR", update=_changed)
    to_y: FloatProperty(name="Foot Position", description="Distance of the foot up the strip "
                        "from the bottom edge (mm)", default=60.0, min=0.0, soft_max=300.0,
                        update=_changed)
    slack: FloatProperty(name="Slack", description="Extra length so a creased tether never "
                         "pulls tight (mm)", default=0.0, min=0.0, soft_max=30.0,
                         update=_changed)
    bend: EnumProperty(name="Bend", items=[
        ("AUTO", "Auto", "The side that keeps the crease between the strips"),
        ("FRONT", "Front", "Crease bends towards the front"),
        ("BACK", "Back", "Crease bends towards the back")], update=_changed)
    # mouth
    jaw: FloatProperty(name="Jaw Length", description="How far the slit runs from the "
                       "fold on each side (mm)", default=30.0, min=2.0, soft_max=150.0,
                       update=_changed)
    upper: FloatProperty(name="Upper Jaw", description="Fold height of the upper jaw "
                         "above the slit (mm)", default=20.0, min=1.0, soft_max=150.0,
                         update=_changed)
    lower: FloatProperty(name="Lower Jaw", description="Fold height of the lower jaw "
                         "below the slit (mm)", default=15.0, min=1.0, soft_max=150.0,
                         update=_changed)
    symmetric: BoolProperty(name="Symmetric", default=True, update=_sym)
    fold_flat: BoolProperty(name="Fold Flat", default=True, update=_changed,
                            description="Asymmetric V-fold: work out the piece angles from "
                            "the glue angles and the Lean, so the piece always folds flat "
                            "in the closed card (left piece angle = right glue angle + Lean, "
                            "right piece angle = left glue angle + Lean; glue angles over 90 "
                            "point it backwards and are measured from the other end of the "
                            "spine). Off: set them yourself")
    lean: FloatProperty(name="Lean", description="How much each piece angle is bigger than "
                        "the opposite glue angle (degrees). The centre crease leans towards "
                        "the side with the bigger glue angle; more Lean, steeper planes",
                        default=20.0, min=1.0, max=90.0, update=_changed)
    phi_l: FloatProperty(name="Glue Angle L", description="Angle between the spine and "
                         "the left glue line (degrees)", default=60.0, min=5.0,
                         max=175.0, update=_sym)
    phi_r: FloatProperty(name="Glue Angle R", default=60.0, min=5.0, max=175.0,
                         update=_changed)
    alpha_l: FloatProperty(name="Piece Angle L", description="Angle between the piece's "
                           "centre fold and its left glue edge (degrees). Must be at "
                           "least the glue angle or the paper tears before the card "
                           "is flat", default=80.0, min=5.0, max=175.0, update=_sym)
    alpha_r: FloatProperty(name="Piece Angle R", default=80.0, min=5.0, max=175.0,
                           update=_changed)
    glue: FloatProperty(name="Glue Length", description="Length of each glue edge (mm)",
                        default=40.0, min=2.0, soft_max=150.0, update=_changed)
    rail: FloatProperty(name="Railing", description="Box fold: a railing stuck on the "
                        "outside of its front, standing this far above the top (mm). On a "
                        "tube's or cube's wall, or in front of a box, the box fold is a "
                        "balcony and its top the floor. 0: none", default=0.0, min=0.0,
                        soft_max=60.0, update=_changed)
    rail_open: BoolProperty(name="Open Railing", description="Cut the railing into "
                            "posts under a top rail", default=False, update=_changed)
    support: EnumProperty(name="Front", items=[
        ("SOLID", "Solid", "The box fold's front is whole"),
        ("ARCHES", "Arches", "The front is cut into an arcade, so a balcony stands on "
         "pillars")], update=_changed)
    bays: IntProperty(name="Arches", description="How many arches across the front",
                      default=3, min=1, max=12, update=_changed)
    peaks: IntProperty(name="Peaks", default=1, min=1, max=8, update=_changed,
                       description="Box fold or strap: creases along the strip so it "
                       "zig-zags into this many peaks as the card closes (still glued only "
                       "at its ends). Each valley between two peaks opens like a small spine "
                       "and can carry a pop-up (Fold: Valley)")
    gully: IntProperty(name="Gully", default=1, min=1, max=5, update=lambda s, c: _fold_changed(s, c),
                       description="Which valley of a strap with several peaks, counted from "
                       "the left")
    tri45: EnumProperty(name="45° Triangles", default="NONE", update=_changed, items=[
        ("NONE", "None", "No triangles"),
        ("TOP", "Top", "A pair at the top end of the fold between top and front"),
        ("BOTTOM", "Bottom", "A pair at the bottom end"),
        ("BOTH", "Both", "A pair at each end")],
        description="Two small triangles cut into the corner where the box's top meets its "
        "front, at its top or bottom edge, on a 45° fold: as the card closes they swing "
        "up out of the box. Stick moving pictures on them")
    tri_angle: FloatProperty(name="Triangle Angle (E)", default=45.0, min=20.0, max=70.0,
                             update=_changed, description="The angle between each "
                             "triangle's fold and the box's corner crease, in degrees. A "
                             "turning disc on them turns twice this as the card closes "
                             "(60: a third of a turn)")
    tri_disc: EnumProperty(name="Turning Disc", default="NONE", update=_changed, items=[
        ("NONE", "None", "Just the triangles"),
        ("FRONT", "On the Front", "A disc lying on the box's front, centred where the "
         "triangles meet, turned by an L-shaped piece glued to the top triangle"),
        ("TOP", "On the Top", "A disc lying on the box's top, centred where the triangles "
         "meet, turned by an L-shaped piece glued to the front triangle")],
        description="A disc (a wheel, a face, a dial) at the pair of triangles (the top "
        "pair, with a pair at both ends), turning in its own plane as the card opens and "
        "closes")
    tri_disc_b: EnumProperty(name="Bottom Pair's Disc", default="NONE", update=_changed,
                             items=[
                                 ("NONE", "None", "Just the triangles"),
                                 ("FRONT", "On the Front", "A disc lying on the box's front"),
                                 ("TOP", "On the Top", "A disc lying on the box's top")],
                             description="With a pair of triangles at both ends: the bottom "
                             "pair's own turning disc")
    disc_show: BoolProperty(name="Show the Disc", default=True, update=_changed,
                            description="Show the turning disc itself; off, only the L "
                            "piece's turning arm shows (glue paste-ons on either)")
    disc_r: FloatProperty(name="Disc Radius", default=0.0, min=0.0, soft_max=80.0,
                          update=_changed, description="The turning disc's radius in mm "
                          "(0: one and a half times the triangles' size)")
    tri_size: FloatProperty(name="Triangle Size", default=12.0, min=2.0, soft_max=60.0,
                            update=_changed,
                            description="How far down the crease (and out along the edge) "
                            "each pair of 45° triangles reaches (mm)")
    strap: BoolProperty(name="Strap (lies flat)", default=False, update=lambda s, c: _strap(s, c),
                        description="Equal sides, so it lies flat on the pages when the card "
                        "is open: its two glue folds become gullies off the centre that "
                        "open just like the spine, for pop-ups away from it (Tutorial 9)")
    pleat: FloatProperty(name="Concertina", default=0.0, min=0.0, max=170.0,
                         update=_changed,
                         description="For extra creases that leave the paper free to fold "
                         "more than one way (a fan, a concertina): how far they fold when "
                         "the card is shut (degrees), alternating mountain and valley, as if "
                         "pre-folded. They open out flat with the card. 0: they fold only as "
                         "far as they must")
    box_reach: FloatProperty(name="Longer Sides", default=0.0, min=0.0, soft_max=100.0,
                             precision=1, update=_changed,
                             description="Box fold: make both sides this much longer than a "
                             "plain box fold's (a quadrilateral): it still lies flat when the "
                             "card shuts, and stands out on a point with the card open. "
                             "0: a plain box fold")
    slide_style: EnumProperty(name="Style", update=_changed, items=[
        ("WINDOW", "Behind a Window", "The strip swaps pictures in a window cut in the page"),
        ("SLOT", "Riding on Top", "Tongues through a slot carry a picture across the page"),
        ("KNEE", "Knee", "Tongues through a slot pull a knee up into a ridge"),
        ("EXTEND", "Growing Picture", "Card comes out of a slit, so the picture grows, or "
         "appears out of nowhere"),
        ("BLINDS", "Venetian Blind", "Slats come out of slits and cover the picture band "
         "by band with another"),
        ("FLIP", "Flip-over Flap", "A flap that swings right over, away from the side the "
         "strip is pulled"),
        ("WAVE", "Waving Arm", "An arm that pivots at a slit and waves as the strip is "
         "pulled"),
        ("PIVOT", "Turning Picture", "A picture on a hub behind the page, turned by its "
         "arm in the strip, seen through a window"),
        ("ROCK", "Rocking Picture", "A picture on the front, on a hub through the page, "
         "rocking as the strip is pulled"),
        ("BAR", "Pull Bar", "A picture behind a window, linked to the strip by a bar, so "
         "it moves another way from the pull"),
        ("RETRACT", "Drawn Through a Slit", "A bar from the strip pushes a picture out of a "
         "slit, square to the pull"),
        ("ARMS", "Several Arms", "A disc turned by the strip swings arms that come out "
         "through slits"),
        ("SWOOP", "Swoop", "A curved picture on a turning disc comes round out of a slit"),
        ("DANCERS", "Jointed Chain", "Three pictures hinged end to end on hubs, one end "
         "turned by the strip"),
        ("AUTOSTRIP", "Automatic Strip", "Opening the card draws the strip in by itself"),
        ("AUTOFLAP", "Automatic Flap", "Opening the card swings a flap up, or right over"),
        ("BOW", "Automatic Bow", "Opening the card bows a piece up into a curve"),
        ("SHUTTERS", "Shutter Scene", "Two pull tabs slide shutters apart from a layered "
         "scene behind a window"),
        ("WOVEN", "Woven Slide", "The strip is woven through two slits and runs on top "
         "between them")],
        default="WINDOW")
    slide_bands: IntProperty(name="Bands", default=4, min=2, max=8, update=_changed)
    slide_show: FloatProperty(name="Out at Rest", default=10.0, soft_min=-40.0,
                              soft_max=60.0, update=_changed,
                              description="How much is out of the slit before pulling "
                              "(below 0: it starts that far back, out of sight)")
    slide_turn: FloatProperty(name="Turns", default=170.0, min=20.0, max=175.0,
                              update=_changed, description="How far the flap swings, "
                              "in degrees")
    slide_reach: FloatProperty(name="Pivot to Strip", default=20.0, min=8.0,
                               soft_max=60.0, update=_changed,
                               description="How far below the pivot the strip runs: "
                               "nearer makes the arm swing further")
    auto_reach: FloatProperty(name="Glue from Spine", default=8.0, min=4.0, soft_max=30.0,
                              update=_changed, description="Where the automatic strip is "
                              "glued on the other page: it is drawn in twice this far")
    link_x2: FloatProperty(name="Second Hub From Spine", default=0.0, min=0.0, soft_max=300.0,
                           update=_changed, description="Where the chain's other page hub "
                           "is (0: beside the first, towards the spine)")
    link_y2: FloatProperty(name="Second Hub Up", default=0.0, min=0.0, soft_max=400.0,
                           update=_changed, description="(0: level with the first)")
    link_l1: FloatProperty(name="First Limb", default=0.0, min=0.0, soft_max=100.0,
                           update=_changed, description="From the first hub (0: Limb Length)")
    link_l3: FloatProperty(name="Third Limb", default=0.0, min=0.0, soft_max=100.0,
                           update=_changed, description="From the second hub (0: Limb Length)")
    link_arms: IntProperty(name="Arms", default=2, min=1, max=3, update=_changed)
    cross: FloatProperty(name="Cross Over", default=0.0, min=0.0, soft_max=80.0,
                         update=_changed, description="A glued box fold: its top and front "
                         "cut as two strips, each running on this far past the corner, "
                         "interlocked where they cross (mm; 0: a plain box fold)")
    cross_style: EnumProperty(name="Join", items=[
        ("SLITS", "Half Slits", "Each strip slit half way, slid together"),
        ("THREAD", "Threaded", "A window in the top strip; the front strip, narrowed there, "
         "is folded to pass through it")], default="SLITS", update=_changed)
    rev_n: IntProperty(name="Reverse Tiers", default=0, min=0, max=3, update=_changed,
                       description="Turn the end of a V-fold back on itself, up to three "
                       "times (a muzzle, a jaw, a long asymmetric extension)")
    rev_at: FloatVectorProperty(name="At", size=3, default=(30.0, 20.0, 18.0), min=2.0,
                                soft_max=150.0, update=_changed,
                                description="How far up the crease from the point (the "
                                "first) or from the tier before, in mm")
    rev_l: FloatVectorProperty(name="Left", size=3, default=(90.0, 60.0, 90.0), min=10.0,
                               max=170.0, update=_changed,
                               description="The left crease's angle from the crease as it "
                               "goes on up")
    rev_r: FloatVectorProperty(name="Right", size=3, default=(60.0, 90.0, 60.0), min=10.0,
                               max=170.0, update=_changed,
                               description="The right crease's angle from the crease as it "
                               "goes on up")
    zz_lean: FloatProperty(name="Lean", default=0.0, min=-30.0, max=30.0, update=_changed,
                           description="Zig-zag with one face a side: lean its two outer "
                           "creases, mirrored (above 0 they close in towards the top, below "
                           "0 they flare out)")
    slide_shape: EnumProperty(name="Window Shape", update=_changed, items=[
        ("RECT", "Rectangle", ""), ("CIRCLE", "Circle", "")], default="RECT")
    slide_w: FloatProperty(name="Window Width", default=30.0, min=4.0, soft_max=150.0,
                           update=_changed, description="Across the page (a circle's diameter)")
    slide_h: FloatProperty(name="Window Height", default=30.0, min=4.0, soft_max=150.0,
                           update=_changed, description="Up the page")
    slide_cols: IntProperty(name="Windows Across", default=1, min=1, max=4, update=_changed)
    slide_rows: IntProperty(name="Windows Up", default=1, min=1, max=4, update=_changed)
    slide_gap: FloatProperty(name="Gap", default=0.0, min=0.0, soft_max=100.0,
                             update=_changed, description="Between windows (0: just enough "
                             "for both pictures)")
    slide_dir: EnumProperty(name="Pull", update=_changed, items=[
        ("SIDE", "Out to the Side", "The strip leaves by the page's outer edge"),
        ("TOP", "Up", "It leaves by the top edge"),
        ("BOTTOM", "Down", "It leaves by the bottom edge")], default="SIDE")
    slide_travel: FloatProperty(name="Travel", default=0.0, min=0.0, soft_max=150.0,
                                update=_changed,
                                description="How far the strip slides (0: just past the "
                                "window, so one picture changes right over to the other)")
    fan_angle: FloatProperty(name="Angled Glue Lines", default=0.0, min=-60.0, max=60.0,
                             precision=1, update=_changed,
                             description="Box fold: turn its glue lines (degrees), mirrored "
                             "either side of the fold, so they meet the fold below the strip "
                             "(positive: it widens upward) or above it (negative). Its "
                             "crease meets them there too, and its panels tilt into new "
                             "planes as it opens. Height is how far out the glue lines are "
                             "at the strip's bottom. 0: a square box fold")
    fan_creases: EnumProperty(name="Creases", update=_changed,
                              items=[("ONE", "One", "One crease down the middle, like a box "
                                      "fold's"),
                                     ("THREE", "Three", "Two creases with a free middle "
                                      "between them, and a third down the middle's centre: "
                                      "the middle spans the gap like a shelf, and folds down "
                                      "its centre as the card shuts")])
    fan_crease: FloatProperty(name="Crease Angle", default=0.0, min=0.0, max=85.0, precision=1,
                              update=_changed,
                              description="Angled box fold: the angle on the strip between "
                              "each glue line and the crease next to it (degrees). The glue "
                              "angle (half of it with three creases) lies flat when open; "
                              "bigger stands up even open flat. 0: lie flat")
    slant: FloatProperty(name="Slant", default=0.0, min=-60.0, max=60.0, precision=1,
                         update=_changed,
                         description="Box fold or strap: run the strip across the fold at "
                         "an angle (degrees from square). Its creases stay parallel to the "
                         "fold; one end sits further up the card than the other, so what "
                         "stands on its folds is offset diagonally")
    glue_from: FloatProperty(name="Glued From", default=0.0, min=0.0, soft_max=100.0,
                             update=_changed, description="Glued away from the spine: "
                             "the glue lines still meet at the fold, but "
                             "the tabs start this far out along them (mm), and the piece is "
                             "cut away in an arch between them. 0: glued right up to the "
                             "fold")
    glue_from_r: FloatProperty(name="Glued From R", default=0.0, min=0.0, soft_max=100.0,
                               update=_changed, description="Where the right tab starts "
                               "along its glue line (mm), for an asymmetrical piece")
    arch: FloatProperty(name="Arch Height", default=0.0, min=0.0, soft_max=200.0,
                        update=_changed, description="How far up the crease the arch cut "
                        "away between the tabs reaches (mm). 0: as high as the tabs are "
                        "far out")
    arch_uneven: BoolProperty(name="Uneven Sides", default=False, update=_changed,
                              description="Glued away from the spine: each side its own "
                              "glue length and start, even with the angles symmetric")
    arch_shape: EnumProperty(name="Cut Shape", items=[
        ("STRAIGHT", "Straight", "A straight cut from each tab start to the top of the arch"),
        ("ROUND", "Round", "A rounded arch"),
        ("BOX", "Square", "Square: straight up from the tab starts, then straight across"),
        ("SQUARE", "Rounded Square", "A square with rounded corners: up from the tab "
         "starts, round, then across"),
        ("POINTED", "Pointed", "A pointed (gothic) arch, curving in to a peak")],
        default="STRAIGHT", update=_changed,
        description="The shape cut away between the tabs")
    on_top: BoolProperty(name="On Top", default=False, update=_changed,
                         description="Stuck on top of the V-fold it "
                         "stands on. That one's top is cut to a point along the glue lines "
                         "and its own tabs stick under this piece")
    top_angle: FloatProperty(name="Point Angle", default=60.0, min=5.0, max=175.0,
                             update=_changed, description="On Top: the angle between the "
                             "lifting piece's crease (pointing down) and each side of its "
                             "top. Under 90 the top is a point; over 90 "
                             "it's a V, the sides rising from the crease")
    top_angle_r: FloatProperty(name="Point Angle R", default=60.0, min=5.0, max=175.0,
                               update=_changed, description="On Top, asymmetric: the right "
                               "side of the point")
    top_piece: FloatProperty(name="Top Piece Angle", default=80.0, min=5.0, max=175.0,
                             update=_changed, description="On Top: on the top piece, the "
                             "angle between its crease (pointing down, past where it meets "
                             "the lifting piece) and where its tab sticks. "
                             "Larger than the point angle; nearer it, the top piece stands "
                             "up; larger, it lies flatter")
    top_below: FloatProperty(name="Below the Join", default=0.0, min=0.0, soft_max=150.0,
                             update=_changed, description="On Top: how far the top piece "
                             "carries on below where it meets the lifting piece, down its "
                             "crease (a nose, a tail, a body)")
    top_piece_r: FloatProperty(name="Top Piece Angle R", default=80.0, min=5.0, max=175.0,
                               update=_changed, description="On Top, asymmetric: the "
                               "right side")
    glue_r: FloatProperty(name="Glue Length R", default=0.0, min=0.0, soft_max=150.0,
                          update=_changed,
                          description="Asymmetric V-fold: length of the right glue edge "
                          "(mm; 0 = as the left)")
    tab_side: EnumProperty(name="Tab Side", items=[
        ("IN", "Inside", "Tabs fold in, under the piece"),
        ("OUT", "Outside", "Tabs fold out, away from the piece")], update=_changed)
    # shared
    height: FloatProperty(name="Height", description="V-fold: length of the centre fold. "
                          "Box: distance up the left page (mm)", default=50.0, min=2.0,
                          soft_max=150.0, update=_changed)
    depth: FloatProperty(name="Depth", description="Distance across the right page (mm)",
                         default=30.0, min=2.0, soft_max=150.0, update=_changed)
    width: FloatProperty(name="Width", description="Width along the spine (mm)",
                         default=50.0, min=2.0, soft_max=200.0, update=_changed)
    faces_n: IntProperty(name="Faces Each Side", default=1, min=1, max=6, update=_changed,
                         description="Zig-zag: how many faces each side between the glued wall "
                         "and the centre crease. 1 juts like a V; more make a concertina")
    face_w: FloatProperty(name="Face Width", default=30.0, min=3.0, soft_max=200.0,
                          update=_changed, description="Zig-zag: each face's width (mm)")
    faces_uneven: BoolProperty(name="Uneven Faces", default=False, update=_changed,
                               description="Zig-zag: give each face its own width")
    faces: StringProperty(name="Face Widths", default="30", update=_changed,
                          description="Each face's width from the glued wall in to the centre "
                          "crease, one side, in mm separated by commas (zig-zag with Uneven "
                          "Faces: '25, 20'; quadrilaterals: the back's two faces)")
    jut: EnumProperty(name="Centre", items=[
        ("FRONT", "Juts Forward", "The centre crease comes forward, towards the bottom of "
         "the card"),
        ("BACK", "Sits Back", "The centre crease sits back, towards the top of the card")],
        default="FRONT", update=_changed)
    cut_bottoms: EnumProperty(name="Bottoms", items=[
        ("LIGHT", "Cut Lightly", "Cut the walls' bottoms away only where they'd dig more than "
         "a few mm into a page as it moves (card gives that much)"),
        ("CLEAR", "Cut to Clear", "Cut the walls' bottoms away wherever they'd touch a page"),
        ("NONE", "Leave Square", "No cut: the bottoms rub on the pages as it moves")],
        default="LIGHT", update=_changed,
        description="Zig-zags and quadrilaterals: walls standing on angled strips tip their "
        "bottom edges down towards the pages part way open")
    q_back1: FloatProperty(name="Back, Outer Face", default=16.0, min=3.0, soft_max=200.0,
                           update=_changed, description="Quadrilaterals: the back's face from "
                           "the strip to its crease (D), each side (mm)")
    q_back2: FloatProperty(name="Back, Centre Face", default=16.0, min=3.0, soft_max=200.0,
                           update=_changed, description="Quadrilaterals: the back's face from "
                           "that crease to the centre crease (E), each side (mm)")
    q_side: FloatProperty(name="Side", default=25.0, min=3.0, soft_max=200.0, update=_changed,
                          description="Quadrilaterals: the side piece's face from the strip's "
                          "far end to the front (mm). Its other face is worked out so the "
                          "quadrilateral folds flat")
    q_front: FloatProperty(name="Front", default=30.0, min=3.0, soft_max=200.0,
                           update=_changed, description="Quadrilaterals: each half of the "
                           "front strip, from a side piece to the centre crease (mm)")
    q_side_h: FloatProperty(name="Side Height", default=30.0, min=3.0, soft_max=200.0,
                            update=_changed)
    q_front_h: FloatProperty(name="Front Height", default=25.0, min=3.0, soft_max=200.0,
                             update=_changed)
    tab: FloatProperty(name="Tab Size", description="Glue tab size (mm)", default=12.0,
                       min=3.0, soft_max=30.0, update=_changed)
    vside: EnumProperty(name="Fold", description="Which half of the host V-fold, and "
                        "which side of it", items=[
                            ("FL", "In Front, Left", "Stands on the page in front of the "
                             "left half, the half as its background"),
                            ("BL", "Behind, Left", "Inside the V, against the back of the "
                             "left half"),
                            ("FR", "In Front, Right", "Stands on the page in front of the "
                             "right half"),
                            ("BR", "Behind, Right", "Inside the V, against the back of the "
                             "right half"),
                            ("V", "On the Crease", "Across the V-fold's own centre crease, "
                             "between its halves: the V-fold is its spine")],
                        update=_vside_changed)
    cut_above: BoolProperty(name="Cut Away Background Above", default=False,
                            update=_changed,
                            description="A V-fold on the card's spine whose glue lines fall "
                            "away from it (Glue Angle over 90) as a roof or ceiling: cut the "
                            "background away above its glue lines, so only the V-fold shows "
                            "above them")
    valley: BoolProperty(name="Upside Down (Valley Floor)", default=False,
                         update=_changed,
                         description="The roof turned upside down: the background is cut "
                         "away below two lines rising from the spine and a V-fold floor is "
                         "glued along them, dipping to a valley")
    level: BoolProperty(name="Level Ridge", default=True, update=_changed,
                        description="Work out the roof's piece angle so its ridge runs "
                        "level when the card (or stage) is fully open. Off: set the Piece "
                        "Angle yourself (bigger tilts the ridge up)")
    on_crease: BoolProperty(name="On the Crease", default=False, update=_on_crease_changed,
                            description="Stand on the floor's (ceiling's) centre crease "
                            "instead of in a corner. Only V-folds can: from the stage side "
                            "the crease is a mountain fold")
    # stand-up
    pic_on: EnumProperty(name="Glued On", items=pic_on_items, get=_pic_on_get,
                         set=_pic_on_set, description="What the picture is glued on")
    face: StringProperty(description="The face (panel) a picture is glued on")
    pic_face: EnumProperty(name="Face", items=pic_face_items, get=_pic_face_get,
                           set=_pic_face_set, description="Which face it is glued on: X "
                           "runs across it from its centre, Y up from its bottom edge")
    pic_side: EnumProperty(name="Side", default="FRONT", update=_changed, items=[
        ("FRONT", "Front", "On the printed side of the face"),
        ("BACK", "Back", "On the back of the face")])
    slot_page: EnumProperty(name="Glued On", default="L", update=_changed, items=[
        ("L", "Left Page", "Its sticking strip glued on the left page"),
        ("R", "Right Page", "Its sticking strip glued on the right page")],
        description="Slotted piece: which page its sticking strip is glued on")
    slot_strip: FloatProperty(name="Strip From Spine", default=10.0, min=1.0, soft_max=150.0,
                              update=_changed, description="Slotted piece: how far from the "
                              "spine its sticking strip is glued (nearer or further changes "
                              "the angle it juts out at)")
    slot_run: EnumProperty(name="Slot Runs", default="ACROSS", update=_changed, items=[
        ("ACROSS", "Along the Fold Line", "The slot runs as the line the face turns about"),
        ("UP", "Up a V-fold Half", "The slot runs up a V-fold half, the piece standing on "
         "a strip in front of the V (Birmingham 61)"),
        ("SAW", "Sawing Blade", "A toothed blade glued on a page through a slot in a box fold's "
         "face: it saws and rattles as the card moves (Birmingham 120)")])
    slot_turn: FloatProperty(name="Strip Turn", default=70.0, min=5.0, max=120.0,
                             update=_changed, description="Slot up a V-fold half: the "
                             "strip's angle from the spine, going down the page (degrees)")
    slot_up: FloatProperty(name="Upright", default=0.0, min=0.0, soft_max=150.0,
                           update=_changed, description="Above 0, the piece rises this far "
                           "from its strip, creases, and runs out through the slot as an arm "
                           "(Birmingham 64)")
    slot_jut: FloatProperty(name="Juts Out", default=30.0, min=2.0, soft_max=150.0,
                            update=_changed, description="Slotted piece: how far it reaches "
                            "out past the face when the card is open (cut its shape as you "
                            "like)")
    pic_x: FloatProperty(name="X", default=0.0, soft_min=-200.0, soft_max=200.0,
                         update=_changed, description="Where the picture's bottom left "
                         "corner is, across the face from its centre (mm; negative to the "
                         "left)")
    pic_y: FloatProperty(name="Y", default=0.0, soft_min=-200.0, soft_max=200.0,
                         update=_changed, description="Where the picture's bottom left "
                         "corner is, up the face from its bottom edge (mm; negative below "
                         "it)")
    pic_turn: FloatProperty(name="Turn", default=0.0, min=-360.0, max=360.0, update=_changed,
                            description="Turns the picture about its bottom left corner "
                            "(degrees)")
    tri_pic_layout: EnumProperty(name="Pictures", default="ALONG", update=_changed, items=[
        ("ALONG", "Along the Crease", "Each picture's bottom edge along the box's crease, "
         "from the box's edge in, reaching out across the box's face: it swings up out of "
         "the box with its triangle"),
        ("OUT", "Out Past the Edge", "Each picture standing on its triangle, reaching out "
         "past the box's top or bottom edge")],
        description="How Pictures on the 45° triangles are laid out")
    stand: EnumProperty(name="Picture", items=[
        ("UPRIGHT", "Upright", "The picture stands parallel to the background, held by a "
         "bridge from the background to its back"),
        ("TAIL", "Upright, Rolled Tail", "One piece: the picture's paper runs on below it "
         "along the floor to the corner, up the background, and out again as the bridge "
         "onto its own back, a small box rolled up behind it. Easier to fit small or in a "
         "tight space"),
        ("FLAT", "Flat", "The picture lies parallel to the floor (a flying carpet), glued to "
         "the background and held up by a leg")], update=_changed)
    img_w: FloatProperty(name="Picture Width", description="Width of the picture along "
                         "the fold (mm), from where its bridge or leg starts", default=80.0,
                         min=2.0, soft_max=250.0, update=_changed)
    img_h: FloatProperty(name="Picture Height", description="Upright: height of the "
                         "picture from the floor. Flat: how far it reaches out from the "
                         "background (mm)", default=90.0, min=2.0, soft_max=250.0,
                         update=_changed)
    lines: CollectionProperty(type=PopupLine)
    active_line: IntProperty(name="Line")

    def to_dict(self):
        d = dict(uid=self.uid, label=self.label, y=self.y, tab=self.tab,
                 host=self.host_uid, fold=self.fold, side=self.side, wall=self.wall,
                 gully=self.gully,
                 vside="V" if self.on_crease else self.vside)
        if self.kind == "TUBE":
            d.update(type="TUBE", x=self.x, depth=self.depth, height=self.height,
                     front=self.front, back=self.back, front_style=self.front_style,
                     back_style=self.back_style, tab_side=self.tab_side, roof=self.roof,
                     strips=self.strips, cone_top=self.cone_top,
                     wall_crenels=self.wall_crenels,
                     wall_crenel_depth=self.wall_crenel_depth,
                     roof_height=self.roof_height, ridge=self.ridge,
                     roof_fold=self.roof_fold, eave=self.eave, rib=self.rib,
                     face=self.muzzle, face_ear=self.face_ear, face_width=self.face_width, face_len=self.face_len,
                     face_dart=self.face_dart, face_brow=self.face_brow,
                     face_clock=self.face_clock, pair=self.pair, pair_bend=self.pair_bend)
        elif self.kind == "ROOF":
            d.update(type="ROOF", phi_l=self.phi_l, alpha_l=self.alpha_l, glue=self.glue,
                     height=self.height, level=self.level, tab_side=self.tab_side,
                     valley=self.valley,
                     pleat=self.pleat,
                     lines=[dict(kind=ln.kind, mirror=ln.mirror, pts=ln.points())
                            for ln in self.lines])
        elif self.kind == "FORCEFIELD":
            d.update(type="FORCEFIELD", ff_width=self.ff_width, ff_length=self.ff_length,
                     ff_taper=self.ff_taper, ff_spread=self.ff_spread,
                     ff_tab_side=self.ff_tab_side, ff_tab=self.ff_tab,
                     ff_rings=self.ff_rings)
        elif self.kind == "BOUQUET":
            d.update(type="BOUQUET", lily_size=self.lily_size, lily_split=self.lily_split,
                     lily_width=self.lily_width, lily_spread=self.lily_spread,
                     lily_glue=self.lily_glue, lily_spine=self.lily_spine)
        elif self.kind == "XFOLD":
            d.update(type="XFOLD", width=self.width, height=self.height, depth=self.depth,
                     xpairs=self.xpairs, xslit=self.xslit)
        elif self.kind == "VPLAT":
            d.update(type="VPLAT", width=self.width, height=self.height, depth=self.depth,
                     phi_l=self.phi_l, alpha_l=self.alpha_l, tab_side=self.tab_side,
                     vplat_down=self.vplat_down)
        elif self.kind == "PLATFORM":
            d.update(type="PLATFORM", width=self.width, height=self.height,
                     depth=self.depth, depth_r=self.depth_r, brace=self.brace,
                     brace_size=self.brace_size)
        elif self.kind == "ARMS":
            d.update(type="ARMS", arm_slot=self.arm_slot, arm_back=self.arm_back,
                     arm_width=self.arm_width, arm_len=self.arm_len, arm_y=self.arm_y,
                     arm_hand=self.arm_hand)
        elif self.kind == "SWING":
            d.update(type="SWING", swing_gap=self.swing_gap, swing_at=self.swing_at,
                     swing_side=self.swing_side, swing_dir=self.swing_dir,
                     swing_hinge=self.swing_hinge,
                     swing_angle=self.swing_angle, width=self.width, height=self.height,
                     arm_len=self.arm_len, arm_hand=self.arm_hand, tab=self.tab)
        elif self.kind == "CROSS":
            d.update(type="CROSS", cross_pos=self.cross_pos, cross_height=self.cross_height,
                     cross_width=self.cross_width, slot_height=self.slot_height,
                     foot_size=self.foot_size, feet=self.feet, tab=self.tab)
        elif self.kind == "BOXEND":
            d.update(type="BOXEND", width=self.width, height=self.height, depth=self.depth,
                     brace_size=self.brace_size, box_side=self.box_side,
                     box_ends=self.box_ends, far_tab=self.far_tab, tucks=self.tucks)
        elif self.kind == "RISER":
            d.update(type="RISER", width=self.width, height=self.height,
                     brace_size=self.brace_size, slotted=self.slotted,
                     cross_height=self.cross_height, cross_width=self.cross_width,
                     slot_height=self.slot_height, cross_pos=self.cross_pos,
                     cross_count=self.cross_count, cross_gap=self.cross_gap)
        elif self.kind == "SLOT":
            d.update(type="SLOT", face=self.face, x=self.pic_x, y=self.pic_y,
                     img_w=self.img_w, slot_page=self.slot_page, slot_strip=self.slot_strip,
                     slot_jut=self.slot_jut, slot_run=self.slot_run,
                     slot_turn=self.slot_turn, slot_up=self.slot_up)
        elif self.kind == "PIVOT":
            d.update(type="PIVOT", face=self.face, x=self.pic_x, y=self.pic_y,
                     img_w=self.img_w, turn=self.pic_turn, pivot_style=self.pivot_style,
                     pivot_turn=self.pivot_turn, pivot_handle=self.pivot_handle,
                     pivot_window=self.pivot_window, pivot_hub=self.pivot_hub,
                     pivot_behind=self.pivot_behind, pivot_wavy=self.pivot_wavy,
                     pivot_windows=self.pivot_windows,
                     pivot_win_shape=self.pivot_win_shape, pivot_win_w=self.pivot_win_w,
                     pivot_win_h=self.pivot_win_h, pivot_win_r=self.pivot_win_r,
                     pivot_win_at=self.pivot_win_at, pivot_win_place=self.pivot_win_place,
                     pivot_win_step=self.pivot_win_step, pivot_notch=self.pivot_notch,
                     pivot_notch_size=self.pivot_notch_size,
                     pivot_notch_depth=self.pivot_notch_depth,
                     pivot_win_r1=self.pivot_win_r1, pivot_win_r2=self.pivot_win_r2,
                     pivot_win_r3=self.pivot_win_r3, pivot_win_r4=self.pivot_win_r4,
                     pivot_win_r5=self.pivot_win_r5)
        elif self.kind == "PICTURE":
            d.update(type="PICTURE", face=self.face, x=self.pic_x, y=self.pic_y, img_w=self.img_w,
                     img_h=self.img_h, turn=self.pic_turn, pic_side=self.pic_side)
        elif self.kind == "JACK":  # always on its V-fold's crease
            d.update(type="JACK", height=self.height, depth=self.depth, vside="V",
                     jack_tabs=self.jack_tabs)
        elif self.kind == "DOUBLE45":
            d.update(type="DOUBLE45", width=self.width, height=self.height,
                     depth=self.depth)
        elif self.kind in ("ZIGZAG", "QUADS"):
            d.update(type=self.kind, phi_l=self.phi_l, x=self.x, width=self.width,
                     height=self.height, jut=self.jut,
                     faces=self.faces if self.kind == "ZIGZAG" else
                     f"{self.q_back1:g}, {self.q_back2:g}",
                     depth=self.q_side, front=self.q_front, back=self.q_side_h,
                     img_h=self.q_front_h, cut_bottoms=self.cut_bottoms)
            if self.kind == "ZIGZAG":
                d.update(zz_lean=self.zz_lean)
                d.update(bite=self.bite, bite_len=self.bite_len, bite_angle=self.bite_angle,
                         bite_at=self.bite_at)
        elif self.kind == "STANDUP":
            d.update(type="STANDUP", stand=self.stand, width=self.width, height=self.height,
                     depth=self.depth, img_w=self.img_w, img_h=self.img_h)
        elif self.kind == "STAGE":
            d.update(type="STAGE", phi_l=self.phi_l, glue=self.glue, height=self.height,
                     tab_side=self.tab_side)
        elif self.kind == "FRAME":
            d.update(type="FRAME", x=self.x, height=self.height)
        elif self.kind in ("FLOOR", "CEILING"):
            d.update(type=self.kind, depth=self.depth, lead=self.lead)
        elif self.kind == "HEAD":
            d.update(type="HEAD", width=self.width, height=self.height, head_base=self.head_base,
                     mouth_out=self.mouth_out if self.mouth_out > 0.0 else None,
                     mouth_down=self.mouth_down if self.mouth_out > 0.0 else None,
                     head_brow=self.head_brow, head_nose=self.head_nose,
                     head_muzzle=self.head_muzzle, head_chin=self.head_chin,
                     mouth_w=self.mouth_w, mouth_d=self.mouth_d, mouth_a=self.mouth_a,
                     head_jaw=self.head_jaw,
                     ear_clock=self.ear_clock, ear_base=self.ear_base, ear_size=self.ear_size)
        elif self.kind == "PYRAMID":
            d.update(type="PYRAMID", x=self.x, depth=self.depth, height=self.height,
                     ridge=self.ridge, front=self.front, back=self.back,
                     front_style=self.front_style, back_style=self.back_style,
                     tab_side=self.tab_side)
        elif self.kind == "TETHER":
            d.update(type="TETHER", from_uid=self.from_uid, from_pt=self.from_pt, to=self.to,
                     to_uid=self.to_uid, to_pt=self.to_pt, to_y=self.to_y, slack=self.slack,
                     bend=self.bend, height=self.height, tab_side=self.tab_side)
        elif self.kind == "CUBE":
            d.update(type="CUBE", size=self.size, height=self.height, lid=self.lid,
                     strut_at=self.strut_at, strut_side=self.strut_side,
                     size_r=self.size_r,
                     tab_side=self.tab_side,
                     roof=self.roof, roof_height=self.roof_height, eave=self.eave,
                     gable_turn=self.gable_turn,
                     roof_slope=self.roof_slope,
                     collar=self.collar, collar_below=self.collar_below,
                     collar_width=self.collar_width, collar_slope=self.collar_slope,
                     collar_corner=self.collar_corner, collar_gap=self.collar_gap,
                     collar_dir=self.collar_dir, collar_rail=self.collar_rail,
                     collar_crenels=self.collar_crenels, collar_tiers=self.collar_tiers,
                     collar_alternate=self.collar_alternate)
        elif self.kind == "PULLSLIDE":
            d.update(type="PULLSLIDE", side=self.side, x=self.x, slide_style=self.slide_style,
                     link_arms=self.link_arms, link_x2=self.link_x2, link_y2=self.link_y2,
                     link_l1=self.link_l1, link_l3=self.link_l3,
                     auto_reach=self.auto_reach, slide_bands=self.slide_bands,
                     slide_show=self.slide_show, slide_turn=self.slide_turn, slide_reach=self.slide_reach, slide_shape=self.slide_shape,
                     slide_w=self.slide_w, slide_h=self.slide_h, slide_dir=self.slide_dir,
                     slide_travel=self.slide_travel, slide_cols=self.slide_cols,
                     slide_rows=self.slide_rows, slide_gap=self.slide_gap, pull_out=self.pull_out,
                     pivot_notch=self.pivot_notch, pivot_notch_size=self.pivot_notch_size,
                     pivot_notch_depth=self.pivot_notch_depth)
        elif self.kind == "FLAP":
            d.update(type="FLAP", side=self.side, x=self.x, hinge=self.hinge,
                     width=self.width, length=self.length, angle=self.angle,
                     strip=self.strip, glue_at=self.glue_at, gap=self.gap,
                     pull_out=self.pull_out, flaps=self.flaps, flap_step=self.flap_step,
                     flap_delay=self.flap_delay,
                     pull_stops=self.pull_stops)
        elif self.kind == "MOUTH":
            d.update(type="MOUTH", jaw=self.jaw, upper=self.upper, lower=self.lower)
        elif self.kind == "VFOLD":
            al, ar = self.alpha_l, self.alpha_r
            if self.symmetric:
                ar = al
            elif self.fold_flat:
                if self.phi_l + self.phi_r > 180.0:  # pointing backwards (Birmingham 31)
                    al, ar = 180.0 - self.phi_r + self.lean, 180.0 - self.phi_l + self.lean
                else:
                    al, ar = self.phi_r + self.lean, self.phi_l + self.lean
            pl, pr = self.phi_l, self.phi_l if self.symmetric else self.phi_r
            top = self.on_top and self.host_uid and (self.vside == "V" or self.on_crease)
            if top:
                # Birmingham's B and C, measured down from the point
                tl, tr = self.top_angle, self.top_angle if self.symmetric else self.top_angle_r
                cl, cr = self.top_piece, self.top_piece if self.symmetric else self.top_piece_r
                pl, pr, al, ar = 180.0 - tl, 180.0 - tr, 180.0 - cl, 180.0 - cr
            each = not self.symmetric or self.arch_uneven
            d.update(type="VFOLD", phi_l=pl, alpha_l=al, phi_r=pr, alpha_r=ar,
                     glue=self.glue, height=self.height, tab_side=self.tab_side,
                     glue_r=self.glue if not each or self.glue_r <= 0 else self.glue_r,
                     glue_from=self.glue_from,
                     glue_from_r=self.glue_from_r if each else self.glue_from,
                     arch=self.arch, arch_shape=self.arch_shape,
                     bite=self.bite, bite_len=self.bite_len, bite_angle=self.bite_angle,
                     bite_steps=self.bite_steps, bite_step_angle=self.bite_step_angle,
                     bite_more=[(s.length, s.angle) for s in self.bite_more],
                     bite_at=self.bite_at,
                     rev_n=self.rev_n, rev_at=list(self.rev_at), rev_l=list(self.rev_l),
                     rev_r=list(self.rev_r),
                     on_top=bool(top), top_below=self.top_below,
                     x=self.glue_from, width=self.glue, jut=self.jut, zz_lean=self.zz_lean,
                     cut_bottoms=self.cut_bottoms,
                     faces=self.faces if self.faces_uneven else
                     ", ".join([f"{self.face_w:g}"] * self.faces_n),
                     m_d=self.m_d, m_e=self.m_e, m_c=self.m_c, m_f=self.m_f,
                     m_free=self.m_free,
                     m_outer_len=self.m_outer_len, m_outer_h=self.m_outer_h,
                     shape=self.shape, cut_above=self.cut_above, fan_pleats=self.fan_pleats,
                     fan_spread=self.fan_spread, fan_stand=self.fan_stand,
                     pleat=self.pleat,
                     vpleats=self.vpleats, vpleat_from=self.vpleat_from,
                     vpleat_gap=self.vpleat_gap, vpleat_angle=self.vpleat_angle,
                     vpleat_depth=self.vpleat_depth,
                     vpleat_fwd=list(self.vpleat_fwd),
                     lines=[dict(kind=ln.kind, mirror=ln.mirror, pts=ln.points())
                            for ln in self.lines])
        else:
            d.update(type="BOX", style="CUT" if self.kind == "BOXCUT" else "GLUED",
                     roof=self.roof, roof_height=self.roof_height, eave=self.eave,
                     roof_slope=self.roof_slope, roof_below=self.roof_below,
                     collar=self.collar, collar_below=self.collar_below,
                     collar_width=self.collar_width, collar_slope=self.collar_slope,
                     collar_corner=self.collar_corner, collar_gap=self.collar_gap,
                     collar_dir=self.collar_dir, collar_rail=self.collar_rail,
                     collar_crenels=self.collar_crenels, collar_tiers=self.collar_tiers,
                     collar_alternate=self.collar_alternate,
                     battlements=self.battlements,
                     gable_turn=self.gable_turn, cross=self.cross,
                     cross_style=self.cross_style,
                     width=self.width, height=self.height,
                     depth=self.height if (self.strap and self.kind == "BOX") else self.depth,
                     slant=self.slant, fan_angle=self.fan_angle if self.kind == "BOX" else 0.0,
                     box_reach=self.box_reach if self.kind == "BOX" and not self.strap
                     else 0.0,
                     fan_creases=self.fan_creases, fan_crease=self.fan_crease,
                     peaks=self.peaks if self.kind == "BOX" else 1,
                     tab_side=self.tab_side, box_roll=self.box_roll,
                     pleat=self.pleat, tri45=self.tri45, tri_size=self.tri_size,
                     tri_angle=self.tri_angle, tri_disc=self.tri_disc, disc_r=self.disc_r,
                     tri_disc_b=self.tri_disc_b,
                     disc_show=self.disc_show,
                     rail=self.rail if self.kind == "BOX" else 0.0,
                     rail_open=self.rail_open, support=self.support, bays=self.bays,
                     lines=[dict(kind=ln.kind, mirror=ln.mirror, pts=ln.points())
                            for ln in self.lines])
        return d


def _sizes():
    from .core.model import CARD_PRESETS
    items = [(k, v[3], v[4]) for k, v in CARD_PRESETS.items()]
    return items + [("CUSTOM", "Custom", "Set page width and spine length")]


SIZES = _sizes()

PAPERS = {
    "A4L": ((297.0, 210.0), "A4 landscape"),
    "A4P": ((210.0, 297.0), "A4 portrait"),
    "A3L": ((420.0, 297.0), "A3 landscape"),
    "LETTER": ((279.4, 215.9), "US Letter landscape"),
    "TABLOID": ((431.8, 279.4), "Tabloid 11 x 17 in landscape"),
    "MAT12": ((304.8, 304.8), "Cutting mat 12 x 12 in"),
    "MAT24": ((609.6, 304.8), "Cutting mat 12 x 24 in"),
}


_on_items = []


def on_items(self, context):
    """Every piece of paper the opening can be cut in: the card (a stage's
    background) or any mechanism's piece, roofs, ribs and strips included."""
    global _on_items
    st = context.scene.popup if context and context.scene else None
    meta = live.meta(st.rig) if st is not None else None
    items = []
    if meta:
        for name, info in sorted(meta["pieces"].items(), key=lambda kv: kv[1]["slot"]):
            label = ("Background" if st.stage_master else "Card") if info["is_card"] \
                else info["label"]
            items.append((name, label, "", "FILE_BLANK" if info["is_card"] else "OBJECT_DATA",
                          int(info["slot"])))
    if not items:
        items = [("Card", "Card", "", "FILE_BLANK", 0)]
    _on_items = items
    return _on_items


def _opening_changed(self, context):
    scene = context.scene
    live.schedule(scene)
    if self.through == "NEXT" or self.get("_was_next"):
        from . import holes
        for other in holes._neighbours(scene):
            if other is not None and other != scene:
                live.schedule(other)
    self["_was_next"] = self.through == "NEXT"


def _on_get(self):
    st = bpy.context.scene.popup
    meta = live.meta(st.rig)
    if meta and self.on_piece in meta["pieces"]:
        return int(meta["pieces"][self.on_piece]["slot"])
    return 0 if not self.on_uid else 1 + self.on_uid


def _on_set(self, v):
    st = bpy.context.scene.popup
    meta = live.meta(st.rig)
    if meta:
        for name, info in meta["pieces"].items():
            if int(info["slot"]) == v:
                if name != self.on_piece:
                    self.face = ""
                self.on_piece = name
                break
    live.schedule(bpy.context.scene)


_face_items = []
def face_items(self, context):
    """The faces of the piece an opening is cut in (folded panels: a box's
    top and front, a cube's walls, a page)."""
    global _face_items
    st = context.scene.popup if context and context.scene else None
    meta = live.meta(st.rig) if st is not None else None
    items = [("WHOLE", "Whole Piece", "X and Y on the whole piece's pattern", "FILE_BLANK", 0)]
    if meta:
        piece = self.on_piece or "Card"
        for i, p in enumerate(meta["panels"]):
            if p["piece"] == piece and p["kind"] != "tab":
                label = p["label"].split(": ", 1)[-1]
                if piece == "Card" and ": " in p["label"]:
                    label = p["label"]  # a box layer's faces, cut in the card
                items.append((p["name"], label[:1].upper() + label[1:], "", "MESH_PLANE",
                              i + 1))
    _face_items = items
    return _face_items


def _face_get(self):
    for it in face_items(self, bpy.context):
        if it[0] == (self.face or "WHOLE"):
            return it[4]
    return 0


def _face_set(self, v):
    for it in face_items(self, bpy.context):
        if it[4] == v:
            self.face = "" if it[0] == "WHOLE" else it[0]
            break
    live.schedule(bpy.context.scene)


class PopupOpening(bpy.types.PropertyGroup):
    label: StringProperty(name="Name", default="Opening")
    on_uid: IntProperty()  # older files: the mechanism (0 = card)
    on_piece: StringProperty(description="The piece the opening is cut in")
    on: EnumProperty(name="Cut In", items=on_items, get=_on_get, set=_on_set,
                     description="The piece the opening is cut in")
    face: StringProperty(description="The face (panel) the opening is placed on")
    face_pick: EnumProperty(name="Face", items=face_items, get=_face_get, set=_face_set,
                            description="Place it on one face of the piece: X across "
                            "the face from its centre, Y up from its bottom edge, and "
                            "kept inside the face so it never cuts through a fold (unless "
                            "Cut Across Folds is on)")
    across: BoolProperty(name="Cut Across Folds", description="An opening on one face "
                         "carries on across its folds onto the faces next to it (a gate "
                         "through a tower's corner, an arch across a crease), instead of "
                         "stopping at them. It still stops at the piece's edges",
                         default=False, update=_opening_changed)
    turn: FloatProperty(name="Turn", subtype="ANGLE", default=0.0, min=-math.pi * 2,
                        max=math.pi * 2, update=_opening_changed,
                        description="Turns the opening about its centre")
    cut: EnumProperty(name="Cut", items=[
        ("HOLE", "Hole", "Cut right out: a window or an open doorway"),
        ("DOOR", "Door Flap", "Cut on every side but one, which is creased as a hinge: "
         "the door swings open as the card opens (on the card, V-folds, box folds and "
         "box layers)")], update=_opening_changed)
    hinge: EnumProperty(name="Hinge", items=[
        ("LEFT", "Left", "Hinged down its left side"),
        ("RIGHT", "Right", "Hinged down its right side"),
        ("BOTTOM", "Bottom", "Hinged along its bottom: it folds down like a drawbridge (on "
         "a box's front, a door hinged on the floor fold stays flat on the floor)"),
        ("TOP", "Top", "Hinged along its top, like a cat flap (rectangles)")],
        default="LEFT", update=_opening_changed)
    door_open: FloatProperty(name="Opens To", default=60.0, min=0.0, max=170.0,
                             update=_opening_changed,
                             description="How far the door swings out when the card is fully "
                             "open (degrees); it closes flat as the card shuts")
    shape: EnumProperty(name="Shape", items=[
        ("RECT", "Rectangle", "Window or plain doorway"),
        ("ARCH", "Arch", "Round-topped doorway or window"),
        ("OVAL", "Oval", "Round or oval window"),
        ("TRI", "Triangle", "A triangle, point up (Turn to point it another way)"),
        ("WINDOW", "Window Panes", "Four panes, two by two, with a bar between"),
        ("CORNER", "Round Corner", "An inverse arch: its top right corner less a quarter "
         "ellipse. Put that corner on a corner of the paper to round it off (it runs off "
         "the paper's edges, but not across a fold; Turn for the other corners)")],
        update=_opening_changed)
    x: FloatProperty(name="X (Across Page)", description="Where its centre is, across the "
                     "page from the centre fold (mm; the left page is negative)", default=0.0,
                     soft_min=-300.0, soft_max=300.0, update=_opening_changed)
    y: FloatProperty(name="Y (Up Page)", description="Where its bottom edge is, up the "
                     "page from the bottom edge (mm)", default=20.0, soft_min=0.0, soft_max=300.0,
                     update=_opening_changed)
    width: FloatProperty(name="Width", default=30.0, min=1.0, soft_max=300.0,
                         update=_opening_changed)
    height: FloatProperty(name="Height", default=40.0, min=1.0, soft_max=300.0,
                          update=_opening_changed)
    through: EnumProperty(name="Through", items=[
        ("NONE", "This Piece", "Cut in this piece only"),
        ("BEHIND", "Everything Behind", "Also cut in every frame behind it and the "
         "background, lined up as seen from the front when the stage is fully open"),
        ("NEXT", "Next Stage", "On a background page: also cut in the neighbouring "
         "stage's page glued back to back with it (a doorway between stages)")],
        update=_opening_changed)


class PopupStageRef(bpy.types.PropertyGroup):
    scene: PointerProperty(type=bpy.types.Scene)


def _carousel_changed(self, context):
    from . import carousel
    carousel.schedule_sync(self.id_data)


def _look(self, context):
    from . import scene_setup
    sc = self.id_data
    scene_setup.render_look(scene_setup.popup_scenes(sc), self.render_look)


def _clean(self, context):
    from . import scene_setup
    sc = self.id_data
    scene_setup.clean_render(scene_setup.popup_scenes(sc), self.clean_render)


def _ceiling_style(self, context):
    # each style's natural starting slope
    self.ceiling_slope = {"HANG": 30.0, "PEAK": -10.0}.get(self.ceiling, self.ceiling_slope)
    _changed(self, context)


def _floor_style(self, context):
    self.floor_slope = {"HANG": 30.0, "PEAK": -10.0}.get(self.floor, self.floor_slope)
    _changed(self, context)


class PopupSettings(bpy.types.PropertyGroup):
    size: EnumProperty(name="Card", items=SIZES, default="A5", update=_changed)
    page_depth: FloatProperty(name="Page Width", description="Spine to page edge (mm)",
                              default=148.5, min=20.0, soft_max=400.0, update=_changed)
    spine_length: FloatProperty(name="Spine Length", default=210.0, min=20.0,
                                soft_max=400.0, update=_changed)
    ink_in_front: BoolProperty(
        name="Whole Strokes While Drawing", description="Draw Anywhere: show the strokes "
        "in front of the card while you draw. A Grease Pencil stroke is a row of little "
        "pictures that face you, so on paper seen at a slant the paper cuts through "
        "them (the stepped, shadowed look); in front, they show whole, and also "
        "through anything standing before them. Either way they go flat onto the "
        "paper when you're done", default=True, update=_ink_in_front_changed)
    opens_to: FloatProperty(
        name="Opens To", description="How far the card opens (degrees). 180: flat on the "
        "table. Less, for a card that stands part open (90 or 120, say): everything is "
        "worked out to be fully open at this angle, and frames, floors and ceilings can "
        "go straight in the card, pulling flat as it gets there (floors and ceilings "
        "need under 150)", default=180.0, min=30.0, max=180.0, step=500, precision=0,
        update=_opens_to_changed)
    hold: EnumProperty(name="Opens", description="How the card opens: like a picture "
                       "book, both pages turning out from the spine, or one page flat on "
                       "the table while the other turns over", items=[
                           ("RIGHT", "Right Page Flat", "The right page lies on the table; "
                            "the left turns over to the left"),
                           ("LEFT", "Left Page Flat", "The left page lies on the table; "
                            "the right turns over to the right"),
                           ("SYM", "Picture Book", "Both pages open out symmetrically "
                            "from the spine")],
                       default="SYM", update=_changed)
    paper: EnumProperty(name="Piece Paper", items=[(k, v[1], "") for k, v in PAPERS.items()],
                        description="Sheet size for the loose pieces", update=_changed)
    mm_per_unit: FloatProperty(name="mm per Unit", description="Millimetres of paper per "
                               "Blender unit (10 = 1 unit is 1 cm)", default=10.0,
                               min=0.01, soft_max=1000.0, update=_changed)
    mechs: CollectionProperty(type=PopupMech)
    active: IntProperty(name="Mechanism", update=_redraw)
    align_scope: EnumProperty(name="Align", default="FOLD", items=[
        ("FOLD", "Along Fold", "Line up mechanisms that share a fold, along that fold "
         "(each fold's own mechanisms on their own)", "SNAP_MIDPOINT", 0),
        ("CARD", "Whole Card", "Line up across the whole card: up and down the spine, and "
         "flaps across their pages", "FILE_IMAGE", 1)])
    align_to: EnumProperty(name="Relative To", default="HOST", items=[
        ("ACTIVE", "Active", "The active mechanism stays put; the others line up with it",
         "PIVOT_ACTIVE", 0),
        ("SELECTION", "Selection", "The span of everything selected", "PIVOT_BOUNDBOX", 1),
        ("HOST", "Fold / Card", "The ends of the fold they stand on (Along Fold), or the "
         "card's edges and spine (Whole Card)", "SNAP_EDGE", 2)])
    plan_view: BoolProperty(name="Plan View", default=False,
                            update=lambda s, c: _plan(s, c, "switched"),
                            description="Look straight into the card part open, everything "
                            "squashed flat along the view and see-through, each mechanism its "
                            "own colour: overlaps show as darker patches. Viewport only; "
                            "turning it off puts your view back")
    plan_angle: FloatProperty(name="Open", default=60.0, min=1.0, max=180.0,
                              update=lambda s, c: _plan(s, c, "changed"),
                              description="How far open to look at it (degrees)")
    plan_use_open: BoolProperty(name="Follow Open", default=False,
                                update=lambda s, c: _plan(s, c, "changed"),
                                description="Use the card's own Open slider (and turn with "
                                "it) instead of a fixed angle")
    plan_colour: EnumProperty(name="Colours", default="MECH",
                              update=lambda s, c: _plan(s, c, "changed"), items=[
                                  ("MECH", "Mechanism", "Each mechanism its own colour"),
                                  ("PANEL", "Panel", "Each panel its own colour")])
    plan_depth: FloatProperty(name="Depth", default=0.02, min=0.0, max=1.0, precision=3,
                              update=lambda s, c: _plan(s, c, "changed"),
                              description="How much depth is kept (0 completely flat, 1 "
                              "not squashed)")
    plan_clashes: BoolProperty(name="Show Clashes", default=True,
                               update=lambda s, c: _plan(s, c, "changed"),
                               description="Draw bright lines where two pieces of paper pass "
                               "through each other at this opening, and list them")
    plan_alpha: FloatProperty(name="See-through", default=0.5, min=0.05, max=1.0,
                              update=lambda s, c: _plan(s, c, "changed"),
                              description="X-ray opacity: lower shows overlaps more plainly")
    highlight: BoolProperty(name="Highlight Selected", default=True, update=_redraw,
                            description="Tint the panels of the mechanism selected in the "
                            "list, on the folded card and the layout (viewport only, never "
                            "rendered; off while painting)")
    live: BoolProperty(name="Live Rebuild", description="Rebuild the card as you change "
                       "settings", default=True)
    rig: PointerProperty(type=bpy.types.Object, name="Rig")
    card: PointerProperty(type=bpy.types.Object, name="Card")
    layout: PointerProperty(type=bpy.types.Object, name="Layout")
    warnings: StringProperty()
    status: StringProperty()
    edited: BoolProperty(description="The card mesh has been edited by hand")
    sketch_panel: EnumProperty(name="Panel", items=lambda s, c: live.panel_items(c.scene))
    colour_history: PointerProperty(type=bpy.types.Palette, name="Colour History",
                                    description="Colours you've painted the card with, "
                                    "newest first")
    material_part: EnumProperty(name="Part", description="The part to give its own "
                                "material", items=lambda s, c: live.panel_items(c.scene))
    material_whole: BoolProperty(name="Whole Mechanism", default=True,
                                 description="Give the picked part's whole mechanism "
                                 "(both halves of a V-fold, every wall of a cube) one "
                                 "material; off: just the picked part")
    part_materials: CollectionProperty(type=PopupPartMaterial)
    part_material_index: IntProperty(default=0)
    # export ------------------------------------------------------------
    export_content: EnumProperty(name="Content", items=[
        ("PRINT", "Print", "Artwork, tabs, glue guides and all lines"),
        ("ART_CUT", "Art + Cut Lines", "Artwork outlined by cut lines only: no fold lines "
         "or guides over the art; file name ends _art"),
        ("CUT", "Cut Lines Only", "Only the lines to cut (cutting machine cut layer)"),
        ("CREASE", "Crease Lines Only", "Only the folds (cutting machine score layer)"),
        ("LINES", "Cut + Crease", "All lines in one file, creases red so they import as "
         "their own colour layer; no artwork")],
        description="What goes in the SVG. For a Cricut, export Cut and Crease as "
        "separate files and set them to Cut and Score in Design Space")
    line_style: EnumProperty(name="Lines", items=[
        ("DEFAULT", "Default", "Black cuts, red mountain folds, blue valley folds"),
        ("CUSTOM", "Custom Colour", "All lines in one colour and opacity, e.g. white "
         "over dark art or soft black over light art"),
        ("NONE", "No Lines", "Print the art only (lines stay in the file as hidden "
         "layers)")], default="DEFAULT")
    line_color: FloatVectorProperty(name="Line Colour", subtype="COLOR", size=3, min=0.0,
                                    max=1.0, default=(0.0, 0.0, 0.0))
    line_opacity: FloatProperty(name="Line Opacity", default=0.35, min=0.0, max=1.0,
                                subtype="FACTOR")
    line_width: FloatProperty(name="Line Width", description="Stroke width (mm)",
                              default=0.3, min=0.05, max=2.0)
    dashed_folds: BoolProperty(name="Dashed Folds", default=True,
                               description="Dash fold lines. Turn off for cutting "
                               "machines, which score a dashed line as many short "
                               "pieces")
    tab_fill: BoolProperty(name="Colour Tabs", default=False,
                           description="Fill plain glue tabs with a colour. Off: tabs stay "
                           "paper white, outlined by their cut lines")
    tab_color: FloatVectorProperty(name="Tab Colour", subtype="COLOR", size=3, min=0.0,
                                   max=1.0, default=(0.85, 0.83, 0.78))
    bleed: FloatProperty(name="Bleed", default=0.0, min=0.0, max=3.0, precision=2,
                         description="Millimetres of art printed past each piece's "
                         "outline, so slightly-off cuts don't show white (0 = off)")
    export_glue_lines: BoolProperty(
        name="Glue Areas", default=False,
        description="Crease and Cut + Crease files: also outline where each tab glues, in "
        "blue on its own layer (set it to Draw with a pen, or a light Score, on a cutting "
        "machine)")
    export_art: BoolProperty(name="Artwork", default=True)
    export_sketch: BoolProperty(name="Sketches", default=True)
    export_guides: BoolProperty(name="Glue Guides", default=True)
    export_labels: BoolProperty(name="Labels", default=True)
    true_colours: BoolProperty(name="True Colours While Painting", default=True,
                               description="In Texture Paint, show the paper unlit with the "
                               "Standard view transform, so the colours you see and pick up "
                               "with the eyedropper are the ones in the art (and in print). "
                               "Your view settings come back when you leave Texture Paint")
    # the background itself folding in: set by a few numbers ---------------
    ceiling: EnumProperty(
        name="Ceiling", update=_ceiling_style, items=[
            ("NONE", "None", "The background stays flat"),
            ("HANG", "Hanging", "Two creases rising from the spine to the top edge: the "
             "top of the background folds in over the stage and hangs down in a V"),
            ("PEAK", "Peaked Roof", "The top is cut apart at the spine and joined again by "
             "a glue tab: it folds in over the stage as a peaked roof")])
    ceiling_drop: FloatProperty(name="Drop at Spine", default=40.0, min=2.0, soft_max=150.0,
                                precision=1, update=_changed,
                                description="How far below the top edge the creases meet "
                                "the spine, in mm")
    ceiling_slope: FloatProperty(name="Crease Slope", default=30.0, min=-40.0, max=80.0,
                                 precision=1, update=_changed,
                                 description="Degrees the creases climb (+) or fall (-) going "
                                 "out from the spine. A peaked roof's eaves want about -10")
    ceiling_lift: FloatProperty(name="Ridge Lift", default=0.0, min=0.0, max=40.0,
                                precision=1, update=_changed,
                                description="0: the join tab is set so the roof's ridge runs "
                                "level into the stage when it is fully open. More lifts the "
                                "ridge's front (tipping it down past level would tear)")
    floor: EnumProperty(
        name="Floor", update=_floor_style, items=[
            ("NONE", "None", "The background stays flat"),
            ("HANG", "V Floor", "Two creases falling from the spine to the bottom edge: the "
             "bottom of the background folds in as a floor, rising to a V at the centre"),
            ("PEAK", "Valley Floor", "The Peaked Roof upside down: the bottom is cut apart "
             "at the spine and joined again by a glue tab, so the floor dips to a valley")])
    floor_rise: FloatProperty(name="Rise at Spine", default=40.0, min=2.0, soft_max=150.0,
                              precision=1, update=_changed,
                              description="How far above the bottom edge the creases meet "
                              "the spine, in mm")
    floor_slope: FloatProperty(name="Crease Slope", default=30.0, min=-40.0, max=80.0,
                               precision=1, update=_changed,
                               description="Degrees the creases fall (+) or climb (-) going "
                               "out from the spine. A valley floor's edges want about -10")
    floor_dip: FloatProperty(name="Valley Dip", default=0.0, min=0.0, max=40.0,
                             precision=1, update=_changed,
                             description="0: the join tab is set so the floor's valley runs "
                             "level into the stage when it is fully open. More dips the "
                             "valley's front (tipping it up past level would tear)")
    images: CollectionProperty(type=PopupImage,
                               description="Images placed on pieces, front or back")
    active_image: IntProperty(name="Image")
    layout_in_render: BoolProperty(
        name="Print Layout in Renders", default=False,
        update=lambda self, ctx: _layout_render(self, ctx),
        description="Show the flat print layout (the pieces laid out on their sheets) in "
        "renders as well as the folded card; off, renders show only the card (a carousel: "
        "every stage)")
    render_look: EnumProperty(name="Render Look", update=lambda self, ctx: _look(self, ctx),
                              items=[("CLEAN", "Clean", "Even white light, no sun"),
                                     ("SHOWCASE", "Showcase", "White light and the sun's "
                                      "shadows, 64 render samples"),
                                     ("DAWN", "Dawn", "Blender's sunrise light (warm sun, "
                                      "blue sky) and the sun's shadows, 64 render samples"),
                                     ("OWN", "Your Own", "Your own world and lights"),
                                     ("STUDIO", "Studio", "A photo studio's light (Blender's "
                                      "studio HDRI) and the sun's shadows, 64 render samples: "
                                      "real reflections, so metallic and glossy parts shine")],
                              description="How finished renders are lit (painting, baking and "
                              "printing never use the lighting)")
    clean_render: BoolProperty(name="Clean White Renders", default=True,
                               update=lambda self, ctx: _clean(self, ctx),
                               description="Renders lit evenly in white light, without the "
                               "viewport's sun and shadows (painting and printing never use "
                               "the lighting)")
    card_lines: CollectionProperty(type=PopupLine,
                                   description="Extra creases and cuts in the card itself")
    active_card_line: IntProperty(name="Card Line")
    lines_on: EnumProperty(name="On", items=[
        ("MECH", "Selected Mechanism", "Creases and cuts on the mechanism selected in the "
         "list (V-folds, box folds, box layers, roofs)"),
        ("CARD", "Card", "Creases and cuts in the card itself: the background folding in, "
         "your own lines")], default="MECH")
    auto_holes: BoolProperty(name="Cut Automatically", default=False,
                             description="Cut whatever is painted see-through (Erase) out of "
                             "the paper by itself, each time painting stops and before every "
                             "export. Off: only when you press Cut Painted Holes")
    export_reverse: BoolProperty(name="Reverse Sides", default=True,
                                 description="For pieces with tabs glued to their back, a "
                                 "mirrored sheet of glue markers to print on the other side")
    export_layout: BoolProperty(name="Assembly Page", default=True,
                                description="A page showing where each part glues on the card, "
                                "with a parts list")
    # paper --------------------------------------------------------------
    paper_thickness: FloatProperty(name="Paper Thickness", default=0.3, min=0.05, max=3.0,
                                   precision=2, update=_changed,
                                   description="Card thickness in mm (0.3 is typical card "
                                   "stock). Used to keep the closed card from crushing its "
                                   "mechanisms, and for Solid Paper")
    keep_open: BoolProperty(name="Stop at Paper Thickness", default=True, update=_changed,
                            description="Closed (Open = 0) stops where the pages meet the "
                            "folded mechanisms, instead of squashing everything flat "
                            "through itself. Off: closed is exactly 0 degrees")
    solid_paper: BoolProperty(name="Solid Paper", default=True, update=_changed,
                              description="Give the paper real thickness in the viewport and "
                              "renders (Solidify, behind the printed side)")
    anim_frames: IntProperty(name="Frames", description="(old) Frames to open",
                             default=48, min=2)
    anim_to: FloatProperty(name="Open To", description="How far the movement test opens "
                           "the card (degrees)", default=180.0, min=1.0, max=180.0)
    anim_to_carousel: FloatProperty(name="Open To", description="How far the movement test "
                                    "opens the carousel (degrees)", default=360.0, min=1.0,
                                    max=360.0)
    anim_turn: EnumProperty(name="Page Turn", default="NONE", items=[
        ("NONE", "Off", "Shuts the way it opened (as the card's Opens says)"),
        ("LEFT", "Turn to the Left", "Starts shut with the right page on the table, opens, "
         "and shuts with the left page on the table"),
        ("RIGHT", "Turn to the Right", "Starts shut with the left page on the table, opens, "
         "and shuts with the right page on the table")],
        description="Turn through the card like a page in a book (press Open and Close to "
                    "key it)")
    anim_open: FloatProperty(name="Opening", description="Seconds to open", default=2.0,
                             min=0.05, soft_max=20.0, unit="TIME_ABSOLUTE")
    anim_hold: FloatProperty(name="Hold Open", description="Seconds it stays open before "
                             "closing", default=1.0, min=0.0, soft_max=20.0,
                             unit="TIME_ABSOLUTE")
    anim_close: FloatProperty(name="Closing", description="Seconds to close", default=2.0,
                              min=0.05, soft_max=20.0, unit="TIME_ABSOLUTE")
    # carousel ---------------------------------------------------------------
    suffix: StringProperty(description="Added to this scene's data names (stages)")
    stage_master: PointerProperty(type=bpy.types.Scene, name="Carousel",
                                  description="The carousel this stage belongs to")
    stage_index: IntProperty()
    is_carousel: BoolProperty(description="This scene shows a carousel of stages")
    stage_count: IntProperty(name="Stages", description="Stages round the carousel; each "
                             "opens to 360 / Stages degrees", default=5, min=2, max=9,
                             update=_carousel_changed)
    join: EnumProperty(name="Joins", items=[
        ("GLUED", "Glued", "Each stage is its own folded card; neighbouring pages are glued "
         "back to back"),
        ("SHARED", "Shared Page", "Neighbouring stages share one sheet, printed on both "
         "sides")], update=_carousel_changed,
        description="How each stage's page joins the next stage's")
    stages: CollectionProperty(type=PopupStageRef)
    openings: CollectionProperty(type=PopupOpening)
    active_opening: IntProperty()
    carousel_ctrl: PointerProperty(type=bpy.types.Object)

    def card_dict(self):
        from .core.model import CARD_PRESETS
        master = self.stage_master
        lines = [dict(kind=ln.kind, mirror=ln.mirror, pts=ln.points())
                 for ln in self.card_lines]
        if master is not None and master != self.id_data:
            d = master.popup.card_dict()
            d.update(hold="SYM", tmax=360.0 / master.popup.stage_count,
                     piece_sheet=PAPERS[self.paper][0])
            d["lines"] = self.shape_lines(d["W"], d["H"], d["tmax"]) + lines
            d["doors"] = self.doors()
            return d
        if self.size == "CUSTOM":
            W, H = self.page_depth, self.spine_length
            sheet = (2 * W, H)
        else:
            W, H, sheet, _, _ = CARD_PRESETS[self.size]
        tmax = self.opens_to
        return dict(W=W, H=H, hold=self.hold, sheet=sheet, tmax=tmax,
                    piece_sheet=PAPERS[self.paper][0],
                    thickness=self.paper_thickness if self.solid_paper else 0.0,
                    lines=self.shape_lines(W, H, tmax) + lines, doors=self.doors())

    @property
    def open_max(self):
        """How far this card (or carousel stage) opens, in degrees."""
        master = self.stage_master
        if master is not None and master != self.id_data:
            return 360.0 / master.popup.stage_count
        return self.opens_to

    @property
    def part_open(self):
        """Fully open short of flat (a carousel stage, or Opens To under 180):
        frames, floors and ceilings can go straight in the card."""
        return self.open_max < 179.5

    def doors(self):
        from .core.openings import opening_dict
        return [opening_dict(o, i) for i, o in enumerate(self.openings)
                if o.cut == "DOOR" and o.shape in ("RECT", "ARCH", "OVAL")]

    def shape_lines(self, W, H, tmax):
        """The creases (and cut) the Ceiling and Floor settings make."""
        return card_shape_lines(W, H, tmax, self.ceiling, self.ceiling_drop,
                                self.ceiling_slope, self.ceiling_lift,
                                self.floor, self.floor_rise, self.floor_slope, self.floor_dip)


def card_shape_lines(W, H, tmax, ceiling="NONE", drop=40.0, slope=30.0, lift=0.0,
                     floor="NONE", rise=40.0, fslope=30.0, dip=0.0):
    """The lines the Ceiling and Floor settings make. A floor is its ceiling
    turned upside down (the card folds the same either way up)."""
    if floor is True:
        floor = "HANG"
    elif floor is False:
        floor = "NONE"
    L = 2.0 * max(W, H) + 20.0

    def shape(style, d, sl, tl, flip):
        if style == "NONE":
            return []
        y0 = max(1.0, min(H - 1.0, H - d))
        ang = 90.0 - sl  # from straight up the spine, out over the left page

        def ray(kind, a):
            a = math.radians(a)
            return [(0.0, y0), (-L * math.sin(a), y0 + L * math.cos(a))]

        out = [("CREASE", True, ray("CREASE", ang))]
        if style == "PEAK":
            # the join tab that runs the ridge level at the stage's full
            # opening (fitted to the solved shape: within a degree or two)
            psi = ang - 1.0 - 0.5 * min(tmax, 180.0) - 0.15 * max(0.0, ang - 100.0)
            psi = max(3.0, min(ang - 3.0, psi - max(0.0, tl)))
            out.append(("JOIN", True, ray("JOIN", psi)))
            out.append(("CUT", False, [(0.0, y0), (0.0, H + 5.0)]))
        res = []
        for kind, mir, pts in out:
            if flip:
                pts = [(x, H - y) for x, y in pts]
            res.append(dict(kind=kind, mirror=mir, pts=pts))
        return res

    return shape(ceiling, drop, slope, lift, False) + shape(floor, rise, fslope, dip, True)


classes = (PopupImage, PopupBiteStep, PopupLine, PopupMech, PopupOpening, PopupStageRef, PopupPartMaterial,
           PopupSettings)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.popup = PointerProperty(type=PopupSettings)


def unregister():
    del bpy.types.Scene.popup
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
