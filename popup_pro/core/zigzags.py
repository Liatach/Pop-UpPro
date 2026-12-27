"""V-fold shapes solved as linkages: the M-fold, zig-zags and multiple
quadrilaterals (Birmingham 28-29, 45-48, 57)."""
import bisect
import math

import numpy as np
from mathutils import Matrix, Vector

from .base import Hinge, Host, Panel, Piece, TAB_LIFT
from .geom import ccw, frame, hinge_frame_2d, rot_y


_MFOLD_CACHE = {}  # M-fold sides on a card's spine, by shape


class ZigZags:
    """M-fold, zig-zag and quadrilateral builders. Mixed into Model (model.py)."""

    @staticmethod
    def _mgeom(m):
        """An M-fold half's bend, on the piece: (bend point, crease D's
        direction, crease H's, the outer glued edge's), for a half whose
        glued edge runs along up."""
        D = math.radians(float(m.get("m_d", 115.0)))
        E = math.radians(float(m.get("m_e", 45.0)))
        F = math.radians(float(m.get("m_f", 45.0))) if m.get("m_free") else E

        def rot2(v, a):
            c, s_ = math.cos(a), math.sin(a)
            return Vector((c * v.x - s_ * v.y, s_ * v.x + c * v.y))

        def geom(up, g):
            up = Vector(up)
            sx = 1.0 if up.x >= 0 else -1.0
            P = up * g
            k2 = rot2(-up, -sx * D)  # crease D, turning up from the edge back in
            h = rot2(k2, -sx * E)  # crease H, E further out
            e2 = rot2(h, -sx * F)  # the outer glued edge, F further
            return P, k2, h, e2
        return geom

    def _mfold_outer(self, m, host, base, piece, lab, yP, ufs, ups, gs, Lc, tab):
        """Birmingham 28-29, the M-fold: each half's glue line bends (angle
        C on the page) and the piece goes on round its own bend: a crease D
        off the half, a little panel (angle E), crease H, and an outer panel
        (angle F) glued along the line's second part. At each bend four
        creases meet, the half and the outer panel both glued down: a
        linkage with one way to move, solved opening by opening (it closes
        flat when C = D and E = F, the book's rules)."""
        import numpy as np
        Cb = math.radians(float(m.get("m_c", 115.0))) if m.get("m_free") else \
            math.radians(float(m.get("m_d", 115.0)))
        Lh = float(m.get("m_outer_h", 40.0))
        g2 = float(m.get("m_outer_len", 30.0))
        mg = self._mgeom(m)

        def rot2(v, a):
            c, s_ = math.cos(a), math.sin(a)
            return Vector((c * v.x - s_ * v.y, s_ * v.x + c * v.y))

        def npm(M):
            return np.array([[M[i][j] for j in range(4)] for i in range(4)], dtype=float)

        def npry(a):
            c, s_ = math.cos(a), math.sin(a)
            return np.array([[c, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c, 0], [0, 0, 0, 1.0]])

        Ts = sorted(self.TABLE_T, reverse=True)
        for side in ("L", "R"):
            i_ = 0 if side == "L" else 1
            uf, up = Vector(ufs[i_]), Vector(ups[i_])
            g = gs[side]
            sx = 1.0 if uf.x >= 0 else -1.0
            P, k2, h, e2 = mg(up, g)
            Pb = Vector((0.0, yP)) + uf * g
            w = rot2(-uf, sx * Cb)  # the glue line's second part, on the page
            V = host.R if side == "R" else host.L
            page, Tp = (host.p2, host.T2) if side == "R" else (host.p1, host.T1)
            Hp = hinge_frame_2d(Pb[:], w[:])
            Fc = hinge_frame_2d(P[:], e2[:])
            Fk = hinge_frame_2d(P[:], k2[:])
            half = self.panels.get(f"{base}.Half{side}")
            if half is None:
                return
            nHp, nFci = npm(Hp), npm(Fc.inverted())
            nFk, nFki = npm(Fk), npm(Fk.inverted())
            X = np.array([*(P + h * 10.0), 0.0, 1.0])
            frames = {}

            def at(t):
                got = frames.get(t)
                if got is None:
                    if len(frames) > 50000:
                        frames.clear()
                    got = frames[t] = (npm(V(t)) @ nHp, npm(half.asm(t)) @ nFk)
                return got

            def resid(t, x):
                VH, IK = at(t)
                Mo = VH @ npry(x[0]) @ nFci
                Me = IK @ npry(x[1]) @ nFki
                return (Me @ X - Mo @ X)[:3]

            def solve(t, x0, it=30):
                x = np.array(x0, dtype=float)
                for _ in range(it):
                    r = resid(t, x)
                    if np.abs(r).max() < 1e-7:
                        return x, True
                    J = np.zeros((3, 2))
                    for j in range(2):
                        dx = np.zeros(2)
                        dx[j] = 1e-7
                        J[:, j] = (resid(t, x + dx) - r) / 1e-7
                    step = np.linalg.lstsq(J, -r, rcond=None)[0]
                    n_ = np.abs(step).max()
                    if n_ > 0.5:
                        step *= 0.5 / n_
                    x = x + step
                    if n_ < 1e-8:
                        break  # (as close as single precision allows)
                # (the half's pose comes in single precision: good to ~1e-5 mm)
                return x, bool(np.abs(resid(t, x)).max() < 2e-4)

            def above(t, x):
                VH, _ = at(t)
                Mo = VH @ npry(x[0]) @ nFci
                Vt = npm(V(t))
                n = Vt[:3, 2]
                o = Vt[:3, 3]
                return min(float((Mo @ np.array([*(P + e2 * g2 + h * Lh), 0.0, 1.0]))[:3] @ n
                                 - o @ n),
                           float((Mo @ np.array([*(P + h * Lh), 0.0, 1.0]))[:3] @ n - o @ n))

            key = None
            if (host.p1, host.p2) == ("Page.L", "Page.R"):
                key = (side, tuple(round(float(c), 7) for c in (*uf, *up, *w, *P, *k2, *h, *e2)),
                       g, Lh, g2, hash(tuple(self.TABLE_T)))
            got = _MFOLD_CACHE.get(key) if key else None
            if got is not None:
                tab_, solved, ws = got
                for w_ in ws:
                    self.warn(w_)
            else:
                nw = len(self.warnings)
                # the outer panel's crease H must reach from crease D's cone to
                # the glue line's: past some opening it can't (the M-fold
                # holds the card from opening further)
                Ek = math.radians(float(m.get("m_e", 45.0)))
                Fa = math.radians(float(m.get("m_f", 45.0))) if m.get("m_free") else Ek

                def gap(t):
                    k3 = npm(half.asm(t))[:3, :3] @ np.array([k2.x, k2.y, 0.0])
                    w3 = npm(V(t))[:3, :3] @ np.array([w.x, w.y, 0.0])
                    a_ = math.acos(max(-1.0, min(1.0, float(k3 @ w3 / np.linalg.norm(k3)
                                                             / np.linalg.norm(w3)))))
                    return min(Ek + Fa - a_, a_ - abs(Ek - Fa))
                Tok = [t for t in Ts if gap(t) > 0.04]  # (clear of where it locks)
                if not Tok:
                    self.warn(f"{lab}: M-fold's angles can't meet at any opening; skipped")
                    return
                t_open = Tok[0]
                if t_open < Ts[0] - 0.5 and side == "R":
                    self.warn(f"{lab}: M-fold holds the card from opening past about "
                              f"{t_open:.0f} degrees (more angle E would let it open further)")
                cands = []
                for i in range(5):
                    for j in range(5):
                        x0 = (-math.pi + (i + 0.5) * 0.4 * math.pi,
                              -math.pi + (j + 0.5) * 0.4 * math.pi)
                        x, ok = solve(t_open, x0)
                        if ok and above(t_open, x) > -0.5 and \
                                all(np.abs(np.remainder(x - c + math.pi, 2 * math.pi) - math.pi)
                                    .max() > 1e-4 for c in cands):
                            cands.append(x)
                Ts_ = [t for t in Ts if t <= t_open]
                best = None
                for x in cands:
                    tb, bad = {}, None
                    for t in Ts_:
                        x2, ok = solve(t, x)
                        if not ok or np.abs(x2 - x).max() > 0.3:
                            bad = t
                            break
                        x = x2
                        tb[t] = x
                    flat = 9.0
                    if bad is None:
                        x_s = tb[Ts[-1]]
                        flat = float(max(abs(math.remainder(float(c), math.pi)) for c in x_s))
                    low = min(above(t, tb[t]) for t in list(tb)[::6]) if tb else -99.0
                    score = (bad is not None, low < -1.0, flat > math.radians(4.0), -low)
                    if best is None or score < best[0]:
                        best = (score, tb, bad)
                if best is None:
                    self.warn(f"{lab}: M-fold's outer panels can't stand with these angles; "
                              f"skipped")
                    return
                (fail, low_, notflat, _), tab_, bad = best
                for t in Ts:
                    if t > t_open:
                        tab_[t] = tab_[t_open]  # (held: it goes no further)
                if fail:
                    self.warn(f"{lab}: M-fold jams closing past {bad:.0f} degrees; check its "
                              f"angles")
                    last = tab_[min(tab_)] if tab_ else cands[0]
                    for t in Ts:
                        tab_.setdefault(t, last)
                elif notflat and side == "R":
                    self.warn(f"{lab}: M-fold doesn't fold flat: keep C = D and E = F (the "
                              f"book's rules), or adjust them together")
                solved = {}
                if key:
                    if len(_MFOLD_CACHE) > 40:
                        _MFOLD_CACHE.clear()
                    _MFOLD_CACHE[key] = (tab_, solved, list(self.warnings[nw:]))
            keys = sorted(tab_)

            def x_at(t, tab_=tab_, solved=solved, keys=keys, solve=solve):
                t = min(max(t, keys[0]), keys[-1])
                got = tab_.get(t)
                if got is None:
                    got = solved.get(t)
                if got is None:
                    i = max(0, min(len(keys) - 2, bisect.bisect_right(keys, t) - 1))
                    a_, b_ = keys[i], keys[i + 1]
                    f = (t - a_) / (b_ - a_)
                    # (between the table's openings: the angles interpolated;
                    # the half it hangs off is exact anyway)
                    got = tab_[a_] + f * (tab_[b_] - tab_[a_])
                return got

            def asm_o(t, V=V, Hp=Hp, Fci=Fc.inverted(), x_at=x_at):
                return V(t) @ Hp @ rot_y(float(x_at(t)[0])) @ Fci

            def asm_e(t, ha=half.asm, Fk=Fk, Fki=Fk.inverted(), x_at=x_at):
                return ha(t) @ Fk @ rot_y(float(x_at(t)[1])) @ Fki
            Et = P + e2 * g2
            # (hinge angles counted from where it lies shut, so they never
            # wrap round past half a turn)
            x0_ = tab_[keys[0]]
            self.add(Panel(f"{base}.E{side}", piece, "panel",
                           [[P[:], (P + k2 * Lh)[:], (P + h * Lh)[:]]], asm_e, half.name,
                           Hinge(Fk @ rot_y(float(x0_[1])), Fk, "TABLE"),
                           f"{lab}: shoulder {side} (E)"))
            self.add(Panel(f"{base}.Outer{side}", piece, "panel",
                           [[P[:], Et[:], (Et + h * Lh)[:], (P + h * Lh)[:]]], asm_o, page,
                           Hinge(Tp @ Hp @ rot_y(float(x0_[0])), Fc, "TABLE"),
                           f"{lab}: outer panel {side} (F)"))
            # the outer panel's tab, folded under it and glued down
            n_out = Vector((-e2.y, e2.x))
            if n_out.dot(h) > 0:
                n_out = -n_out
            ins = min(0.5 * tab, 0.3 * g2)
            tp = [P[:], Et[:], (Et + n_out * tab - e2 * ins)[:], (P + n_out * tab + e2 * ins)[:]]
            lift = host.lift[1 if side == "R" else 0] * TAB_LIFT
            Ttab = Tp @ Matrix.Translation((0.0, 0.0, lift)) @ Hp @ rot_y(math.pi) @ \
                Fc.inverted()
            pa_ = self.panels[page].asm
            self.add(Panel(f"{base}.OuterTab{side}", piece, "tab", [tp],
                           (lambda t, pa=pa_, T=Ttab: pa(t) @ T), page, None,
                           f"{lab}: tab {side} (outer)"))

    # ------------------------------------------- walls on angled strips
    @staticmethod
    def _lengths(text, default):
        out = []
        for tok in str(text or "").replace(";", ",").split(","):
            tok = tok.strip()
            if tok:
                try:
                    v = float(tok)
                except ValueError:
                    continue
                if v > 0.5:
                    out.append(v)
        return out or list(default)

    def _strips(self, m, lab):
        from .linkage import Plan
        host = self.placed.get(m["uid"])
        C = math.radians(float(m.get("phi_l", 60.0)))
        if not (5.0 <= math.degrees(C) <= 85.0 or 95.0 <= math.degrees(C) <= 175.0):
            self.warn(f"{lab}: the strips can't run square across the spine; using 60")
            C = math.radians(60.0)
        return Plan(self, host, C, float(m.get("x", 20.0)), float(m.get("width", 25.0)),
                    float(m.get("y", 60.0)))

    def _zigzag_lean(self, m, host):
        """Birmingham 47: the zig-zag's two outer creases leaning, mirrored
        about the centre one, so the walls no longer stand square. An end wall
        each side is hinged on its strip and a face runs from its leaning
        crease to the centre crease, which stays in the card's middle plane:
        a linkage with one way to move, solved opening by opening."""
        uid, lab = m["uid"], m["label"]
        lam = math.radians(max(-30.0, min(30.0, float(m.get("zz_lean", 0.0)))))
        C = math.radians(float(m.get("phi_l", 120.0)))
        x, w = float(m.get("x", 20.0)), float(m.get("width", 25.0))
        y0, h = float(m.get("y", 60.0)), float(m.get("height", 50.0))
        f = self._lengths(m.get("faces", ""), [30.0])[0]
        front = m.get("jut", "FRONT") == "FRONT"
        lean = h * math.tan(lam)  # (how far each crease's top comes in)
        if f <= x + 0.5:
            self.warn(f"{lab}: its faces are too narrow to reach the centre from the "
                      f"strips; skipped")
            return
        if f - lean < 3.0 or w + lean < 3.0:
            self.warn(f"{lab}: leaning that far, its creases run off the piece (less Lean, "
                      f"or a lower Height); skipped")
            return
        if m.get("bite"):
            self.warn(f"{lab}: no centre bite with leaning creases")
        k_top = (f - lean) / f  # (a face's top edge against its bottom one)

        def points(t, v):
            psi, by, bz, th = (float(c) for c in v)
            S, l, r, Y, nl, nr = host.dirs(t)
            Y = Y.normalized()
            Zm = (l + r + nl + nr).normalized()  # (up the card's middle plane)
            e = math.sin(C) * r + math.cos(C) * Y  # (along the strip, outwards)
            k = nr.cross(e)  # (in the page, square to the strip)
            up = math.cos(psi) * nr + math.sin(psi) * k
            A = S + x * r + y0 * Y
            At = A + h * up - lean * e
            B = S + (y0 + by) * Y + bz * Zm
            Bt = B + h * (math.cos(th) * Zm + math.sin(th) * Y)
            return A, At, B, Bt, e, up

        def resid(t, v):
            # the face flat: its top edge along its bottom one, which is f long
            A, At, B, Bt = points(t, v)[:4]
            off = At - Bt - k_top * (A - B)
            return np.array([off.x, off.y, off.z, (A - B).length - f])

        def solve(t, v0):
            v = np.array(v0, dtype=float)
            for _ in range(40):
                r0 = resid(t, v)
                if np.abs(r0).max() < 2e-5:
                    return v, True
                J = np.zeros((4, 4))
                for j in range(4):
                    d = np.zeros(4)
                    d[j] = 1e-3
                    J[:, j] = (resid(t, v + d) - resid(t, v - d)) / 2e-3
                step = np.linalg.lstsq(J, -r0, rcond=None)[0]
                n_ = np.abs(step).max()
                if n_ > 5.0:
                    step *= 5.0 / n_
                v = v + step
            return v, bool(np.abs(resid(t, v)).max() < 1e-3)

        # open flat: the centre crease near where a square one would stand
        reach = math.sqrt(f * f - x * x)
        v, ok = solve(180.0, (0.0, -reach if front else reach, 0.0, 0.0))
        if not ok or abs(v[0]) > 1.4 or abs(v[3]) > 1.4:
            self.warn(f"{lab}: it can't stand with the card flat (less Lean); skipped")
            return
        Ts = sorted(self.TABLE_T, reverse=True)
        table, jam, at_ = {}, None, 180.0
        for t in Ts:
            while at_ - t > 2.0 and jam is None:  # (in small steps, on one branch)
                at_ -= 2.0
                v2, ok = solve(at_, v)
                if ok and np.abs(v2 - v)[[0, 3]].max() < 0.4:
                    v = v2
                else:
                    jam = at_
            if jam is None:
                v2, ok = solve(t, v)
                if ok and np.abs(v2 - v)[[0, 3]].max() < 0.4:
                    v, at_ = v2, t
                else:
                    jam = t
            table[t] = v
        if table[Ts[0]][2] < -0.3:  # (the centre crease's foot, under the page)
            ok_t = next((t for t in Ts if table[t][2] >= -0.3), None)
            if ok_t is None:
                self.warn(f"{lab}: its centre would sit under the page at every opening; "
                          f"change Lean or Jut")
            else:
                self.warn(f"{lab}: holds the card from opening past about {ok_t:.0f} degrees "
                          f"(its centre would push under the page; less Lean lets it open "
                          f"further)")
        if jam is not None:
            self.warn(f"{lab}: jams closing past {jam:.0f} degrees (less Lean)")
        keys = sorted(table)
        cache = {}

        def v_at(t):
            t = min(max(t, keys[0]), keys[-1])
            got = cache.get(t)
            if got is None:
                got = table.get(t)
                if got is None:
                    i = max(0, min(len(keys) - 2, bisect.bisect_right(keys, t) - 1))
                    a_, b_ = keys[i], keys[i + 1]
                    u = (t - a_) / (b_ - a_)
                    got = solve(t, table[a_] + u * (table[b_] - table[a_]))[0]
                cache[t] = got
            return got

        def mirror(p):
            return Vector((-p.x, p.y, p.z))

        base = f"Link{uid}"
        piece = f"{base}.Z"
        self.add_piece(Piece(piece, lab, 1 + uid, (0.0, 0.0)))
        t_ = max(4.0, float(m.get("tab", 10.0)))
        ch = min(0.3 * t_, 0.25 * w)
        for tag, sx, page, lift in (("L", -1.0, host.p1, host.lift[0]),
                                    ("R", 1.0, host.p2, host.lift[1])):
            def side_points(t, left=sx < 0):
                A, At, B, Bt, e, up = points(t, v_at(t))
                if left:
                    A, At, e, up = mirror(A), mirror(At), mirror(e), mirror(up)
                return A, At, B, Bt, e, up

            def asm_wall(t, sx=sx, side_points=side_points):
                A, At, B, Bt, e, up = side_points(t)
                return frame(A, sx * e, up) @ Matrix.Translation((-sx * f, 0.0, 0.0))

            def asm_face(t, sx=sx, side_points=side_points):
                A, At, B, Bt, e, up = side_points(t)
                return frame(B, sx * (A - B), Bt - B)

            pa = self.panels[page].asm
            # the tab: flat on the page, out from the wall's foot away from
            # the faces
            A, At, B, Bt, e, up = side_points(180.0)
            out = Vector((0.0, 0.0, 1.0)).cross(e).normalized()
            if out.dot(B - A) > 0:
                out = -out
            foot = frame(A + Vector((0.0, 0.0, lift * TAB_LIFT)), sx * e, -out) @ \
                Matrix.Translation((-sx * f, 0.0, 0.0))
            Tt = pa(180.0).inverted() @ foot
            tp = [(sx * f, 0.0), (sx * (f + w), 0.0), (sx * (f + w - ch), -t_),
                  (sx * (f + ch), -t_)]
            self.add(Panel(f"{piece}{tag}.Tab", piece, "tab", [ccw(tp)],
                           (lambda t, pa=pa, M=Tt: pa(t) @ M), page, None, f"{lab}: tab {tag}"))
            hg = hinge_frame_2d((sx * f, 0.0), (sx, 0.0))
            wall = self.add(Panel(
                f"{piece}{tag}.Wall", piece, "panel",
                [ccw([(sx * f, 0.0), (sx * (f + w), 0.0), (sx * (f + w), h),
                      (sx * (f - lean), h)])], asm_wall, page,
                Hinge(pa(180.0).inverted() @ asm_wall(180.0) @ hg, hg, "TABLE"),
                f"{lab}: end wall {tag}"))
            hc = hinge_frame_2d((sx * f, 0.0), (-sx * lean, h))
            self.add(Panel(f"{piece}{tag}.Face", piece, "panel",
                           [ccw([(0.0, 0.0), (sx * f, 0.0), (sx * (f - lean), h), (0.0, h)])],
                           asm_face, wall.name, Hinge(hc, hc, "TABLE"), f"{lab}: face {tag}"))
        self.soft.add(frozenset((f"{piece}L.Face", f"{piece}R.Face")))
        self.line_frames[uid] = (piece, lambda q: q, None)

    def _zigzag(self, m, host):
        """Birmingham 45-48, zig-zag folds: a strip of walls, all its creases
        square to its bottom edge, glued only by its two end walls along
        sticking strips set at an angle to the spine. The walls in between
        zig-zag out from the strips to a centre crease on the spine's line."""
        from .linkage import build
        lab = m["label"]
        if abs(float(m.get("zz_lean", 0.0) or 0.0)) > 0.05:
            if host.is_spine and len(self._lengths(m.get("faces", ""), [30.0])) == 1:
                self._zigzag_lean(m, host)
                return
            self.warn(f"{lab}: leaning creases need one face a side, on the card's spine; "
                      f"made square")
        P = self._strips(m, lab)
        faces = self._lengths(m.get("faces", ""), [30.0])[:6]
        jut = 1.0 if m.get("jut", "FRONT") == "FRONT" else -1.0
        A = np.array(P.vA) - np.array((0.0, P.y0))
        tot = sum(faces)
        if tot <= abs(A[0]) + 0.5:
            self.warn(f"{lab}: its faces are too narrow to reach the centre from the "
                      f"strips; skipped")
            return
        # open flat: from the strip's inner end out to the centre crease,
        # zig-zagging on the way
        ey = A[1] - jut * math.sqrt(max(tot * tot - A[0] * A[0], 0.0)) * 0.85
        E = np.array((0.0, ey))
        names = [f"N{k}" for k in range(1, len(faces))]
        prev = "A.R"
        for k, n in enumerate(names):
            f = sum(faces[:k + 1]) / tot
            g = A + f * (E - A)
            dirv = (E - A) / max(np.linalg.norm(E - A), 1e-9)
            nrm = np.array((-dirv[1], dirv[0]))
            g = g + nrm * (0.35 * faces[k] * (1 if k % 2 == 0 else -1) * jut)
            P.add_free(n, (g[0], g[1] + P.y0))
            P.bar(prev, n + ".R", faces[k])
            prev = n + ".R"
        P.add_mid("E", ey + P.y0)
        P.bar(prev, "E", faces[-1])
        for w_ in P.run():
            self.warn(f"{lab}: {w_}")
        h = float(m.get("height", 50.0))
        right = ["A.R"] + [n + ".R" for n in names] + ["E"]
        left = ["B.L", "A.L"] + [n + ".L" for n in names]
        chain = left + ["E"] + [x for x in reversed(right[:-1])] + ["B.R"]
        pieces = [dict(key="Z", label="zig-zag", nodes=chain, heights=[h] * (len(chain) - 1),
                       glued=(True, True))]
        self.line_frames[m["uid"]] = (f"Link{m['uid']}.Z", lambda q: q, None)
        walls = build(self, m, host, P, pieces, lab, float(m.get("tab", 10.0)))
        # its centre crease takes other mechanisms, as a V-fold's does
        kL, kR = len(left) - 1, len(left)
        if m.get("bite"):
            self._zig_bites(m, walls, kL, kR, len(chain) - 1, h)
        nL, nR = f"Link{m['uid']}.Z{kL}", f"Link{m['uid']}.Z{kR}"
        if nL in self.panels and nR in self.panels:
            wl = walls[f"Z{kL}"]
            xE = wl["x0"] + wl["L"]
            hh = Host(self, nL, xE, 0.0, nR, xE, 0.0, f"{lab}: crease").finish()
            hh.trig = False
            hh.size = (faces[-1], h)
            hh.key = (m["uid"], "V")
            self.hosts[(m["uid"], "V")] = hh

    def _zig_bites(self, m, walls, kL, kR, n, h):
        """Bites in a zig-zag's creases: a wedge cut out of the top of the
        centre crease, or of the creases either side of it (one each side,
        mirrored), its edges stuck together. Each side's end is a facet
        creased off its wall, from the bite's point to the wall's far top
        corner, so the crease's top leans in."""
        from .geom import clip_halfplane
        lab = m["label"]
        uid = m["uid"]
        piece = f"Link{uid}.Z"
        b = float(m.get("bite_len", 20.0) or 20.0)
        d1 = max(1.0, min(40.0, float(m.get("bite_angle", 15.0))))
        if m.get("bite_at", "CENTRE") == "PAIR":
            pairs = [(kL - 1, kL), (kR, kR + 1)]
            if min(p[0] for p in pairs) < 1 or max(p[1] for p in pairs) > n - 2:
                self.warn(f"{lab}: a bite either side of the centre needs at least two "
                          f"faces each side; none cut")
                return
        else:
            pairs = [(kL, kR)]
        if not 3.0 <= b <= h - 3.0:
            b = max(3.0, min(b, h - 3.0))
            self.warn(f"{lab}: bite made {b:.0f} mm long to fit the walls")
        for j, (kl, kr) in enumerate(pairs):
            nl, nr = f"{piece}{kl}", f"{piece}{kr}"
            if nl not in self.panels or nr not in self.panels:
                continue
            wl, wr = walls[f"Z{kl}"], walls[f"Z{kr}"]
            xc = wr["x0"]
            O = (xc, h - b)
            facets, ends, rests = {}, {}, {}
            for sx, w, name in ((-1.0, wl, nl), (1.0, wr, nr)):
                far = w["x0"] if sx < 0 else w["x0"] + w["L"]
                E = (far, h)
                poly = [(w["x0"], 0.0), (w["x0"] + w["L"], 0.0), (w["x0"] + w["L"], h),
                        (w["x0"], h)]
                d = (E[0] - O[0], E[1] - O[1])
                nrm = (-d[1], d[0])
                if nrm[0] * (xc - O[0]) + nrm[1] * (h - O[1]) < 0:
                    nrm = (-nrm[0], -nrm[1])
                c = nrm[0] * O[0] + nrm[1] * O[1]
                f_ = clip_halfplane(poly, nrm, c)
                dk = (sx * math.sin(math.radians(d1)), math.cos(math.radians(d1)))
                ns = (dk[1] * sx, -dk[0] * sx)
                f_ = clip_halfplane(f_, ns, ns[0] * O[0] + ns[1] * O[1])
                rest = clip_halfplane(poly, (-nrm[0], -nrm[1]), -c)
                if len(f_) < 3 or len(rest) < 3:
                    self.warn(f"{lab}: no room for a bite; none cut")
                    return
                facets[sx], ends[sx], rests[name] = f_, (self.panels[name], E), rest
            for name, rest in rests.items():
                self.panels[name].polys = [rest]
            tag = "Bite" if len(pairs) == 1 else f"Bite{'LR'[j]}"
            self._muzzle(m, piece, self.panels[nl], self.panels[nr], O, (0.0, 1.0),
                         ends[-1.0], ends[1.0], polys=facets, dart_deg=d1,
                         names=(tag, "bite"), join=min(6.0, 0.25 * b))

    def _quads(self, m, host):
        """Birmingham 57, multiple quadrilaterals: a back zig-zag glued by its
        end walls to angled strips (strip end A, back crease D, centre E), a
        side piece each side from the strip's far end B to a front corner C
        and back to D, in line with the back's centre face, and a front strip
        from C across the spine (centre F). Quadrilateral ABCD's two ways
        round, from back crease to front corner, are made equal (the book's
        AB + BC = AD + DC) so it folds flat: B to C is worked out to suit."""
        from .linkage import build
        lab = m["label"]
        P = self._strips(m, lab)
        ad, de = (self._lengths(m.get("faces", ""), [16.0, 16.0]) + [16.0])[:2]
        cd = float(m.get("depth", 25.0))
        cf = float(m.get("front", 30.0))
        ab = P.w0
        bc = ad + cd - ab
        if bc < 3.0:
            self.warn(f"{lab}: the side piece's face to the strip comes out too short "
                      f"({bc:.0f} mm); make Side or the back's first face longer")
            return
        A = np.array(P.vA)
        Bv = np.array(P.vB)
        # the back zig-zag sits on the side the strips spread towards, the
        # front strip on the other
        sy = -1.0 if math.cos(P.C) > 0 else 1.0

        def layout(th):
            # open flat (the plan is then the page): D round A, E behind it on
            # the spine's line, C on past D in line with E
            D = A + ad * np.array((-math.cos(th), sy * math.sin(th)))
            if de < abs(D[0]):
                return None
            E = np.array((0.0, D[1] + sy * math.sqrt(de * de - D[0] * D[0])))
            u = (D - E) / max(np.linalg.norm(D - E), 1e-9)
            return D, E, D + u * cd
        best = None
        for i in range(1, 400):
            th = -0.5 * math.pi + math.pi * i / 400
            got = layout(th)
            if got is None:
                continue
            gap = abs(float(np.linalg.norm(got[2] - Bv)) - bc)
            if got[2][0] > 0 and (best is None or gap < best[0]):
                best = (gap, th)
        if best is None or best[0] > 5.0:
            self.warn(f"{lab}: these lengths can't make the quadrilateral; skipped")
            return
        lo, hi = best[1] - math.pi / 400, best[1] + math.pi / 400
        f = (lambda th: float(np.linalg.norm(layout(th)[2] - Bv)) - bc)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if layout(lo) is None or layout(mid) is None:
                break
            if (f(lo) > 0) == (f(mid) > 0):
                lo = mid
            else:
                hi = mid
        D, E, Cn = layout(0.5 * (lo + hi))
        if cf < Cn[0]:
            self.warn(f"{lab}: the front can't reach the centre; make Front longer")
            return
        F = (0.0, Cn[1] - sy * math.sqrt(max(cf * cf - Cn[0] * Cn[0], 0.0)))
        P.add_free("D", tuple(D))
        P.add_free("C", tuple(Cn))
        P.add_mid("E", E[1])
        P.add_mid("F", F[1])
        P.bar("A.R", "D.R", ad)
        P.bar("D.R", "E", de)
        P.bar("B.R", "C.R", bc)
        P.bar("C.R", "D.R", cd)
        P.bar("C.R", "F", cf)
        P.line("C.R", "D.R", "E")
        for w_ in P.run():
            self.warn(f"{lab}: {w_}")
        hb = float(m.get("height", 50.0))
        hs = float(m.get("back", 30.0))
        hf = float(m.get("img_h", 25.0))
        pieces = [
            dict(key="K", label="back", nodes=["B.L", "A.L", "D.L", "E", "D.R", "A.R", "B.R"],
                 heights=[hb] * 6, glued=(True, True)),
            dict(key="SL", label="left side", nodes=["B.L", "C.L", "D.L"], heights=[hs] * 2,
                 glued=(False, False), first=("K0", "B.L"), last=("K2", "D.L")),
            dict(key="SR", label="right side", nodes=["B.R", "C.R", "D.R"], heights=[hs] * 2,
                 glued=(False, False), first=("K5", "B.R"), last=("K3", "D.R")),
            dict(key="F", label="front", nodes=["C.L", "F", "C.R"], heights=[hf] * 2,
                 glued=(False, False), first=("SL0", "C.L"), last=("SR0", "C.R")),
        ]
        self.line_frames[m["uid"]] = (f"Link{m['uid']}.K", lambda q: q, None)
        walls = build(self, m, host, P, pieces, lab, float(m.get("tab", 10.0)))
        # the back's centre crease takes other mechanisms
        nL, nR = f"Link{m['uid']}.K2", f"Link{m['uid']}.K3"
        if nL in self.panels and nR in self.panels:
            xE = walls["K2"]["x0"] + walls["K2"]["L"]
            hh = Host(self, nL, xE, 0.0, nR, xE, 0.0, f"{lab}: back crease").finish()
            hh.trig = False
            hh.size = (de, hb)
            hh.key = (m["uid"], "V")
            self.hosts[(m["uid"], "V")] = hh
