"""Reverse-fold tiers up a V-fold's crease (Birmingham 32 and 33)."""
import math

from mathutils import Matrix, Vector

from .base import Hinge, Panel
from .geom import ccw, clean, clip_halfplane, frame, hinge_frame_2d


def _rot(u, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (c * u[0] - s * u[1], s * u[0] + c * u[1])


def _keep(poly, K, d, ref):
    """The part of poly on ref's side of the line through K along d."""
    n = (-d[1], d[0])
    if n[0] * (ref[0] - K[0]) + n[1] * (ref[1] - K[1]) < 0:
        n = (d[1], -d[0])
    return clip_halfplane(poly, n, n[0] * K[0] + n[1] * K[1])


def _join(a, b):
    """Two counter-clockwise polygons sharing an edge, as one."""
    for i in range(len(a)):
        p, q = a[i], a[(i + 1) % len(a)]
        for j in range(len(b)):
            r, s = b[j], b[(j + 1) % len(b)]
            if math.dist(p, s) < 1e-4 and math.dist(q, r) < 1e-4:
                out = [a[(i + 1 + k) % len(a)] for k in range(len(a))]
                out += [b[(j + 2 + k) % len(b)] for k in range(len(b) - 2)]
                return clean(out)
    return None


class Tiers:
    """Reverse folds up a V-fold's crease. Mixed into Model (model.py)."""

    def _tiers(self, m, base, piece, lab):
        """At a point K up the crease, one crease runs out across each half
        and the crease goes on from K, bent as much as the two differ (so it
        folds flat): four creases at a point, one way to move. The part past
        them turns back on itself; more tiers repeat it on the new crease."""
        n = int(m.get("rev_n", 0) or 0)
        if n <= 0:
            return
        up = [self.panels.get(f"{base}.HalfL"), self.panels.get(f"{base}.HalfR")]
        if None in up:
            return
        V, u = (0.0, 0.0), (0.0, 1.0)
        at = list(m.get("rev_at", (30.0, 20.0, 18.0)))
        fl = list(m.get("rev_l", (90.0, 60.0, 90.0)))
        fr = list(m.get("rev_r", (60.0, 90.0, 60.0)))
        for k in range(min(n, 3)):
            d, a, b = float(at[k]), float(fl[k]), float(fr[k])
            tag = f"tier {k + 1}"
            K = (V[0] + u[0] * d, V[1] + u[1] * d)
            kl, kr, p = _rot(u, a), _rot(u, -b), _rot(u, a - b)
            upper, beyond = [], []
            for panel, key in zip(up, (kl, kr)):
                poly = ccw(list(panel.polys[0]))
                low = _keep(poly, K, key, (K[0] + u[0], K[1] + u[1]))
                top = _keep(poly, K, key, V)
                # the new crease may not run into what's glued, or the crease before
                foot = [q for q in poly if abs(q[0]) + abs(q[1]) < 1e-4] if k == 0 else []
                if len(low) < 3 or len(top) < 3 or any(
                        all(math.dist(q, r) > 1e-3 for r in top) for q in foot):
                    self.warn(f"{lab}: {tag}'s creases don't cross the paper (move it, or "
                              f"change its angles); folded {k} tier{'s' if k != 1 else ''}")
                    return
                upper.append(top)
                beyond.append(low)
            whole = _join(beyond[0], beyond[1])
            halves = None
            if whole:
                left = (K[0] - p[1], K[1] + p[0])
                right = (K[0] + p[1], K[1] - p[0])
                halves = [_keep(whole, K, p, left), _keep(whole, K, p, right)]
            if not halves or min(len(h) for h in halves) < 3:
                self.warn(f"{lab}: {tag} has no paper beyond it; folded {k} "
                          f"tier{'s' if k != 1 else ''}")
                return
            up = self._tier(base, piece, lab, k, up, upper, halves, K, u, (kl, kr), p)
            V, u = K, p

    def _tier(self, base, piece, lab, k, up, upper, halves, K, u, keys, p):
        K3 = Vector((K[0], K[1], 0.0))
        k3 = [Vector((d[0], d[1], 0.0)) for d in keys]
        p3 = Vector((p[0], p[1], 0.0))
        cos_ = [d.dot(p3) for d in k3]
        pat = [frame(K3, d, p3).inverted() for d in k3]
        ups = [up[0].asm, up[1].asm]

        def solve(t, sign, ups=ups):
            U = [f(t) for f in ups]
            K_w = U[0] @ K3
            w = [(U[i].to_3x3() @ k3[i]).normalized() for i in range(2)]
            c = max(-1.0, min(1.0, w[0].dot(w[1])))
            det = max(1.0 - c * c, 1e-9)
            a = (cos_[0] - c * cos_[1]) / det
            b = (cos_[1] - c * cos_[0]) / det
            h = math.sqrt(max(1.0 - (a * a + b * b + 2 * a * b * c), 0.0))
            q = w[0] * a + w[1] * b + w[0].cross(w[1]).normalized() * (sign * h)
            return U, [frame(K_w, w[i], q) @ pat[i] for i in range(2)], q

        def sense(U, along):
            z = Vector((0.0, 0.0, 1.0))
            return (U[0].to_3x3() @ z).cross(U[1].to_3x3() @ z).dot(along)

        # the way that turns back: the new crease folds the other way from
        # the one below it
        U, low, q = solve(90.0, 1.0)
        along = U[0].to_3x3() @ Vector((u[0], u[1], 0.0))
        sign = 1.0 if sense(U, along) * sense(low, q) < 0 else -1.0
        # each new panel's turn about its crease, from flat on the one below
        turns = {}

        def turn(T):
            got = turns.get(T)
            if got is None:
                if len(turns) > 5000:
                    turns.clear()
                U, low, _ = solve(T, sign)
                got = []
                for j in range(2):
                    z = Vector((0.0, 0.0, 1.0))
                    n0 = U[j].to_3x3() @ z
                    n1 = low[j].to_3x3() @ z
                    w = (U[j].to_3x3() @ k3[j]).normalized()
                    got.append(math.atan2(n0.cross(n1).dot(w), n0.dot(n1)))
                turns[T] = got
            return got

        def held(t, i):
            if t < 1.0:  # (nearly shut: on into folded right back, at shut)
                th = turn(1.0)[i]
                th += (math.copysign(math.pi, th) - th) * (1.0 - max(t, 0.0))
            else:
                th = turn(min(t, 179.9))[i]
            return Matrix.Translation(K3) @ Matrix.Rotation(th, 4, k3[i]) @ \
                Matrix.Translation(-K3)

        out = []
        for i, side in enumerate("LR"):
            up[i].polys = [upper[i]]
            name = f"{base}.Tier{k + 1}{side}"
            hg = hinge_frame_2d(K, keys[i])

            def asm(t, i=i, pa=ups[i], held=held):
                return pa(t) @ held(t, i)

            out.append(self.add(Panel(name, piece, "panel", [halves[i]], asm, up[i].name,
                                      Hinge(hg, hg, "TABLE"),
                                      f"{lab}: tier {k + 1} {'left' if i == 0 else 'right'}")))
        return out
