"""v0.99.11: Tab Side for angled box folds: outside tabs carry on past the
glue lines, flat on the pages, printed side up, and carry the page's art."""
# families: tabs, box
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro.build import tab_art, tab_back_art  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
st = bpy.context.scene.popup
st.live = False


def model():
    return Model(st.card_dict(), [m.to_dict() for m in st.mechs])


def centre(poly):
    return (sum(x for x, y in poly) / len(poly), sum(y for x, y in poly) / len(poly))


for creases in ("ONE", "THREE"):
    for angle in (20.0, -15.0):
        st.mechs.clear()
        assert bpy.ops.popup.add(kind="BOX", variant="ANGLED") == {"FINISHED"}
        b = st.mechs[-1]
        b.fan_creases, b.fan_angle = creases, angle
        M_in = model()
        b.tab_side = "OUT"
        M = model()
        assert not M.warnings, (creases, angle, M.warnings)
        base = f"Box{b.uid}"
        tabs = {f"{base}.TabA", f"{base}.TabB"}
        assert tabs <= set(tab_art(M)) and not tabs & set(tab_back_art(M))
        assert tabs <= set(tab_back_art(M_in))
        strips = {"TabA": "AC", "TabB": "CB"}
        for tab, strip in strips.items():
            P, S = M.panels[f"{base}.{tab}"], M.panels[f"{base}.{strip}"]
            Pi = M_in.panels[f"{base}.{tab}"]
            pg = M.panels[P.parent]
            # the tab's edge on the strip's glue line stays on it
            glue = [q for q in P.polys[0]
                    if any((Vector(q) - Vector(r)).length < 0.01 for r in S.polys[0])]
            assert len(glue) == 2, (creases, angle, tab, P.polys, S.polys)
            for t in (30.0, 100.0, 180.0):
                for q in glue:
                    on_tab = P.asm(t) @ Vector((q[0], q[1], 0.0))
                    on_strip = S.asm(t) @ Vector((q[0], q[1], 0.0))
                    assert (on_tab - on_strip).length < 1.0, (creases, angle, tab, t)
                # out: further from the fold than folded in
                off = []
                for Q in (P, Pi):
                    c = centre(Q.polys[0])
                    off.append(abs((pg.asm(t).inverted() @ Q.asm(t)
                                    @ Vector((c[0], c[1], 0.0))).x))
                assert off[0] > off[1] + 5.0, (creases, angle, tab, t, off)
print("angled box fold tabs outside: on the glue lines, away from the fold, carrying art")

addon.unregister()
print("V9911 TABS OK")
