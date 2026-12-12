"""The lily bouquet's movement, solved opening by opening (numpy only).

Each flower is a cone cut from 8 segments (one cut away, one a glue tab):
six rigid triangles creased between its petals, its shape one number
(how far it is folded towards flat in half along its north-south line), its
pose six, and each petal bending where it splits from the cone. Neighbours
in a hexagon of flowers are glued at their petal tips back to back (the two
petals standing together, pointing the same way), and the outer petal of
the westmost and eastmost flowers on the middle row are glued by their tips
to the pages. Paper flexes, so the movement is the least bent shape that
keeps every join together and stays between the pages: solved from the
squashed-flat stack at the card shut, opening degree by degree.

Coordinates here: the fold along +Y through the origin, the pages'
bisector +Z (out towards the reader at 180), +X across the fold towards the
right page; the left page lies along l = (-sin h, 0, cos h), h = half the
opening angle.
"""
import math

import numpy as np

AL = math.radians(45.0)  # (one of 8 segments)
X1 = math.sin(AL / 2.0)
NP = 13  # per flower: position 3, turn 3, shape 1, petal bends 6
A_FLAT = 1.5 * AL  # (folded flat in half)
A_ROUND = math.asin(2.0 * X1)  # (a regular six sided cone)
# petal directions (hexagon, W = towards the left page), sector by sector
DIRS = {0: (0.5, 0.8660254), 1: (1.0, 0.0), 2: (0.5, -0.8660254),
        3: (-0.5, -0.8660254), 4: (-1.0, 0.0), 5: (-0.5, 0.8660254)}
SECTOR_NAMES = ("north-west", "west", "south-west", "south-east", "east", "north-east")


def layout(rings=1):
    """Flowers on a hexagon of rings round a centre one: their (W, N)
    places, the joins between neighbours (flower, petal, flower, petal) and
    the two glued to the pages."""
    cells = []
    for q in range(-rings, rings + 1):
        for r in range(-rings, rings + 1):
            s = -q - r
            if max(abs(q), abs(r), abs(s)) <= rings:
                cells.append((q, r))
    # axial (q, r) -> (W, N): q along W, r along the north-west direction
    pos = [(q + 0.5 * r, 0.8660254 * r) for q, r in cells]
    cells_d = {c: i for i, c in enumerate(cells)}
    steps = {1: (1, 0), 0: (0, 1), 5: (-1, 1), 4: (-1, 0), 3: (0, -1), 2: (1, -1)}
    joins = []
    for i, (q, r) in enumerate(cells):
        for k, (dq, dr) in steps.items():
            j = cells_d.get((q + dq, r + dr))
            if j is not None and i < j:
                joins.append((i, k, j, (k + 3) % 6))
    row = [i for i, (q, r) in enumerate(cells) if r == 0]
    west = max(row, key=lambda i: pos[i][0])
    east = min(row, key=lambda i: pos[i][0])
    return pos, joins, [(west, 1, "L"), (east, 4, "R")]


def petal_outline(r0, R, width, n=10):
    """One petal in its own (s, w) terms: s out from the chord's middle
    along the petal, w across; from the chord's one end round the tip to its
    other. width: its widest half width, as a share of its length."""
    hw0 = r0 * math.sin(AL / 2.0)
    c = r0 * math.cos(AL / 2.0)
    Lp = R - c
    side = []
    for i in range(n + 1):
        u = i / n
        s = u * Lp
        w = hw0 * (1.0 - u) ** 1.5 + width * Lp * math.sin(math.pi * u) * (1.0 - u) ** 0.6
        w = min(w, 0.97 * (c + s) * math.tan(AL / 2.0))
        side.append((s, w))
    return [(s, -w) for s, w in side] + [(s, w) for s, w in reversed(side)][1:]


