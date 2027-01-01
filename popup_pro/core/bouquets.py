"""Lily bouquet: cone flowers in a hexagon, glued petal tip to petal tip,
pulled open into a dome by two tips glued to the pages (see lilysolve)."""
import math

from mathutils import Matrix, Vector

from .base import TAB_LIFT, Panel, Piece
from .geom import clip_halfplane
from . import lilysolve as ls

AL = ls.AL


def _ray(a):
    return Vector((math.cos(a), math.sin(a)))


def compass(wv, nv):
    if abs(wv) < 1e-6 and abs(nv) < 1e-6:
        return "centre"
    ang = math.degrees(math.atan2(nv, wv))  # 0: west, 90: north
    names = ["west", "north-west", "north", "north-east", "east", "south-east", "south",
             "south-west"]
    return names[int(round((ang % 360.0) / 45.0)) % 8]


class Bouquets:
    def _bouquet(self, m, host):
        """A bouquet of cone flowers (lilies) on a hexagon across the fold:
        each cut from eight segments (one cut away, one its glue tab), six
        petals creased from its cone, neighbours glued at their petal tips
        back to back, the outer petals of the west and east flowers on the
        middle row glued by their tips to the pages. Squashed flat when the
        card is shut; opening, the pages pull those two tips apart and the
        flowers open into a dome."""
        uid, lab = m["uid"], m["label"]
        R = float(m.get("lily_size", 40.0))
        split = max(0.15, min(0.7, float(m.get("lily_split", 0.35))))
        spread = float(m.get("lily_spread", 1.618)) * R
        width = float(m.get("lily_width", 0.42))
        glue = float(m.get("lily_glue", 0.4))
        trim = max(0.55, min(1.0, float(m.get("lily_spine", 0.75))))
        rings = 1
        y0 = float(m.get("y", 0.5 * self.H))
        tmax = self.tmax
        # (finely near shut, where the stack squashes flat; always worked out
        # from fully open, whatever the card opens to, for the same shapes)
        ts = list(ls.DEFAULT_TS)
        b, tarr, xs, cs, stale = ls.solved(R, split, spread, rings, ts, width, glue,
                                           wait=ls.WAIT)
        ts_all, xs_all = list(ts), xs
        keep = [i for i, v in enumerate(ts) if v <= tmax + 5.0]
        ts = [ts[i] for i in keep]
        tarr, xs, cs = tarr[keep], xs[keep], cs[keep]
        r0 = b.r0
        # how far it strains (paper flexing) and anything through the pages
        if stale:
            self.warn(f"{lab}: still working out its movement (shown roughly meanwhile; "
                      f"it updates by itself)")
        st_ = [(0.0, 0.0)] if stale else [b.strain(xs[i], ts[i]) for i in range(len(ts))]
        gap = max(v[0] for v in st_)
        pen = max(v[1] for v in st_)
        if gap > 0.065 * R:  # (2.5 mm on 40 mm flowers)
            self.warn(f"{lab}: its joins strain by up to {gap:.1f} mm (the paper has to flex "
                      f"that much); try another Spread")
        if pen > 0.04 * R:  # (1.6 mm on 40 mm flowers)
            self.warn(f"{lab}: pokes {pen:.1f} mm through the pages somewhere")
        if host.is_spine and (y0 - 2.2 * R < 0 or y0 + 2.2 * R > self.H):
            self.warn(f"{lab}: may run off the card's top or bottom")
        self.bouquets[uid] = dict(b=b, ts=tarr, xs=xs, stale=stale,
                                  key=None if stale else
                                  repr(ls._key(R, split, spread, rings, ts_all, width, glue)),
                                  all_xs=None if stale else xs_all)

        memo = {}

        def state(t):
            v = memo.get(t)
            if v is not None:
                return v
            i = max(0, min(len(tarr) - 2, int(_search(tarr, t))))
            t0_, t1_ = tarr[i], tarr[i + 1]
            k = 0.0 if t1_ <= t0_ else max(0.0, min(1.0, (t - t0_) / (t1_ - t0_)))
            x = (1.0 - k) * xs[i] + k * xs[i + 1]
            P = x.reshape(b.NF, ls.NP)
            S, l, r, Y, nl, nr = host.dirs(t)
            nl_in, nr_in = host.lift[0] * nl, host.lift[1] * nr
            perp = (r - l) + (nl_in - nr_in)
            perp.normalize()
            Y = Y.normalized()
            bz = perp.cross(Y).normalized()
            Mw = Matrix.Identity(4)
            for i_, col in enumerate((perp, Y, bz)):
                for j_ in range(3):
                    Mw[j_][i_] = col[j_]
            Mw.translation = S + y0 * Y
            out = []
            Rm = ls.Bouquet.rot(P[:, 3:6])
            e, _ = ls.Bouquet.creases(P[:, 6])
            for f in range(b.NF):
                Wf = Matrix.Identity(4)
                for i_ in range(3):
                    for j_ in range(3):
                        Wf[i_][j_] = float(Rm[f, i_, j_])
                Wf.translation = Vector(P[f, 0:3].tolist())
                Wf = Mw @ Wf
                E = [Vector(e[f, k].tolist()) for k in range(7)]
                out.append((Wf, E, [float(v) for v in P[f, 7:13]],
                            [float(v) for v in P[f, 13:19]]))
            if len(memo) > 4096:
                memo.clear()
            memo[t] = out
            return out

        def sector(E, k):
            """Pattern sector k -> the flower's frame."""
            ek, ek1 = E[k], E[k + 1]
            fk = (ek1 - ek.dot(ek1) * ek).normalized()
            nk = ek.cross(fk)
            uk, wk = _ray(k * AL), _ray(k * AL + 0.5 * math.pi)
            A = Matrix(((ek.x, fk.x, nk.x), (ek.y, fk.y, nk.y), (ek.z, fk.z, nk.z)))
            Bm = Matrix(((uk.x, wk.x, 0.0), (uk.y, wk.y, 0.0), (0.0, 0.0, 1.0)))
            return (A @ Bm.transposed()).to_4x4(), nk

        pet = ls.petal_outline(r0, R, width)
        c_ = r0 * math.cos(AL / 2.0)
        short = ls.petal_outline(r0, c_ + trim * (R - c_), width)
        joins_of = {}
        for (fa, ka, fb, kb) in b.joins:
            joins_of[(fa, ka)] = (fb, kb)
            joins_of[(fb, kb)] = (fa, ka)
        pages = {(f, k): side for f, k, side in b.pages}
        names = [compass(*b.pos[f]) for f in range(b.NF)]
        parent = host.p1
        tips = []
        for f in range(b.NF):
            fn = names[f]
            piece = f"Lily{uid}_{f}"
            self.add_piece(Piece(piece, f"{lab} {fn} flower", 1 + uid, (0.0, 0.0)))
            for k in range(6):
                uk, uk1 = _ray(k * AL), _ray((k + 1) * AL)

                def asm_b(t, f=f, k=k):
                    Wf, E, phi, phi2 = state(t)[f]
                    return Wf @ sector(E, k)[0]

                body = self.add(Panel(f"{piece}.B{k}", piece, "panel",
                                      [[(0.0, 0.0), tuple(r0 * uk), tuple(r0 * uk1)]], asm_b,
                                      parent, None,
                                      f"{lab}: {fn} flower's cone, {ls.SECTOR_NAMES[k]}"))
                body.free = True
                mid, acr = _ray((k + 0.5) * AL), _ray((k + 0.5) * AL + 0.5 * math.pi)
                Mp = r0 * math.cos(AL / 2.0) * mid
                # (a free petal pointing along the fold: its tip would lie in the crease)
                spine = ((f, k) not in joins_of and (f, k) not in pages and
                         abs(b.pos[f][0] + ls.DIRS[k][0]) < 0.1)
                poly = [tuple(Mp + s * mid + w * acr) for s, w in (short if spine else pet)]

                def asm_p(t, f=f, k=k):
                    Wf, E, phi, phi2 = state(t)[f]
                    Sk, nk = sector(E, k)
                    c0 = r0 * E[k]
                    u = (E[k + 1] - E[k]).normalized()
                    Rr = Matrix.Rotation(phi[k], 4, u)
                    return Wf @ Matrix.Translation(c0) @ Rr @ Matrix.Translation(-c0) @ Sk

                def asm_q(t, f=f, k=k):
                    Wf, E, phi, phi2 = state(t)[f]
                    Sk, nk = sector(E, k)
                    c0 = r0 * E[k]
                    u = (E[k + 1] - E[k]).normalized()
                    M_ = 0.5 * r0 * (E[k] + E[k + 1])
                    H0 = M_ + b.s1 * M_.normalized()
                    return (Wf @ Matrix.Translation(c0) @ Matrix.Rotation(phi[k], 4, u) @
                            Matrix.Translation(-c0) @ Matrix.Translation(H0) @
                            Matrix.Rotation(phi2[k], 4, u) @ Matrix.Translation(-H0) @ Sk)

                glued = (f, k) in pages or ((f, k) in joins_of and
                                            (f, k) < joins_of[(f, k)])
                half = c_ + b.s1  # (it bends a second time halfway along)
                cut = R - b.glue * (R - c_)  # (the glued end of the petal)
                inner = clip_halfplane(poly, (-mid.x, -mid.y), -half)
                outer = clip_halfplane(poly, (mid.x, mid.y), half)
                if glued:
                    tips.append((f, k, clip_halfplane(outer, (mid.x, mid.y), cut), asm_q))
                    outer = clip_halfplane(outer, (-mid.x, -mid.y), -cut)
                what = ""
                if (f, k) in joins_of:
                    g_, j_ = joins_of[(f, k)]
                    what = (f": its tip glued back to back with the {names[g_]} flower's "
                            f"{ls.SECTOR_NAMES[j_]} petal")
                elif (f, k) in pages:
                    what = f": its tip glued to the {'left' if pages[(f, k)] == 'L' else 'right'} page"
                for tag, poly_, asm_ in (("P", inner, asm_p), ("Q", outer, asm_q)):
                    if len(poly_) < 3:
                        continue
                    pp = self.add(Panel(f"{piece}.{tag}{k}", piece, "panel", [poly_], asm_, parent,
                                        None, f"{lab}: {fn} flower, {ls.SECTOR_NAMES[k]} petal"
                                        f"{' (outer half)' if tag == 'Q' else ''}{what}"))
                    pp.free = True
                    pp.rub = 0.04 * R  # (petals flex: their edges may brush the pages)
                # (petals bend, they aren't creased: no lines there)
                self.fold_kind[frozenset((f"{piece}.B{k}", f"{piece}.P{k}"))] = "skip"
                self.fold_kind[frozenset((f"{piece}.P{k}", f"{piece}.Q{k}"))] = "skip"
                if glued:
                    self.fold_kind[frozenset((f"{piece}.Q{k}", f"{piece}.G{k}"))] = "skip"
                    self.fold_kind[frozenset((f"{piece}.P{k}", f"{piece}.G{k}"))] = "skip"
            # the glue tab: segment 6, behind segment 0
            u6, uT = _ray(6 * AL), _ray(6.62 * AL)
            tab = [(0.0, 0.0), tuple(r0 * u6), tuple(0.82 * r0 * uT), tuple(0.18 * r0 * uT)]

            def asm_t(t, f=f):
                Wf, E, phi, phi2 = state(t)[f]
                S0, n0 = sector(E, 0)
                return Wf @ Matrix.Translation(-TAB_LIFT * n0) @ S0 @ \
                    Matrix.Rotation(-6.0 * AL, 4, "Z")

            tp = self.add(Panel(f"{piece}.Tab", piece, "tab", [tab], asm_t, f"{piece}.B0", None,
                                f"{lab}: {fn} flower's glue tab (behind its north-west "
                                f"segment, closing the cone)"))
            tp.free = True
        # the glued petal tips: on a page, or back to back on the neighbour's petal
        for f, k, poly, asm_p in tips:
            piece = f"Lily{uid}_{f}"
            if (f, k) in pages:
                onto = host.p1 if pages[(f, k)] == "L" else host.p2
                what = f"glued to the {'left' if pages[(f, k)] == 'L' else 'right'} page"
            else:
                g_, j_ = joins_of[(f, k)]
                onto = f"Lily{uid}_{g_}.Q{j_}"
                what = f"glued back to back on the {names[g_]} flower's {ls.SECTOR_NAMES[j_]} petal"
            gp = self.add(Panel(f"{piece}.G{k}", piece, "tab", [poly], asm_p, onto, None,
                                f"{lab}: {names[f]} flower's {ls.SECTOR_NAMES[k]} petal tip, {what}"))
            gp.free = True
            gp.flex = True  # (petal tips press together, a little twisted: no hang-off check)


def _search(arr, t):
    lo, hi = 0, len(arr) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if arr[mid] <= t:
            lo = mid
        else:
            hi = mid
    return lo
