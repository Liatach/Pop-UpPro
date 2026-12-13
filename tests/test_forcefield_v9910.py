"""v0.99.10: Force Field: seven short tapered hexagonal tubes glued face to
face (honeycomb), the end tubes' outer faces tabbed to the pages; squashed
flat shut, a dome of hexagons open."""
# families: forcefield
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import export_svg  # noqa: E402
from popup_pro.core.base import T_MIN  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
assert bpy.ops.popup.add(kind="FORCEFIELD") == {"FINISHED"}
m = st.mechs[-1]


def model():
    return Model(st.card_dict(), [x.to_dict() for x in st.mechs])


M = model()
assert not M.warnings, M.warnings
u = m.uid
host = M.hosts[(0, "S")]
faces = [n for n in M.order if n.startswith(f"Hex{u}_") and ".F" in n]
assert len(faces) == 42
assert len([n for n in faces if M.panels[n].kind == "tab"]) == 12  # (a face per join)
assert all(f"Hex{u}_{f}.Seam" in M.panels for f in range(7))
pages = [n for n in M.order if ".T" in n and n.startswith(f"Hex{u}_")]
assert len(pages) == 2


def pts(name, t):
    p = M.panels[name]
    A = p.asm(t)
    return [A @ Vector((q[0], q[1], 0.0)) for poly in p.polys for q in poly]


# shut: squashed flat between the pages
S, l, r, Y, nl, nr = host.dirs(T_MIN)
for n in faces:
    for w in pts(n, T_MIN):
        assert abs((w - S).dot(nl)) < 1.0, (n, (w - S).dot(nl))
# glued faces lie on each other; the page tabs on the pages
for t in (179.0, 130.0, 90.0, 40.0):
    for n in faces:
        p = M.panels[n]
        if p.kind != "tab":
            continue
        B = M.panels[p.parent].asm(t).inverted()
        assert max(abs((B @ w).z) for w in pts(n, t)) < 0.5, (n, t)
    for n in pages:
        S, l, r, Y, nl, nr = host.dirs(t)
        for w in pts(n, t):
            assert min(abs((w - S).dot(nl)), abs((w - S).dot(nr))) < 0.5, (n, t)
# open: tubes standing, the hexagons regular-ish; more curve, a rounder dome
S, l, r, Y, nl, nr = host.dirs(179.0)


def rise(name):
    return max((w - S).dot(nl) for w in pts(name, 179.0))


lo = max(rise(n) for n in faces)
assert lo > 0.7 * m.ff_length, lo
cen = f"Hex{u}_{3}"
assert max(rise(f"{cen}.F{k}") for k in range(6)) > 0.7 * m.ff_length
m.ff_tab_side = "IN"
M = model()
assert not M.warnings, M.warnings
assert bpy.ops.popup.build() == {"FINISHED"}
d = tempfile.mkdtemp()
files = export_svg.export(sc, os.path.join(d, "f.svg"), **export_svg.settings_from(st))
assert len([f for f in files if f.endswith(".svg")]) >= 3
print("force field: honeycomb flat shut, a dome open")

# more rings: 19 and 37 tubes, still flat shut and glued
for rings, n in ((2, 19), (3, 37)):
    m.ff_rings = rings
    m.ff_width = 20.0
    M = model()
    assert not [w for w in M.warnings if "strain" in w or "pokes" in w], M.warnings
    assert len({n_.split(".")[0] for n_ in M.order if n_.startswith(f"Hex{u}_")}) == n
    names = [M.pieces[f"Hex{u}_{f}"].label for f in range(n)]
    assert len(set(names)) == n, names
print("force field: more rings")
