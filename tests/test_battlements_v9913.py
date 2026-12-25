"""v0.99.13: Battlements along the top of a tube's straight walls: notches
cut between merlons, the walls' movement unchanged, towers' tops left whole."""
# families: tubes, towers
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.core.base import poly_area  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
st = bpy.context.scene.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def area(P):
    return sum(abs(poly_area(q)) for q in P.polys)


def top(P):
    return max(y for q in P.polys for x, y in q)


for variant, extra in (("", {}), ("CASTLE", {}), ("", {"strips": 2})):
    st.mechs.clear()
    kw = dict(variant=variant) if variant else {}
    assert bpy.ops.popup.add(kind="TUBE", **kw) == {"FINISHED"}
    t = st.mechs[0]
    for k, v in extra.items():
        setattr(t, k, v)
    plain = model()
    t.wall_crenels, t.wall_crenel_depth = True, 4.0
    M = model()
    assert M.warnings == plain.warnings, (variant, M.warnings)
    walls = [w[0] for w in M.tubes[t.uid]["walls"].values()]
    for n in walls:
        P, Q = M.panels[n], plain.panels[n]
        assert area(P) < area(Q) - 1.0, (variant, n, area(P), area(Q))
        assert abs(top(P) - top(Q)) < 1e-6, (variant, n)  # (merlons to full height)
        # something is cut down 4 mm, nothing further
        lows = {round(t.height - y, 2) for q in P.polys for x, y in q
                if t.height - 4.5 < y < t.height - 0.5}
        assert lows == {4.0}, (variant, n, lows)
        for when in (175.0, 60.0):  # (cut only: it moves as before)
            assert P.asm(when) == Q.asm(when), (variant, n)
    for n in (f"Tube{t.uid}.Close", f"Tube{t.uid}.Join"):
        if n in M.panels:
            assert top(M.panels[n]) <= t.height - 4.0, n
    # a tower's own walls, above the tube's, are as they were
    for n in M.order:
        if n not in walls and M.panels[n].kind == "panel":
            assert abs(area(M.panels[n]) - area(plain.panels[n])) < 1e-6, n
    print("battlements cut:", variant or "tube", extra)

# none under a roof; none on round walls
t.roof = "POINTED"
M = model()
assert any("under a roof" in w for w in M.warnings), M.warnings
st.mechs.clear()
assert bpy.ops.popup.add(kind="TUBE", variant="LOOP") == {"FINISHED"}
st.mechs[0].wall_crenels = True
M = model()
assert any("straight walls" in w for w in M.warnings), M.warnings
print("battlements refused under a roof and on round walls")

addon.unregister()
print("V9913 BATTLEMENTS OK")
