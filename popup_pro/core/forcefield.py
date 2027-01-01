"""Force field: tapered hexagonal tubes glued face to face, opening into a
dome of hexagons (see cellsolve)."""
import math

from mathutils import Matrix, Vector

from .base import TAB_LIFT, Panel, Piece
from . import cellsolve as cs
from . import lilysolve as ls

_CACHE = {}


def _ray(a):
    return Vector((math.cos(a), math.sin(a)))


def solved(width, length, taper, spread, rings, ts):
    key = (round(width, 3), round(length, 3), round(taper, 4), round(spread, 4), rings,
           tuple(ts))
    hit = _CACHE.get(key)
    if hit is None:
        c = cs.Cells(*key[:5])
        xs, costs = c.solve(list(ts))
        if len(_CACHE) > 16:
            _CACHE.pop(next(iter(_CACHE)))
        hit = _CACHE[key] = (c, xs)
    return hit


def _off_regular(c, x):
    """The worst corner turn of the pulled tubes, in degrees off 60."""
    e, _ = c.creases(x.reshape(c.NF, cs.NPC)[:, 6])
    worst = 0.0
    for f, _, _ in c.pages:
        E = [Vector(e[f, k].tolist()) for k in range(6)]
        n = [E[k].cross(E[(k + 1) % 6]).normalized() for k in range(6)]
        for k in range(6):
            turn = math.degrees(n[k].angle(n[(k + 1) % 6], 0.0))
            worst = max(worst, abs(turn - 60.0))
    return worst


