"""v1.4.0: pieces nested on the print sheets by their own shapes; the force
field's pulled tubes warn when squeezed out of shape."""
# families: export
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.core.layout import build_layout  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
st = bpy.context.scene.popup
st.live = False


def apart(a, b):
    """Whether two convex polygons don't overlap (a separating axis)."""
    for P in (a, b):
        for i in range(len(P)):
            n = (P[(i + 1) % len(P)][1] - P[i][1], P[i][0] - P[(i + 1) % len(P)][0])
            A = [n[0] * p[0] + n[1] * p[1] for p in a]
            B = [n[0] * p[0] + n[1] * p[1] for p in b]
            if max(A) <= min(B) + 1e-6 or max(B) <= min(A) + 1e-6:
                return True
    return False


for kind, kw, most in (("BOUQUET", {}, 1), ("FORCEFIELD", {}, 1),
                       ("FORCEFIELD", {"ff_rings": 2}, 2),
                       ("FORCEFIELD", {"ff_rings": 3}, 4),
                       ("FORCEFIELD", {"ff_rings": 3, "ff_taper": 0.05}, 4)):
    st.mechs.clear()
    bpy.ops.popup.add(kind=kind)
    m = st.mechs[-1]
    for k, v in kw.items():
        setattr(m, k, v)
    M = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
    squeezed = any("squeezed" in w for w in M.warnings)
    assert squeezed == (kw == {"ff_rings": 3}), (kind, kw, M.warnings)
    L = build_layout(M)
    assert len(L["sheets"]) - 1 <= most, (kind, kw, len(L["sheets"]) - 1)
    placed = {}
    for name, piece in M.pieces.items():
        if piece.is_card or not piece.panels:
            continue
        P, sheet = L["prints"][name], L["sheets"][L["on_sheet"][name]]
        polys = [[tuple((P @ Vector((*q, 0.0)))[:2]) for q in poly]
                 for n in piece.panels for poly in M.panels[n].polys if len(poly) > 2]
        for x, y in (v for poly in polys for v in poly):
            assert sheet.origin[0] <= x <= sheet.origin[0] + sheet.size[0], (name, x)
            assert sheet.origin[1] <= y <= sheet.origin[1] + sheet.size[1], (name, y)
        placed[name] = (sheet.index, polys)
    names = list(placed)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if placed[a][0] == placed[b][0]:
                assert all(apart(p, q) for p in placed[a][1] for q in placed[b][1]), (a, b)
    print(kind, kw, len(names), "pieces on", len(L["sheets"]) - 1, "sheet(s), none touching")

addon.unregister()
print("V1400 PACKING OK")
