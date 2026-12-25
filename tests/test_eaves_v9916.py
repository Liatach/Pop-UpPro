"""v0.99.16: Overhang on a tube's pointed roof: eaves along its two sides,
running on down past the walls in the slopes' planes."""
# families: tubes, roofs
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


for width, ridge in ((30.0, 0.0), (40.0, 30.0)):
    st.mechs.clear()
    assert bpy.ops.popup.add(kind="TUBE") == {"FINISHED"}
    m = st.mechs[0]
    m.x, m.front, m.back, m.height = 30.0, width, width, 30.0
    m.roof, m.ridge = "POINTED", ridge
    plain = model()
    m.eave = 8.0
    M = model()
    assert not M.warnings, M.warnings
    eaves = [n for n in M.order if "Eaves" in n]
    assert len(eaves) == 2 and len(M.order) == len(plain.order) + 2, eaves
    for t in (179.0, 120.0, 60.0, 2.0):
        assert not through(M, eaves, t), (t, through(M, eaves, t))
        for n in eaves:
            P = M.panels[n]
            slope = M.panels[P.parent]
            # lies on its slope, and reaches 8 mm past its foot
            for poly in P.polys:
                for q in poly:
                    v = Vector((*q, 0.0))
                    assert (P.asm(t) @ v - slope.asm(t) @ v).length < 0.5, (n, t)
            far = max(abs(x) for poly in P.polys for x, y in poly)
            foot = max(abs(x) for poly in slope.polys for x, y in poly)
            assert abs(far - foot - 8.0) < 0.01, (n, far, foot)
    print(f"tube eaves (ridge {ridge:g}): on the slopes, 8 mm past, through nothing")

m.eave = 40.0
assert any("eave deeper" in w for w in model().warnings), model().warnings

addon.unregister()
print("V9916 EAVES OK")
