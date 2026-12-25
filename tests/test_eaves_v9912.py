"""v0.99.12: Overhang on a tower's pointed roof: eaves stuck over the roof's
V-folds, cut square where the two meet so neither passes through the other."""
# families: towers, roofs
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.clashes import tri_tri  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
st = bpy.context.scene.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def tris(P, t):
    A = P.asm(t)
    out = []
    for poly in P.polys:
        v = [A @ Vector((x, y, 0.0)) for x, y in poly]
        out += [(v[0], v[i], v[i + 1]) for i in range(1, len(v) - 1)]
    return out


def through(M, names, t):
    """Pairs where one of names passes (more than a graze) through a panel."""
    T = {n: tris(M.panels[n], t) for n in M.order}
    bad = []
    for a in names:
        for b in M.order:
            if a == b:
                continue
            for x in T[a]:
                for y in T[b]:
                    s = tri_tri(x, y, 0.6)
                    if s and (s[0] - s[1]).length > 1.5:
                        bad.append((a, b))
    return sorted(set(bad))


for eave in (5.0, 12.0):
    st.mechs.clear()
    assert bpy.ops.popup.add(kind="TUBE", variant="CASTLE") == {"FINISHED"}
    plain = model()
    for m in st.mechs[1:]:
        m.eave = eave
    M = model()
    assert not M.warnings, M.warnings
    eaves = [n for n in M.order if n.startswith("Ledge")]
    assert len(eaves) == 16 and len(M.order) == len(plain.order) + 16, eaves
    for t in (179.0, 150.0, 90.0, 30.0, 2.0):
        assert not through(M, eaves, t), (eave, t, through(M, eaves, t)[:4])
    # each reaches the overhang past its roof half's glue edge
    for n in eaves:
        host = M.panels[M.panels[n].parent]
        far = max((Vector(q) - Vector(r)).length for q in M.panels[n].polys[0]
                  for r in host.polys[0])
        assert far > eave - 0.1, (n, far)
print("pointed tower roofs overhang, and nothing passes through them")

st.mechs.clear()
assert bpy.ops.popup.add(kind="CUBE") == {"FINISHED"}
c = st.mechs[-1]
c.roof, c.eave = "POINTED", 5.0
M = model()
assert any("can't overhang" in w for w in M.warnings), M.warnings
assert not [n for n in M.order if n.startswith("Ledge")]
print("a cube's pointed roof says it can't overhang")

addon.unregister()
print("V9912 EAVES OK")
