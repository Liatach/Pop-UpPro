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
import threading

import numpy as np

AL = math.radians(45.0)  # (one of 8 segments)
X1 = math.sin(AL / 2.0)
NP = 19  # per flower: position 3, turn 3, shape 1, petal bends 6 at the cone, 6 halfway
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
        self.glue = max(0.1, min(0.5, float(glue)))
        # (the middle of the glued end of a petal, out from the centre)
        self.Rg = self.R - 0.5 * self.glue * (self.R - c_)
        self.d = float(spread)
        # the petal's outline (s along it from the chord's middle, w across)
        ol = np.array(petal_outline(self.r0, self.R, width, 6))[::2]
        self.out_s, self.out_w = ol[:, 0], ol[:, 1]  # (round its outline)
        self.Lp = self.R - c_
        self.s1 = 0.5 * self.Lp  # (where it bends a second time, halfway along)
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

    def local(self, a, phi, phi2):
        """Per flower, in its own frame: creases e (.., 7, 3), and per petal
        the chord (start, unit), its middle, the petal's direction and
        normal from the cone to halfway, the point halfway, and its direction
        and normal beyond (bent again there)."""
        e, y1sq = self.creases(a)
        c0, c1 = self.r0 * e[..., :6, :], self.r0 * e[..., 1:7, :]
        u = c1 - c0
        u = u / np.linalg.norm(u, axis=-1, keepdims=True)
        M = 0.5 * (c0 + c1)
        Mn = np.linalg.norm(M, axis=-1, keepdims=True)
        m = M / Mn
        n = np.cross(e[..., :6, :], e[..., 1:7, :])
        n = n / np.linalg.norm(n, axis=-1, keepdims=True)

        def turn(v, ang):
            cp, sp = np.cos(ang)[..., None], np.sin(ang)[..., None]
            return v * cp + np.cross(u, v) * sp
        m2, n2 = turn(m, phi), turn(n, phi)
        H = M + self.s1 * m2
        m3, n3 = turn(m2, phi2), turn(n2, phi2)
        return e, y1sq, c0, u, M, Mn, m2, n2, H, m3, n3

    def geom(self, X):
        P = X.reshape(X.shape[:-1] + (self.NF, NP))
        p, w, a = P[..., 0:3], P[..., 3:6], P[..., 6]
        phi, phi2 = P[..., 7:13], P[..., 13:19]
        Rm = self.rot(w)
        e, y1sq, c0, u, M, Mn, m2, n2, H, m3, n3 = self.local(a, phi, phi2)

        def W(v):
            return np.einsum("...fij,...fkj->...fki", Rm, v)
        sG = self.Rg - (self.R - self.Lp)
        G = H + (sG - self.s1) * m3
        T = H + (self.Lp - self.s1) * m3
        # (.., F, 6, n, 3): the petals' outlines, bent halfway
        s_, w_ = self.out_s, self.out_w
        inner = (s_ <= self.s1)[:, None]
        O = np.where(inner, M[..., None, :] + s_[:, None] * m2[..., None, :],
                     H[..., None, :] + (s_ - self.s1)[:, None] * m3[..., None, :]) + \
            w_[:, None] * u[..., None, :]
        return dict(p=p, a=a, phi=phi, phi2=phi2, y1sq=y1sq, G=p[..., None, :] + W(G),
                    T=p[..., None, :] + W(T), d=W(m3), n=W(n3),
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
        # no petal through a wall: each flower's petals stay on its own side
        # of the walls it is glued into, near them
        for F_, K_ in ((JA, KA), (JB, KB)):
            nn = g["n"][..., F_, K_, :]
            pts = g["out"][..., F_, :, :, :]  # (.., J, 6, n, 3)
            rel = pts - GA[..., None, None, :]
            sd = np.einsum("...jknx,...jx->...jkn", rel, nn)
            near = np.linalg.norm(rel, axis=-1) < 0.9 * R
            mine = np.arange(6)[None, :] != K_[:, None]  # (not the glued petal itself)
            out.append(self.W_PEN * np.clip(0.3 - sd, 0.0, None) * near * mine[..., None])
        for f, k, side in self.pages:
            nn, dv = (nl, l) if side == "L" else (nr, r)
            out += [self.W_PAGE * (g["G"][..., f, k, :] - self.d * dv),
                    self.W_PAGE * R * 0.3 * (g["n"][..., f, k, :] - nn)]
        out.append(self.W_BEND * R * 0.15 * g["phi"])
        out.append(self.W_BEND * R * 0.15 * g["phi2"])
        out.append(self.W_SHAPE * R * 0.15 * (g["a"] - self.a_rest))
        out.append(100.0 * np.clip(-g["y1sq"], 0.0, None))
        o_ = g["out"]
        pts = np.concatenate([g["p"][..., None, :], g["rim"],
                              o_.reshape(o_.shape[:-3] + (-1, 3))], -2)
        mg = 0.3 * min(1.0, t / 30.0)  # (clear of the pages, but not when shut)
        out += [self.W_PEN * np.clip(mg - (pts @ nl), 0.0, None),
                self.W_PEN * np.clip(mg - (pts @ nr), 0.0, None)]
        return np.concatenate([o.reshape(B + (-1,)) for o in out], -1)

    @property
    def owner(self):
        """For each residual (in resid's order), the one or two flowers it
        depends on (-1: none)."""
        o = getattr(self, "_owner", None)
        if o is not None:
            return o
        JA, JB = self.JA, self.JB
        nJ, F, n = len(JA), self.NF, len(self.out_s)
        parts = []

        def rows(a, b, per):
            a = np.repeat(np.asarray(a), per)
            b = np.repeat(np.asarray(b), per)
            parts.append(np.stack([a, b], -1))
        for _ in range(3):  # (gap, normals, directions)
            rows(JA, JB, 3)
        rows(JA, -np.ones(nJ, int), 7)
        rows(JB, JA, 7)
        rows(JA, -np.ones(nJ, int), 6 * n)
        rows(JB, JA, 6 * n)
        for f, _, _ in self.pages:
            rows([f], [-1], 6)
        fs = np.arange(F)
        rows(fs, -np.ones(F, int), 6)
        rows(fs, -np.ones(F, int), 6)
        rows(fs, -np.ones(F, int), 1)
        rows(fs, -np.ones(F, int), 1)
        for _ in range(2):
            rows(fs, -np.ones(F, int), 7 + 6 * n)
        self._owner = np.concatenate(parts, 0)
        return self._owner

    def _colours(self, x, t):
        """Groups of flowers that share no residual (neighbours apart), so a
        group can be nudged at once when working out the Jacobian."""
        ties = np.zeros((self.NF, self.NF), bool)
        for fa, _, fb, _ in self.joins:
            ties[fa, fb] = ties[fb, fa] = True
        colour = [-1] * self.NF
        for f in range(self.NF):
            used = {colour[g] for g in range(self.NF) if ties[f, g]}
            c = 0
            while c in used:
                c += 1
            colour[f] = c
        self.colour = np.array(colour)

    def jac(self, x, r, t, h=1e-6):
        """Finite differences, a colour group of flowers at a time."""
        if getattr(self, "colour", None) is None:
            self._colours(x, t)
        nc = int(self.colour.max()) + 1
        X = np.repeat(x[None], nc * NP, 0)
        for c in range(nc):
            for f in np.nonzero(self.colour == c)[0]:
                for j in range(NP):
                    X[c * NP + j, f * NP + j] += h
        D = (self.resid(X, t) - r[None]) / h  # (nc*NP, rows)
        J = np.zeros((len(r), len(x)))
        own = self.owner  # (rows, 2) flowers each row depends on (-1: none)
        for c in range(nc):
            for k in range(2):
                f = own[:, k]
                ok = (f >= 0) & (self.colour[np.maximum(f, 0)] == c)
                rows = np.nonzero(ok)[0]
                cols = f[rows][:, None] * NP + np.arange(NP)[None, :]
                J[rows[:, None], cols] = D[c * NP:(c + 1) * NP, :][:, rows].T
        return J

    def lm(self, x, t, iters=60, tol=1e-6):
        lam = 1e-2
        r = self.resid(x[None], t)[0]
        c = r @ r
        for _ in range(iters):
            J = self.jac(x, r, t)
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

    def solve_down(self, ts, tol=1e-3):
        """From fully open down to shut (ts rising); returns states rising.
        Each step starts from the last two carried on; a step that strains
        (the paper stuck on a fold) is retaken in smaller steps."""
        x = self.open_guess()
        x, c = self.lm(x, ts[-1], iters=300)
        xs, cs = [x], [c]
        prev, xprev, tprev = ts[-1], None, None
        for t in ts[-2::-1]:
            x0 = x
            if xprev is not None and tprev != prev:
                x0 = x + (x - xprev) * (t - prev) / (prev - tprev)
            xn, cn = self.lm(x0, t, iters=30, tol=tol)
            if sum(self.strain(xn, t)) > 1.5:
                xi = x
                for k in range(1, 5):
                    ti = prev + (t - prev) * k / 4.0
                    xi, ci = self.lm(xi, ti, iters=40, tol=1e-5)
                if sum(self.strain(xi, t)) < sum(self.strain(xn, t)):
                    xn, cn = xi, ci
            xprev, tprev = x, prev
            x, c, prev = xn, cn, t
            xs.append(x)
            cs.append(c)
        xs, cs = xs[::-1], cs[::-1]
        # tidy up: a state left strained is retried from its neighbours'
        for _ in range(2):
            for i, t in enumerate(ts):
                bad = sum(self.strain(xs[i], t))
                if bad < 1.0:
                    continue
                for j in (i - 1, i + 1):
                    if 0 <= j < len(ts):
                        xj, cj = self.lm(xs[j], t, iters=40, tol=1e-5)
                        if sum(self.strain(xj, t)) < bad:
                            xs[i], cs[i], bad = xj, cj, sum(self.strain(xj, t))
        # and once more down from the top, each from the one more open: where
        # that gives a less bent shape the first pass was stuck (a petal
        # folded the wrong way), which showed as a jump in the movement
        for i in range(len(ts) - 2, -1, -1):
            x, prev = xs[i + 1], ts[i + 1]
            for k in range(1, 4):
                x, c = self.lm(x, prev + (ts[i] - prev) * k / 3.0, iters=40, tol=1e-5)
            if c < cs[i] and sum(self.strain(x, ts[i])) < max(1.0, sum(self.strain(xs[i], ts[i]))):
                xs[i], cs[i] = x, c
        return np.array(xs), np.array(cs)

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


WAIT = True  # (the add-on's live rebuilds set this off: solve in the background)
# the openings it is worked out at (finely near shut, where it squashes flat)
DEFAULT_TS = [0.05] + [float(v) for v in (1, 2, 3, 4, 6, 8, 10, 13, 16, 20, 25, 30)] + \
    [float(v) for v in range(40, 180, 10)] + [180.0]
_CACHE = {}
_JOBS = {}  # key -> thread working it out in the background
_LOCK = threading.Lock()


def _work(radius, split, spread, rings, ts, width, glue):
    # (worked out at 40 mm and scaled: the shapes are the same at any size,
    # and the solver's margins and steps are tuned there; the settings
    # rounded as the cache's key, so the same settings give the same result)
    radius, split, spread, rings, ts, width, glue = _key(radius, split, spread, rings, ts,
                                                         width, glue)
    k = float(radius) / 40.0
    b40 = Bouquet(40.0, split, spread / k, rings, width=width, glue=glue)
    xs, cs = b40.solve_down(list(ts))
    worst = max(sum(b40.strain(x, t)) for x, t in zip(xs, ts))
    if worst > 2.5:  # (try opening it up from flat instead; keep the better)
        xs2, cs2 = b40.solve(list(ts))
        if max(sum(b40.strain(x, t)) for x, t in zip(xs2, ts)) < worst:
            xs, cs = xs2, cs2
    xs = xs.copy()
    P = xs.reshape(len(ts), b40.NF, NP)
    P[:, :, 0:3] *= k
    b = Bouquet(radius, split, spread, rings, width=width, glue=glue)
    return (b, np.array(ts, float), P.reshape(len(ts), -1), cs)


def _key(radius, split, spread, rings, ts, width, glue):
    return (round(radius, 3), round(split, 4), round(spread, 3), int(rings), tuple(ts),
            round(width, 4), round(glue, 4))


def preload(key_text, flat):
    """A movement worked out before (kept in the .blend): back into the cache."""
    try:
        import ast
        key = ast.literal_eval(key_text)
        radius, split, spread, rings, ts, width, glue = key
        n = len(ts)
        xs = np.array(flat, float).reshape(n, -1)
    except (ValueError, SyntaxError, TypeError):
        return
    b = Bouquet(radius, split, spread, rings, width=width, glue=glue)
    if xs.shape[1] != b.NF * NP:
        return
    with _LOCK:
        _CACHE.setdefault(key, (b, np.array(ts, float), xs, np.zeros(n)))


def busy():
    """Whether a bouquet is being worked out in the background."""
    with _LOCK:
        return any(th.is_alive() for th in _JOBS.values())


def solved(radius, split, spread, rings, ts, width=0.42, glue=0.4, wait=True):
    """The bouquet's states at the openings ts, cached by its settings.
    With wait False, settings not worked out yet are started in the
    background and the nearest ones already worked out are given meanwhile
    (stale: True), so dragging a slider doesn't freeze everything; with
    none to stand in, it is worked out there and then."""
    key = _key(radius, split, spread, rings, ts, width, glue)
    with _LOCK:
        hit = _CACHE.get(key)
    if hit is not None:
        return hit + (False,)
    if not wait:
        with _LOCK:
            near = [k for k in _CACHE if k[3] == key[3] and k[4] == key[4]]
            if near:
                if key not in _JOBS or not _JOBS[key].is_alive():
                    def run(args=(radius, split, spread, rings, tuple(ts), width, glue),
                            key=key):
                        res = _work(*args)
                        with _LOCK:
                            if len(_CACHE) > 16:
                                _CACHE.pop(next(iter(_CACHE)))
                            _CACHE[key] = res
                            _JOBS.pop(key, None)
                    th = threading.Thread(target=run, daemon=True)
                    _JOBS[key] = th
                    th.start()

                def dist(k):
                    return (abs(k[1] - key[1]) * 10 + abs(k[2] / k[0] - key[2] / key[0]) +
                            abs(k[5] - key[5]) + abs(k[6] - key[6]) + abs(k[0] - key[0]) / 40)
                b, tarr, xs, cs = _CACHE[min(near, key=dist)]
                k_ = float(radius) / b.R
                xs = xs.copy()
                P = xs.reshape(len(tarr), b.NF, NP)
                P[:, :, 0:3] *= k_
                b2 = Bouquet(radius, split, spread, rings, width=width, glue=glue)
                return (b2, tarr, P.reshape(len(tarr), -1), cs, True)
    res = _work(radius, split, spread, rings, tuple(ts), width, glue)
    with _LOCK:
        if len(_CACHE) > 16:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[key] = res
    return res + (False,)


def _load_default():
    """The default bouquet's movement, kept with the add-on (instant to add,
    and a stand-in for new settings while they are worked out)."""
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lily_default.npz")
    try:
        d = np.load(p)
        preload(str(d["key"]), d["xs"].ravel())
    except (OSError, KeyError, ValueError):
        pass


_load_default()