class Bouquet:
    W_JOIN, W_PAGE, W_BEND, W_SHAPE, W_PEN = 10.0, 10.0, 5.0, 0.3, 30.0

    def __init__(self, radius=40.0, split=0.35, spread=45.0, rings=1, a_rest=None, width=0.42,
                 glue=0.4):
        self.R = float(radius)
        self.r0 = float(split) * self.R
        c_ = self.r0 * math.cos(AL / 2.0)
        self.glue = max(0.1, min(0.6, float(glue)))
        # (the middle of the glued end of a petal, out from the centre)
        self.Rg = self.R - 0.5 * self.glue * (self.R - c_)
        self.d = float(spread)
        # the petal's outline (s along it from the chord's middle, w across)
        ol = np.array(petal_outline(self.r0, self.R, width, 6))[[2, 3, 6, 9, 10]]
        self.out_s, self.out_w = ol[:, 0], ol[:, 1]  # (its tip: the width bends with the paper)
        self.pos, self.joins, self.pages = layout(rings)
        self.NF = len(self.pos)
        self.a_rest = A_ROUND if a_rest is None else a_rest
        J = np.array(self.joins, int).reshape(-1, 4)
        self.JA, self.KA, self.JB, self.KB = J[:, 0], J[:, 1], J[:, 2], J[:, 3]

    # ---- geometry, batched over a first axis of parameter sets
    @staticmethod
    def creases(a):
        sa, ca = np.sin(a), np.cos(a)
        z1 = (math.cos(AL) - sa * X1) / ca
        y1sq = 1.0 - X1 * X1 - z1 * z1
        y1 = np.sqrt(np.clip(y1sq, 0.0, None))
        z0 = np.zeros_like(a)
        x1 = np.full_like(a, X1)
        e = np.stack([np.stack([sa, z0, ca], -1), np.stack([x1, y1, z1], -1),
                      np.stack([-x1, y1, z1], -1), np.stack([-sa, z0, ca], -1),
                      np.stack([-x1, -y1, z1], -1), np.stack([x1, -y1, z1], -1),
                      np.stack([sa, z0, ca], -1)], -2)
        return e, y1sq

    @staticmethod
    def rot(w):
        th = np.linalg.norm(w, axis=-1)[..., None, None]
        k = w / np.maximum(th[..., 0], 1e-12)
        K = np.zeros(w.shape[:-1] + (3, 3))
        K[..., 0, 1], K[..., 0, 2] = -k[..., 2], k[..., 1]
        K[..., 1, 0], K[..., 1, 2] = k[..., 2], -k[..., 0]
        K[..., 2, 0], K[..., 2, 1] = -k[..., 1], k[..., 0]
        return np.eye(3) + np.sin(th) * K + (1.0 - np.cos(th)) * (K @ K)

    def local(self, a, phi):
        """Per flower, in its own frame: creases e (.., 7, 3), and per petal
        the chord (start, unit), the petal's direction, normal, chord middle."""
        e, y1sq = self.creases(a)
        c0, c1 = self.r0 * e[..., :6, :], self.r0 * e[..., 1:7, :]
        u = c1 - c0
        u = u / np.linalg.norm(u, axis=-1, keepdims=True)
        M = 0.5 * (c0 + c1)
        Mn = np.linalg.norm(M, axis=-1, keepdims=True)
        m = M / Mn
        n = np.cross(e[..., :6, :], e[..., 1:7, :])
        n = n / np.linalg.norm(n, axis=-1, keepdims=True)
        cp, sp = np.cos(phi)[..., None], np.sin(phi)[..., None]
        m2 = m * cp + np.cross(u, m) * sp
        n2 = n * cp + np.cross(u, n) * sp
        return e, y1sq, c0, u, M, Mn, m2, n2

    def geom(self, X):
        P = X.reshape(X.shape[:-1] + (self.NF, NP))
        p, w, a, phi = P[..., 0:3], P[..., 3:6], P[..., 6], P[..., 7:13]
        Rm = self.rot(w)
        e, y1sq, c0, u, M, Mn, m2, n2 = self.local(a, phi)

        def W(v):
            return np.einsum("...fij,...fkj->...fki", Rm, v)
        G = M + (self.Rg - Mn) * m2
        T = M + (self.R - Mn) * m2
        # (.., F, 6, n, 3): the petals' outlines
        O = (M[..., None, :] + self.out_s[:, None] * m2[..., None, :] +
             self.out_w[:, None] * u[..., None, :])
        return dict(p=p, a=a, phi=phi, y1sq=y1sq, G=p[..., None, :] + W(G),
                    T=p[..., None, :] + W(T), d=W(m2), n=W(n2),
                    rim=p[..., None, :] + W(c0),
                    out=p[..., None, None, :] + np.einsum("...fij,...fknj->...fkni", Rm, O))

    @staticmethod
    def frame(t):
        h = math.radians(t) / 2.0
        return (np.array([-math.sin(h), 0.0, math.cos(h)]),
                np.array([math.sin(h), 0.0, math.cos(h)]),
                np.array([math.cos(h), 0.0, math.sin(h)]),
                np.array([-math.cos(h), 0.0, math.sin(h)]))

    def resid(self, X, t):
        g = self.geom(X)
        l, r, nl, nr = self.frame(t)
        R, B = self.R, X.shape[:-1]
        JA, KA, JB, KB = self.JA, self.KA, self.JB, self.KB
        out = []
        GA, GB = g["G"][..., JA, KA, :], g["G"][..., JB, KB, :]
        nA, nB = g["n"][..., JA, KA, :], g["n"][..., JB, KB, :]
        dA, dB = g["d"][..., JA, KA, :], g["d"][..., JB, KB, :]
        wj = self.W_JOIN
        out += [wj * (GA - GB), wj * R * 0.3 * (nA + nB), wj * R * 0.3 * (dA - dB)]
        # each flower's cone on its own side of the petals glued to it
        body = np.concatenate([g["p"][..., None, :], g["rim"]], -2)  # (.., F, 7, 3)
        for F_, K_ in ((JA, KA), (JB, KB)):
            nn = g["n"][..., F_, K_, :]
            rel = body[..., F_, :, :] - GA[..., None, :]
            out.append(self.W_PEN * np.clip(-np.einsum("...jkx,...jx->...jk", rel, nn),
                                            0.0, None))
        for f, k, side in self.pages:
            nn, dv = (nl, l) if side == "L" else (nr, r)
            out += [self.W_PAGE * (g["G"][..., f, k, :] - self.d * dv),
                    self.W_PAGE * R * 0.3 * (g["n"][..., f, k, :] - nn)]
        out.append(self.W_BEND * R * 0.15 * g["phi"])
        out.append(self.W_SHAPE * R * 0.15 * (g["a"] - self.a_rest))
        out.append(100.0 * np.clip(-g["y1sq"], 0.0, None))
        o_ = g["out"]
        pts = np.concatenate([g["p"][..., None, :], g["rim"],
                              o_.reshape(o_.shape[:-3] + (-1, 3))], -2)
        mg = 0.3 * min(1.0, t / 30.0)  # (clear of the pages, but not when shut)
        out += [self.W_PEN * np.clip(mg - (pts @ nl), 0.0, None),
                self.W_PEN * np.clip(mg - (pts @ nr), 0.0, None)]
        return np.concatenate([o.reshape(B + (-1,)) for o in out], -1)

    def lm(self, x, t, iters=60, tol=1e-6):
        lam = 1e-2
        n = len(x)
        h = 1e-6
        r = self.resid(x[None], t)[0]
        c = r @ r
        E = np.eye(n) * h
        for _ in range(iters):
            J = ((self.resid(x[None] + E, t) - r[None]) / h).T
            A = J.T @ J
            g = J.T @ r
            dA = np.diag(A) + 1e-9
            while True:
                dx = np.linalg.solve(A + lam * np.diag(dA), -g)
                xn = x + dx
                rn = self.resid(xn[None], t)[0]
                cn = rn @ rn
                if cn < c:
                    lam = max(lam / 3.0, 1e-9)
                    break
                lam *= 4.0
                if lam > 1e8:
                    return x, c
            done = c - cn < tol * max(c, 1.0)
            x, r, c = xn, rn, cn
            if done:
                break
        return x, c

    def flat_guess(self, t):
        x = np.zeros((self.NF, NP))
        Rm = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        ang = math.acos((np.trace(Rm) - 1.0) / 2.0)
        ax = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0],
                       Rm[1, 0] - Rm[0, 1]]) / (2.0 * math.sin(ang))
        for f, (wv, nv) in enumerate(self.pos):
            x[f, 0:3] = (wv * 0.3, nv * 5.0, self.d - self.Rg + 2.0)
            x[f, 3:6] = ax * ang
            x[f, 6] = A_FLAT - math.radians(1.5)
        return x.ravel()

    def open_guess(self):
        x = np.zeros((self.NF, NP))
        D = 2.0 * self.Rg * 0.85
        Rm = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        ang = math.acos((np.trace(Rm) - 1.0) / 2.0)
        ax = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0],
                       Rm[1, 0] - Rm[0, 1]]) / (2.0 * math.sin(ang))
        for f, (wv, nv) in enumerate(self.pos):
            x[f, 0:3] = (-wv * D, nv * D, 0.5 * self.R)
            x[f, 3:6] = ax * ang
            x[f, 6] = self.a_rest
        return x.ravel()

    def solve_down(self, ts):
        """From fully open down to shut (ts rising); returns states rising."""
        x = self.open_guess()
        x, c = self.lm(x, ts[-1], iters=300)
        xs, cs = [x], [c]
        for t in ts[-2::-1]:
            x, c = self.lm(x, t, iters=80)
            xs.append(x)
            cs.append(c)
        return np.array(xs[::-1]), np.array(cs[::-1])

    def solve(self, ts):
        """Solve at each opening in ts (rising), from flat. Returns
        (states (len(ts), NF*NP), costs)."""
        x = self.flat_guess(ts[0])
        x, c = self.lm(x, ts[0], iters=200)
        xs, cs = [x], [c]
        for t in ts[1:]:
            x, c = self.lm(x, t, iters=60)
            xs.append(x)
            cs.append(c)
        return np.array(xs), np.array(cs)

    def strain(self, x, t):
        """Worst join gap (mm) and worst page penetration (mm) at x."""
        g = self.geom(x)
        gap = np.linalg.norm(g["G"][self.JA, self.KA] - g["G"][self.JB, self.KB], axis=-1).max()
        l, r, nl, nr = self.frame(t)
        pts = np.concatenate([g["p"][:, None], g["rim"],
                              g["out"].reshape(self.NF, -1, 3)], 1).reshape(-1, 3)
        return float(gap), float(-min((pts @ nl).min(), (pts @ nr).min(), 0.0))


_CACHE = {}


def solved(radius, split, spread, rings, ts, width=0.42, glue=0.4):
    """The bouquet's states at the openings ts, cached by its settings."""
    key = (round(radius, 3), round(split, 4), round(spread, 3), int(rings), tuple(ts),
           round(width, 4), round(glue, 4))
    if key not in _CACHE:
        b = Bouquet(radius, split, spread, rings, width=width, glue=glue)
        xs, cs = b.solve_down(list(ts))
        worst = max(sum(b.strain(x, t)) for x, t in zip(xs, ts))
        if worst > 2.5:  # (try opening it up from flat instead; keep the better)
            xs2, cs2 = b.solve(list(ts))
            if max(sum(b.strain(x, t)) for x, t in zip(xs2, ts)) < worst:
                xs, cs = xs2, cs2
        _CACHE.clear() if len(_CACHE) > 8 else None
        _CACHE[key] = (b, np.array(ts, float), xs, cs)
    return _CACHE[key]