class ForceFields:
    def _forcefield(self, m, host):
        """A force field: seven short hexagonal tubes on a hexagon across the
        fold (a centre one and six round it), each a little narrower at the
        end nearer the card, their touching outside faces glued back to back;
        the west tube's west face and the east tube's east face glued to the
        pages by a tab along the bottom edge. Rings: how many rings of tubes
        round the centre one (1: 7 tubes, 2: 19, 3: 37). Squashed flat shut, like paper
        honeycomb; opening into a dome of hexagons."""
        uid, lab = m["uid"], m["label"]
        Wd = float(m.get("ff_width", 30.0))
        Lg = float(m.get("ff_length", 15.0))
        taper = float(m.get("ff_taper", 0.15))
        spread = float(m.get("ff_spread", 1.0))
        tab_in = m.get("ff_tab_side", "OUT") == "IN"
        tab = max(2.0, float(m.get("ff_tab", 6.0)))
        y0 = float(m.get("y", 0.5 * self.H))
        rings = max(1, min(3, int(m.get("ff_rings", 1))))
        ts = list(ls.DEFAULT_TS)
        c, xs = solved(Wd, Lg, taper, spread, rings, ts)
        keep = [i for i, v in enumerate(ts) if v <= self.tmax + 5.0]
        tarr, xs = [ts[i] for i in keep], xs[keep]
        st_ = [c.strain(xs[i], tarr[i]) for i in range(len(tarr))]
        gap, pen = max(v[0] for v in st_), max(v[1] for v in st_)
        if gap > 0.05 * Wd:
            self.warn(f"{lab}: its glued faces strain by up to {gap:.1f} mm")
        if pen > 0.05 * Wd:
            self.warn(f"{lab}: pokes {pen:.1f} mm through the pages somewhere")
        reach = (0.87 * rings + 0.9) * Wd
        if host.is_spine and (y0 - reach < 0 or y0 + reach > self.H):
            self.warn(f"{lab}: may run off the card's top or bottom")
        # the two tubes the pages pull: how far their corners are off a
        # hexagon's 60 degrees, open (a rounder dome than flat hexagons can
        # tile puts most of it on them)
        off = _off_regular(c, xs[-1])
        if off > 30.0 and tarr[-1] >= 179.0:  # (shut part way, squashed is right)
            flatter = {1: 0.15, 2: 0.15, 3: 0.08}[rings]
            self.warn(f"{lab}: the two tubes the pages pull are squeezed out of shape (up "
                      f"to {off:.0f} degrees); "
                      + (f"lower Dome Curve to about {flatter:g}" if taper > flatter + 1e-3
                         else "bring Spread nearer 1"))
        self.forcefields[uid] = dict(c=c, ts=tarr, xs=xs)
        al, r1, r2 = c.al, c.rho1, c.rho2

        memo = {}

        def state(t):
            v = memo.get(t)
            if v is not None:
                return v
            i = 0
            while i < len(tarr) - 2 and tarr[i + 1] <= t:
                i += 1
            t0_, t1_ = tarr[i], tarr[i + 1]
            k = max(0.0, min(1.0, (t - t0_) / (t1_ - t0_))) if t1_ > t0_ else 0.0
            x = (1.0 - k) * xs[i] + k * xs[i + 1]
            P = x.reshape(c.NF, cs.NPC)
            S, l, r, Y, nl, nr = host.dirs(t)
            perp = (r - l) + (host.lift[0] * nl - host.lift[1] * nr)
            perp.normalize()
            Y = Y.normalized()
            bz = perp.cross(Y).normalized()
            Mw = Matrix.Identity(4)
            for i_, col in enumerate((perp, Y, bz)):
                for j_ in range(3):
                    Mw[j_][i_] = col[j_]
            Mw.translation = S + y0 * Y
            Rm = cs.Bouquet.rot(P[:, 3:6])
            e, _ = c.creases(P[:, 6])
            out = []
            for f in range(c.NF):
                Wf = Matrix.Identity(4)
                for i_ in range(3):
                    for j_ in range(3):
                        Wf[i_][j_] = float(Rm[f, i_, j_])
                Wf.translation = Vector(P[f, 0:3].tolist())
                out.append((Mw @ Wf, [Vector(e[f, kk].tolist()) for kk in range(7)],
                            Mw))
            if len(memo) > 4096:
                memo.clear()
            memo[t] = out
            return out

        def sector(E, k):
            ek, ek1 = E[k], E[k + 1]
            fk = (ek1 - ek.dot(ek1) * ek).normalized()
            nk = ek.cross(fk)
            uk, wk = _ray(k * al), _ray(k * al + 0.5 * math.pi)
            A = Matrix(((ek.x, fk.x, nk.x), (ek.y, fk.y, nk.y), (ek.z, fk.z, nk.z)))
            Bm = Matrix(((uk.x, wk.x, 0.0), (uk.y, wk.y, 0.0), (0.0, 0.0, 1.0)))
            return (A @ Bm.transposed()).to_4x4(), nk

        names = _names(c.pos)
        pages = {(f, k): side for f, k, side in c.pages}
        partner, tab_side = {}, set()
        for fa, ka, fb, kb in c.joins:
            partner[(fa, ka)], partner[(fb, kb)] = (fb, kb), (fa, ka)
            # (one face of each pair glues on to the other; never segment 0,
            # which carries the tab that closes the tube)
            tab_side.add((fb, kb) if ka == 0 else (fa, ka))
        parent = host.p1
        later = []
        for f in range(c.NF):
            piece = f"Hex{uid}_{f}"
            mid = _ray(3.0 * al) * (0.5 * (r1 + r2))
            self.add_piece(Piece(piece, f"{lab} {names[f]} tube", 1 + uid, tuple(mid)))
            for k in range(6):
                uk, uk1 = _ray(k * al), _ray((k + 1) * al)
                poly = [tuple(r1 * uk), tuple(r1 * uk1), tuple(r2 * uk1), tuple(r2 * uk)]

                def asm_f(t, f=f, k=k):
                    Wf, E, _ = state(t)[f]
                    return Wf @ sector(E, k)[0]
                side_ = ("its west" if k == 1 else "its east" if k == 4 else
                         f"its {ls.SECTOR_NAMES[k]}")
                if (f, k) in partner:
                    g_, j_ = partner[(f, k)]
                    what = (f"{side_} face, glued back to back with the {names[g_]} tube's "
                            f"{ls.SECTOR_NAMES[j_]} face")
                else:
                    what = f"{side_} face"
                if (f, k) in tab_side:
                    later.append((f, k, poly, asm_f, what))
                    continue
                fp = self.add(Panel(f"{piece}.F{k}", piece, "panel", [poly], asm_f, parent,
                                    None, f"{lab}: {names[f]} tube, {what}"))
                fp.free = True
                fp.rub = 0.04 * Wd
                if (f, k) in pages:
                    later.append(("page", f, k, uk, uk1))
            # the tab closing the tube: segment 6, behind segment 0
            u6, uT = _ray(6.0 * al), _ray(6.8 * al)
            h = 0.12 * (r2 - r1)
            seam = [tuple(r1 * u6), tuple(r2 * u6), tuple((r2 - h) * uT), tuple((r1 + h) * uT)]

            def asm_s(t, f=f):
                Wf, E, _ = state(t)[f]
                S0, n0 = sector(E, 0)
                return Wf @ Matrix.Translation(-TAB_LIFT * n0) @ S0 @ \
                    Matrix.Rotation(-6.0 * al, 4, "Z")
            sp = self.add(Panel(f"{piece}.Seam", piece, "tab", [seam], asm_s, f"{piece}.F0",
                                None, f"{lab}: {names[f]} tube's glue tab (closing it, "
                                f"behind its north-west face)"))
            sp.free = True
        for item in later:
            if item[0] == "page":
                _, f, k, uk, uk1 = item
                self._ff_page_tab(uid, lab, names[f], f, k, uk, uk1, r1, tab, tab_in,
                                  pages[(f, k)], host, state)
                continue
            f, k, poly, asm_f, what = item
            g_, j_ = partner[(f, k)]
            fp = self.add(Panel(f"Hex{uid}_{f}.F{k}", f"Hex{uid}_{f}", "tab", [poly], asm_f,
                                f"Hex{uid}_{g_}.F{j_}", None,
                                f"{lab}: {names[f]} tube, {what}"))
            fp.free = True
            fp.flex = True

    def _ff_page_tab(self, uid, lab, name, f, k, uk, uk1, r1, tab, tab_in, side, host, state):
        """A tab along a face's bottom edge, glued flat on the page: folded in
        under the tube, or out away from it."""
        piece = f"Hex{uid}_{f}"
        ep = (uk1 - uk).normalized()
        ip = Vector((-ep.y, ep.x))
        if ip.dot(-(uk + uk1)) < 0:
            ip = -ip  # (towards the apex: off the bottom edge)
        a0, a1 = r1 * uk, r1 * uk1
        ch = min(0.3 * tab, 0.25 * (a1 - a0).length)
        poly = [tuple(a0), tuple(a1), tuple(a1 + ip * tab - ep * ch), tuple(a0 + ip * tab + ep * ch)]
        page = host.p1 if side == "L" else host.p2

        def asm_t(t):
            Wf, E, Mw = state(t)[f]
            B0 = Wf @ (r1 * E[k])
            B1 = Wf @ (r1 * E[k + 1])
            X = (B1 - B0).normalized()
            S, l, r, Y, nl, nr = host.dirs(t)
            npg = (host.lift[0] * nl if side == "L" else host.lift[1] * nr).normalized()
            ek, ek1 = E[k], E[k + 1]
            n_in = (Wf.to_3x3() @ ek.cross(ek1)).normalized()  # (into the tube)
            v = n_in - n_in.dot(npg) * npg - n_in.dot(X) * X
            v = v.normalized() if v.length > 1e-9 else npg.cross(X)
            if not tab_in:
                v = -v
            Z = X.cross(v)
            Aw = Matrix(((X.x, v.x, Z.x), (X.y, v.y, Z.y), (X.z, v.z, Z.z)))
            Ap = Matrix(((ep.x, ip.x, 0.0), (ep.y, ip.y, 0.0), (0.0, 0.0, 1.0)))
            M = (Aw @ Ap.transposed()).to_4x4()
            M.translation = B0 - (Aw @ Ap.transposed()) @ Vector((a0.x, a0.y, 0.0)) + \
                TAB_LIFT * npg
            return M
        tp = self.add(Panel(f"{piece}.T{k}", piece, "tab", [poly], asm_t, page, None,
                            f"{lab}: {name} tube's tab, glued to the "
                            f"{'left' if side == 'L' else 'right'} page"))
        tp.free = True


def _names(pos):
    """Each tube's name: its direction from the centre, its ring (from the
    second ring out), and a letter where two would share a name."""
    out = []
    for wv, nv in pos:
        ring = int(round(max(abs(nv / 0.8660254), abs(wv) + abs(nv) / 1.7320508)))
        n = ls_compass(wv, nv)
        out.append(n if ring <= 1 else f"ring {ring} {n}")
    seen = {}
    for i, n in enumerate(out):
        seen.setdefault(n, []).append(i)
    for n, ids in seen.items():
        if len(ids) > 1:
            for j, i in enumerate(ids):
                out[i] = f"{n} {chr(97 + j)}"
    return out


def ls_compass(wv, nv):
    from .bouquets import compass
    return compass(wv, nv)
