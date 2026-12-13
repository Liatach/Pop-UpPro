"""The force field: short hexagonal tubes, each a little narrower at the end
nearer the card, on a hexagon across the fold, their touching outside faces
glued back to back; the outer face of the west and east tubes glued to the
pages by a tab along its bottom edge. Shut, every tube squashes flat along a
line parallel to the fold and the cluster flattens like paper honeycomb;
opening, the pages pull it open and, the tubes tapering, they fan out into a
dome of hexagons.

A tube is a ring cut from a shallow six-sided cone (its corners point at a
far apex below the card): the lily's cone (lilysolve) without its petals,
its six segments each a few degrees. Same coordinates as lilysolve.
"""
import math

import numpy as np

from .lilysolve import Bouquet, layout

NPC = 7  # per tube: position 3, turn 3, shape 1


class Cells:
    W_JOIN, W_PAGE, W_SHAPE, W_PEN = 10.0, 10.0, 1.0, 30.0

    def __init__(self, width=30.0, length=15.0, taper=0.1, spread=1.0, rings=1):
        self.Wd = float(width)  # (across the flats at the wide end)
        self.L = float(length)  # (along a corner)
        self.taper = max(0.02, min(0.4, float(taper)))
        self.rho2 = self.L / self.taper  # (the corners' far ends from the apex)
        self.rho1 = self.rho2 - self.L
        side = self.Wd / math.sqrt(3.0)
        self.al = 2.0 * math.asin(min(0.24, side / (2.0 * self.rho2)))
        self.x1 = math.sin(self.al / 2.0)
        self.a_rest = math.asin(2.0 * self.x1)  # (a regular hexagon)
        self.a_flat = 1.5 * self.al
        self.spread = float(spread)
        self.d = None  # (the page tabs' distance from the fold: found open)
        self.pos, self.joins, self.pages = layout(rings)
        self.NF = len(self.pos)
        J = np.array(self.joins, int).reshape(-1, 4)
        self.JA, self.KA, self.JB, self.KB = J[:, 0], J[:, 1], J[:, 2], J[:, 3]

    # ---- geometry, batched over a first axis of parameter sets
    def creases(self, a):
        sa, ca = np.sin(a), np.cos(a)
        z1 = (math.cos(self.al) - sa * self.x1) / ca
        y1sq = 1.0 - self.x1 * self.x1 - z1 * z1
        y1 = np.sqrt(np.clip(y1sq, 0.0, None))
        z0 = np.zeros_like(a)
        x1 = np.full_like(a, self.x1)
        e = np.stack([np.stack([sa, z0, ca], -1), np.stack([x1, y1, z1], -1),
                      np.stack([-x1, y1, z1], -1), np.stack([-sa, z0, ca], -1),
                      np.stack([-x1, -y1, z1], -1), np.stack([x1, -y1, z1], -1),
                      np.stack([sa, z0, ca], -1)], -2)
        return e, y1sq

    rot = staticmethod(Bouquet.rot)
    frame = staticmethod(Bouquet.frame)

    def geom(self, X):
        P = X.reshape(X.shape[:-1] + (self.NF, NPC))
        p, w, a = P[..., 0:3], P[..., 3:6], P[..., 6]
        Rm = self.rot(w)
        e, y1sq = self.creases(a)

        def W(v):
            return np.einsum("...fij,...fkj->...fki", Rm, v)
        e0, e1 = e[..., :6, :], e[..., 1:7, :]
        rm = 0.5 * (self.rho1 + self.rho2)
        G = 0.5 * rm * (e0 + e1)
        n = np.cross(e0, e1)
        n = n / np.linalg.norm(n, axis=-1, keepdims=True)
        dd = e0 + e1
        dd = dd / np.linalg.norm(dd, axis=-1, keepdims=True)
        B = 0.5 * self.rho1 * (e0 + e1)  # (each face's bottom edge's middle)
        ub = e1 - e0
        ub = ub / np.linalg.norm(ub, axis=-1, keepdims=True)
        corners = np.concatenate([self.rho1 * e[..., :6, :], self.rho2 * e[..., :6, :]], -2)
        pp = p[..., None, :]
        return dict(p=p, a=a, y1sq=y1sq, G=pp + W(G), n=W(n), d=W(dd), B=pp + W(B),
                    ub=W(ub), corners=pp + W(corners))

    def resid(self, X, t, d=None):
        """d None: open flat with the page tabs free to slide (to find the
        natural spread)."""
        g = self.geom(X)
        l, r, nl, nr = self.frame(t)
        S, Bt = self.Wd, X.shape[:-1]
        JA, KA, JB, KB = self.JA, self.KA, self.JB, self.KB
        wj = self.W_JOIN
        out = [wj * (g["G"][..., JA, KA, :] - g["G"][..., JB, KB, :]),
               wj * S * 0.3 * (g["n"][..., JA, KA, :] + g["n"][..., JB, KB, :]),
               wj * S * 0.3 * (g["d"][..., JA, KA, :] - g["d"][..., JB, KB, :])]
        for f, k, side in self.pages:
            nn, dv = (nl, l) if side == "L" else (nr, r)
            Bm, ub = g["B"][..., f, k, :], g["ub"][..., f, k, :]
            if d is None:
                out.append(self.W_PAGE * np.stack([Bm @ nn, Bm[..., 1]], -1))
            else:
                out.append(self.W_PAGE * (Bm - d * dv))
            out.append(self.W_PAGE * S * 0.3 * np.stack([ub @ dv, ub @ nn], -1))
        if d is None:
            (fa, ka, _), (fb, kb, _) = self.pages
            out.append(self.W_PAGE * (g["B"][..., fa, ka, :] @ l -
                                      g["B"][..., fb, kb, :] @ r)[..., None])
        out.append(self.W_SHAPE * S * 0.3 * (g["a"] - self.a_rest) / self.al)
        out.append(100.0 * S * np.clip(-g["y1sq"], 0.0, None))
        mg = 0.3 * min(1.0, t / 30.0)
        c = g["corners"]
        out += [self.W_PEN * np.clip(mg - (c @ nl), 0.0, None),
                self.W_PEN * np.clip(mg - (c @ nr), 0.0, None)]
        return np.concatenate([o.reshape(Bt + (-1,)) for o in out], -1)

    @property
    def owner(self):
        o = getattr(self, "_owner", None)
        if o is not None and len(o) == self._rows:
            return o
        JA, JB, F = self.JA, self.JB, self.NF
        parts = []

        def rows(a, b, per):
            parts.append(np.stack([np.repeat(np.asarray(a), per),
                                   np.repeat(np.asarray(b), per)], -1))
        for _ in range(3):
            rows(JA, JB, 3)
        for f, _, _ in self.pages:
            rows([f], [-1], 3 if self._d is not None else 2)
            rows([f], [-1], 2)
        if self._d is None:
            (fa, _, _), (fb, _, _) = self.pages
            rows([fa], [fb], 1)
        fs, none = np.arange(F), -np.ones(F, int)
        rows(fs, none, 1)
        rows(fs, none, 1)
        rows(fs, none, 12)
        rows(fs, none, 12)
        self._owner = np.concatenate(parts, 0)
        return self._owner

    def _colours(self):
        ties = np.zeros((self.NF, self.NF), bool)
        for fa, _, fb, _ in self.joins:
            ties[fa, fb] = ties[fb, fa] = True
        (fa, _, _), (fb, _, _) = self.pages
        ties[fa, fb] = ties[fb, fa] = True  # (the open solve ties the two end tubes)
        colour = [-1] * self.NF
        for f in range(self.NF):
            used = {colour[g] for g in range(self.NF) if ties[f, g]}
            c = 0
            while c in used:
                c += 1
            colour[f] = c
        self.colour = np.array(colour)

    def jac(self, x, r, t, h=1e-7):
        if getattr(self, "colour", None) is None:
            self._colours()
        nc = int(self.colour.max()) + 1
        X = np.repeat(x[None], nc * NPC, 0)
        for c in range(nc):
            for f in np.nonzero(self.colour == c)[0]:
                for j in range(NPC):
                    X[c * NPC + j, f * NPC + j] += h
        D = (self.resid(X, t, self._d) - r[None]) / h
        J = np.zeros((len(r), len(x)))
        self._rows = len(r)
        own = self.owner
        for c in range(nc):
            for k in range(2):
                f = own[:, k]
                ok = (f >= 0) & (self.colour[np.maximum(f, 0)] == c)
                rows = np.nonzero(ok)[0]
                cols = f[rows][:, None] * NPC + np.arange(NPC)[None, :]
                J[rows[:, None], cols] = D[c * NPC:(c + 1) * NPC, :][:, rows].T
        return J

    def lm(self, x, t, d, iters=60, tol=1e-6):
        self._d = d
        lam = 1e-2
        r = self.resid(x[None], t, d)[0]
        c = r @ r
        for _ in range(iters):
            J = self.jac(x, r, t)
            A = J.T @ J
            gv = J.T @ r
            dA = np.diag(A) + 1e-12
            while True:
                dx = np.linalg.solve(A + lam * np.diag(dA), -gv)
                xn = x + dx
                rn = self.resid(xn[None], t, d)[0]
                cn = rn @ rn
                if cn < c:
                    lam = max(lam / 3.0, 1e-9)
                    break
                lam *= 4.0
                if lam > 1e8:
                    return x, c
            done = c - cn < tol * max(c, 1e-9)
            x, r, c = xn, rn, cn
            if done:
                break
        return x, c

    def open_guess(self):
        x = np.zeros((self.NF, NPC))
        Rm = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        ax = np.array([0.0, 0.0, 1.0]) * (math.pi / 2.0)
        del Rm
        gam = self.a_rest
        for f, (wv, nv) in enumerate(self.pos):
            x[f, 0:3] = (-wv * self.Wd, nv * self.Wd, -self.rho1 * math.cos(gam) + 0.5)
            x[f, 3:6] = ax
            x[f, 6] = self.a_rest
        return x.ravel()

    def solve(self, ts):
        """Open flat first with the page tabs free (the natural spread), then
        at Spread times that, from open down to shut. Returns states rising."""
        x = self.open_guess()
        x, c = self.lm(x, ts[-1], None, iters=300)
        g = self.geom(x)
        l = self.frame(ts[-1])[0]
        (fa, ka, _), _ = self.pages
        self.d = float(g["B"][fa, ka] @ l) * self.spread
        self._d = self.d
        x, c = self.lm(x, ts[-1], self.d, iters=200)
        xs, cs = [x], [c]
        prev, xprev, tprev = ts[-1], None, None
        for t in ts[-2::-1]:
            x0 = x
            if xprev is not None and tprev != prev:
                x0 = x + (x - xprev) * (t - prev) / (prev - tprev)
            xn, cn = self.lm(x0, t, self.d, iters=40, tol=1e-5)
            xprev, tprev = x, prev
            x, c, prev = xn, cn, t
            xs.append(x)
            cs.append(c)
        return np.array(xs[::-1]), np.array(cs[::-1])

    def strain(self, x, t):
        g = self.geom(x)
        gap = np.linalg.norm(g["G"][self.JA, self.KA] - g["G"][self.JB, self.KB], axis=-1).max()
        l, r, nl, nr = self.frame(t)
        c = g["corners"].reshape(-1, 3)
        return float(gap), float(-min((c @ nl).min(), (c @ nr).min(), 0.0))
