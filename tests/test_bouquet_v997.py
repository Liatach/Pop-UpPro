"""v0.99.7: Lily Bouquet: seven cone flowers on a hexagon, glued petal tip
to petal tip back to back, two outer tips glued to the pages; squashed flat
shut, a dome open; one flat piece per flower with its glue tab."""
# families: bouquet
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
from popup_pro.core import lilysolve  # noqa: E402
from popup_pro.core.base import T_MIN  # noqa: E402
from popup_pro.core.model import Model  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False

# the hexagon: 7 flowers and 12 joins, each between opposite petals; bigger
pos, joins, pages = lilysolve.layout(1)
assert len(pos) == 7 and len(joins) == 12
assert all((ka + 3) % 6 == kb for _, ka, _, kb in joins)
assert [k for _, k, _ in pages] == [1, 4]
assert len(lilysolve.layout(2)[0]) == 19 and len(lilysolve.layout(2)[1]) == 42

assert bpy.ops.popup.add(kind="BOUQUET") == {"FINISHED"}
m = st.mechs[-1]
M = Model(st.card_dict(), [x.to_dict() for x in st.mechs])
assert not M.warnings, M.warnings
u = m.uid
for f in range(7):
    pc = f"Lily{u}_{f}"
    assert pc in M.pieces
    for k in range(6):
        assert all(f"{pc}.{x}{k}" in M.panels for x in "BPQ")
    assert M.panels[f"{pc}.Tab"].parent == f"{pc}.B0"
tips = [n for n in M.order if ".G" in n]
assert len(tips) == 14  # (12 joins, 2 on the pages)
host = M.hosts[(0, "S")]


def pts(name, t):
    p = M.panels[name]
    A = p.asm(t)
    return [A @ Vector((q[0], q[1], 0.0)) for poly in p.polys for q in poly]


def gap(name, t):
    """How far a glued tip sits from what it is glued to (its middle)."""
    p = M.panels[name]
    c = sum(pts(name, t), Vector()) / len(pts(name, t))
    q = M.panels[p.parent]
    A = q.asm(t)
    loc = A.inverted() @ c
    return abs(loc.z)


# shut: squashed flat between the pages
S, l, r, Y, nl, nr = host.dirs(T_MIN)
for n in M.order:
    if n.startswith(f"Lily{u}_") and M.panels[n].kind == "panel":
        for w in pts(n, T_MIN):
            assert abs((w - S).dot(nl)) < 1.5, (n, (w - S).dot(nl))
# open: the page tips on the pages, joined tips together (paper flexes a little)
for t in (180.0, 130.0, 90.0, 45.0):
    for n in tips:
        assert gap(n, t) < 2.0, (n, t, gap(n, t))
# (v0.99.8) no petal through its neighbour's: each stays its side of the walls
b = M.bouquets[u]["b"]
for t in (180.0, 130.0, 90.0):
    i = list(M.bouquets[u]["ts"]).index(t) if t in list(M.bouquets[u]["ts"]) else None
    if i is None:
        continue
    x = M.bouquets[u]["xs"][i]
    g = b.geom(x)
    for fa, ka, fb, kb in b.joins:
        G = g["G"][fa, ka]
        for F, K in ((fa, ka), (fb, kb)):
            nn = g["n"][F, K]
            for k in range(6):
                if k == K:
                    continue
                for q in g["out"][F, k]:
                    if ((q - G) ** 2).sum() ** 0.5 < 0.9 * b.R:
                        assert (q - G) @ nn > -1.0, (t, F, k)
# it rises off the page when open
top = max((w - S).dot(nl) for n in M.order if n.startswith(f"Lily{u}_")
          for w in pts(n, 179.0))
assert top > 0.6 * m.lily_size, top
assert bpy.ops.popup.build() == {"FINISHED"}
d = tempfile.mkdtemp()
files = export_svg.export(sc, os.path.join(d, "b.svg"), **export_svg.settings_from(st))
assert len([f for f in files if f.endswith(".svg")]) >= 3
print("lily bouquet: flat shut, a dome open, glued tips together")

# ---- (v0.99.9) quicker: its movement is kept in the file, and a live change
# shows the nearest one worked out while the new one is worked out behind
import time  # noqa: E402
from popup_pro import build  # noqa: E402
build.make_model(sc)
assert "lily_key" in m and len(m["lily_xs"]) > 1000
p = os.path.join(d, "bq.blend")
bpy.ops.wm.save_as_mainfile(filepath=p)
lilysolve._CACHE.clear()
bpy.ops.wm.open_mainfile(filepath=p)
sc = bpy.context.scene
t0 = time.time()
model, _ = build.make_model(sc)
assert time.time() - t0 < 2.0, time.time() - t0  # (no working out again)
assert not model.warnings, model.warnings
mm = sc.popup.mechs[-1]
lilysolve.WAIT = False
mm.lily_spread = 1.6
t0 = time.time()
model, _ = build.make_model(sc)
assert time.time() - t0 < 2.0
assert any("still working out" in w for w in model.warnings), model.warnings
while lilysolve.busy():
    time.sleep(0.2)
model, _ = build.make_model(sc)
assert not model.warnings, model.warnings
lilysolve.WAIT = True
print("kept in the file; worked out behind on a change")
