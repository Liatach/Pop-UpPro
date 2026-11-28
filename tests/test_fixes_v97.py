"""v0.97 fixes: a V-fold added to another piece stands clear of the card; a
V-fold made an M-fold is sized and angled to stand; an angled box fold's
three-crease middle keeps a little bend in its centre crease."""
# families: placement, vfold, box
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False


def add(kind, **kw):
    assert bpy.ops.popup.add(kind=kind, **kw) == {"FINISHED"}, (kind, kw)
    return st.mechs[-1]


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def reset():
    st.mechs.clear()
    st["pop_next_uid"] = 1


def new_warns(before):
    bpy.ops.popup.build()
    return [w for w in st.warnings.split("\n") if w and w not in before]


# ---- a V-fold added to another piece doesn't poke through the card
for kind in ("CUBE", "TUBE", "BOX", "STANDUP", "VFOLD", "PLATFORM"):
    reset()
    h = add(kind)
    bpy.ops.popup.build()
    w0 = st.warnings.split("\n")
    v = add("VFOLD", host=h.uid)
    w = new_warns(w0)
    assert not w, (kind, w)
print("a V-fold on a cube, tube, box, stand-up, V-fold or platform stands clear")

# ---- a V-fold made an M-fold after its settings changed
for kw in (dict(glue=15.0, height=15.0), dict(symmetric=False, alpha_r=60.0),
           dict(alpha_l=50.0), dict(glue=20.0), dict(label="Bird", alpha_l=50.0)):
    reset()
    v = add("VFOLD")
    for k, val in kw.items():
        setattr(v, k, val)
    bpy.ops.popup.build()
    v.shape = "M"
    w = new_warns([])
    assert not w, (kw, w)
    assert v.m_inner <= 0.9 * v.glue + 1e-6 and v.m_outer_h <= 0.9 * v.height + 1e-6, kw
for kind in ("CUBE", "VFOLD", "BOX"):
    reset()
    h = add(kind)
    bpy.ops.popup.build()
    w0 = st.warnings.split("\n")
    v = add("VFOLD", host=h.uid)
    v.shape = "M"
    w = new_warns(w0)
    assert not w, (kind, w)
print("M-folds from changed V-folds, and on other pieces, stand")

# ---- angled box fold, three creases: the middle's centre crease stays bent
reset()
b = add("BOX", variant="ANGLED")
b.y, b.fan_creases = 135.0, "THREE"
M = model()
assert not M.warnings, M.warnings
mid = [n for n in M.panels if n.endswith(".MidL") or n.endswith(".MidR")]
assert len(mid) == 2


def bend(t):
    a, b_ = (M.panels[n].asm(t).to_3x3() @ Vector((0, 0, 1)) for n in mid)
    return math.degrees(a.angle(b_))


prev = None
for t in range(180, 40, -5):
    d = bend(float(t))
    if t <= 160:
        assert d > 15.0, (t, d)  # (not a flat shelf)
    if prev is not None:
        assert abs(d - prev) < 12.0, (t, d, prev)  # (no jumps)
    prev = d
assert bend(175.0) > 2.0 and bend(180.0) < 1.0
print("the three-crease middle keeps a bend in its centre crease")

# ---- files from before: a disc on a box with both pairs went on both
from popup_pro.props import sync_folds  # noqa: E402
reset()
old, new = add("BOX"), add("BOX")
for b in (old, new):
    b.tri45, b.tri_disc = "BOTH", "FRONT"
del old["tri_disc_b"]  # (as an older file has it: never set)
sync_folds(sc)
assert old.tri_disc_b == "FRONT" and new.tri_disc_b == "NONE", (old.tri_disc_b, new.tri_disc_b)
print("older files keep their bottom pair's disc")

addon.unregister()
print("V97 FIXES OK")
