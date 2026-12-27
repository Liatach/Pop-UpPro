"""V joints (two halves meeting on a crease) and the V-fold family built on
them: plain and asymmetric V-folds, arches, V-folds on top, fans, the hosts
along a V-fold's glue lines, and the mouth."""
import math

from mathutils import Matrix, Vector

from .base import (halfplanes, Hinge, Host, Panel, Piece, poly_area, T_MIN,
                   TAB_LIFT, unit2)
from .geom import Z, ccw, clean, clip_halfplane, frame, hinge_frame_2d, v3


class VFolds:
    """V joint and V-fold builders. Mixed into Model (model.py)."""

    # ---------------------------------------------------------------- V-fold
    def _crease_parts(self, J, t):
        t = max(t, T_MIN)
        host = J["host"]
        L, R = host.L(t), host.R(t)
        Lr, Rr = L.to_3x3(), R.to_3x3()
        uL = Lr @ Vector((J["uL"][0], J["uL"][1], 0))
        uR = Rr @ Vector((J["uR"][0], J["uR"][1], 0))
        nl, nr = Lr @ Z, Rr @ Z
        cl, cr = math.cos(J["aL"]), math.cos(J["aR"])
        G = uL.dot(uR)
        det = max(1.0 - G * G, 1e-12)
        ka = (cl - G * cr) / det
        kb = (cr - G * cl) / det
        base = ka * uL + kb * uR
        k2 = 1.0 - base.length_squared
        n = uL.cross(uR)
        if n.length < 1e-9:
            n = nl.copy()
        n.normalize()
        P3 = L @ Vector((0.0, J["y"], 0.0))
        return base, math.sqrt(max(k2, 0.0)), n, nl, nr, uL, uR, k2 > -1e-6, P3

    def crease(self, key, t):
        """Crease direction of a V joint (two fold lines through one point on a
        host fold, each half making a fixed angle with the crease).

        Two creases satisfy the angles; the paper stays on the branch that
        reaches into the gap between the host panels."""
        J = self.joints[key]
        sgn = self._branch.get(key)
        if sgn is None and "pref" in J:
            # floors rise into the stage, ceilings drop into it
            tr = min(90.0, 0.5 * self.tmax)
            base, k, n, nl, nr, *_ = self._crease_parts(J, tr)
            want = J["host"].L(tr).to_3x3() @ Vector((J["pref"][0], J["pref"][1], 0.0))
            sgn = max((1.0, -1.0), key=lambda s: (base + s * k * n).normalized().dot(want))
            self._branch[key] = sgn
        if sgn is None and J.get("rise"):
            # a 45 degree fold's crease either lies along its host's fold (the
            # paper flat on the host) or rises off it: take the one that rises
            base, k, n, nl, nr, *_ = self._crease_parts(J, self.t_ref)
            Yh = J["host"].dirs(self.t_ref)[3]
            sgn = min((1.0, -1.0), key=lambda s: abs((base + s * k * n).normalized().dot(Yh)))
            self._branch[key] = sgn
        if sgn is None:
            base, k, n, nl, nr, *_ = self._crease_parts(J, self.t_ref)
            want = nl + nr
            if J.get("gap") and self.normals_out(J["host"]):
                want = -want  # a host whose normals face out of its gap (a V-fold's crease)
            sgn = max((1.0, -1.0), key=lambda s: (base + s * k * n).normalized().dot(want))
            self._branch[key] = sgn
        base, k, n, nl, nr, uL, uR, ok, P3 = self._crease_parts(J, t)
        return (base + sgn * k * n).normalized(), uL, uR, ok, P3

    def vfold_crease(self, m, t):
        """Back-compatible: crease of a V-fold mechanism dict."""
        c, uL, uR, ok, _ = self.crease(f"VFold{m['uid']}", t)
        return c, uL, uR, ok

    def _bite_split(self, m, lab, shape, halves, GL, GR, Lc):
        """Birmingham 13-14: a "bite" (a wedge) taken out of the far end of
        the centre crease, its edges stuck together, sculpts the V-fold's
        end into a beak. Stiff paper can't curve, so each side's end is a
        facet creased off its half (straight across it from the bite's point,
        Bite Length down the crease, to its outer edge: the book's
        creases F)
        and the two meet along the bite's seam. Gives ({-1, 1: half
        outline}, {-1, 1: facet outline}, bite point, left and right crease
        ends) in the pattern, or None if this V-fold's shape can't take one."""
        if shape not in ("QUAD", "PANEL", "TRI", "BEAK_L", "BEAK_R", None) or \
                len(halves["L"]) != 1 or len(halves["R"]) != 1:
            self.warn(f"{lab}: a bite needs a plain V-fold or a beak; none cut")
            return None
        b = float(m.get("bite_len", 20.0) or 20.0)
        if not 3.0 <= b <= Lc - 3.0:
            b = max(3.0, min(b, Lc - 3.0))
            self.warn(f"{lab}: bite made {b:.0f} mm long to fit the crease")
        d1 = max(1.0, min(40.0, float(m.get("bite_angle", 15.0))))
        more = [(max(1.0, float(a)), max(0.0, min(60.0, float(c))))
                for a, c in (m.get("bite_more") or [])][:8]
        if not more:  # (0.86.0: even steps sharing Bite Length out)
            n = max(1, min(6, int(m.get("bite_steps", 1) or 1)))
            dk = max(0.0, min(40.0, float(m.get("bite_step_angle", 10.0))))
            more = [(b / n, dk)] * (n - 1)
        darts = [d1] + [c for _, c in more]  # (each step's turn from the one before)
        Lsteps = [a for a, _ in more]  # (step j's crease to step j+1's, along its seam)
        sides = {}  # -1 left half, 1 right: its geometric side and outline
        for key, poly, G in (("L", halves["L"][0], GL), ("R", halves["R"][0], GR)):
            sides[-1.0 if key == "L" else 1.0] = (1.0 if G[0] > 0 else -1.0, poly, G)
        steps = []
        Os = {k: (0.0, Lc - b) for k in sides}
        ups = {k: (0.0, 1.0) for k in sides}
        cum0 = 0.0  # (the previous seam's turn from the centre crease)
        out_h = {}
        for j, dd in enumerate(darts):
            cum = cum0 + math.radians(dd)
            last = j == len(darts) - 1
            st_ = dict(O=dict(Os), up=dict(ups), dart=dd, facets={}, ends={})
            for k, (sg, poly, G) in sides.items():
                O, up = Os[k], ups[k]
                # this step's crease: square to the line it carries on from
                # (the centre crease, then each step's seam), out to the half's
                # outer edge; beyond it, this step's facet
                if j == 0:
                    out_h[k] = [clip_halfplane(poly, (-up[0], -up[1]),
                                               -(up[0] * O[0] + up[1] * O[1]))]
                f_ = clip_halfplane(poly, up, up[0] * O[0] + up[1] * O[1])
                dirk = (sg * math.sin(cum), math.cos(cum))  # this step's seam
                if not last:  # up to the next step's crease
                    Ls = Lsteps[j]
                    On = (O[0] + Ls * dirk[0], O[1] + Ls * dirk[1])
                    f_ = clip_halfplane(f_, (-dirk[0], -dirk[1]),
                                        -(dirk[0] * On[0] + dirk[1] * On[1]))
                ns = (dirk[1] * sg, -dirk[0] * sg)  # (its normal, into the facet)
                f_ = clip_halfplane(f_, ns, ns[0] * O[0] + ns[1] * O[1])
                across = (sg * up[1], -sg * up[0])  # (square to up, towards the side)
                # its far end: where it leaves the half (its outer edge, or a
                # beak's slant to the crease's end)
                ts = []
                for i_ in range(len(poly)):
                    p0, p1 = poly[i_], poly[(i_ + 1) % len(poly)]
                    ex, ey = p1[0] - p0[0], p1[1] - p0[1]
                    den = across[0] * ey - across[1] * ex
                    if abs(den) < 1e-12:
                        continue
                    wx, wy = p0[0] - O[0], p0[1] - O[1]
                    tt = (wx * ey - wy * ex) / den
                    uu = (wx * across[1] - wy * across[0]) / den
                    if tt > 1e-6 and -1e-6 <= uu <= 1.0 + 1e-6:
                        ts.append(tt)
                if not ts:
                    f_ = []
                else:
                    tt = max(ts)
                    E = (O[0] + tt * across[0], O[1] + tt * across[1])
                if len(f_) < 3:
                    if j == 0:
                        self.warn(f"{lab}: no room for the bite; none cut")
                        return None
                    st_ = None
                    break
                if j and steps:
                    # this crease mustn't cross the one before inside the
                    # paper (the step's too short for its turn: no fold)
                    P0, E0 = steps[-1]["O"][k], steps[-1]["ends"][k]
                    a1 = (E[0] - O[0], E[1] - O[1])
                    a0 = (E0[0] - P0[0], E0[1] - P0[1])
                    den = a1[0] * a0[1] - a1[1] * a0[0]
                    if abs(den) > 1e-9:
                        w_ = (P0[0] - O[0], P0[1] - O[1])
                        s_ = (w_[0] * a0[1] - w_[1] * a0[0]) / den
                        if 1e-3 < s_ < 1.0 - 1e-3:
                            need = math.hypot(*a1) * math.tan(math.radians(dd))
                            self.warn(f"{lab}: bite step {j + 1}'s crease crosses step "
                                      f"{j}'s before the edge: make step {j + 1} at least "
                                      f"{need:.0f} mm long, or turn it less; cut to step "
                                      f"{j}")
                            return out_h, steps
                st_["facets"][k] = f_
                st_["ends"][k] = E
                if not last:
                    Os[k], ups[k] = On, dirk
            if st_ is None:
                self.warn(f"{lab}: the bite's steps run out of paper (they turn too far, "
                          f"or reach a beak's point); only {len(steps)} cut")
                break
            steps.append(st_)
            cum0 = cum
        return out_h, steps

    def _half(self, name, piece, polys, Ppat, gpiece, cpat, side, key, label):
        """One rigid half of a V joint. gpiece/cpat: glue line and crease
        directions from the V point in the half's own pattern."""
        J = self.joints[key]
        host = J["host"]
        L = side == "L"
        alpha, alpha_o = (J["aL"], J["aR"]) if L else (J["aR"], J["aL"])
        sa, ca = math.sin(alpha), math.cos(alpha)
        xp = (gpiece[1], -gpiece[0])
        sg = 1.0 if xp[0] * cpat[0] + xp[1] * cpat[1] > 0 else -1.0
        Fc = hinge_frame_2d(Ppat, gpiece)
        Fci = Fc.inverted()
        parent, Tp, g_page = ((host.p1, host.T1, J["uL"]) if L else (host.p2, host.T2, J["uR"]))
        Hp = Tp @ hinge_frame_2d((0.0, J["y"]), g_page)

        def asm(t):
            c, uL, uR, ok, P3 = self.crease(key, t)
            u = uL if L else uR
            e = sg * (c - ca * u) / sa
            return frame(P3, e, u) @ Fci

        other = host.p2 if L else host.p1
        uo = J["uR"] if L else J["uL"]
        return self.add(Panel(name, piece, "panel", polys, asm, parent,
                              Hinge(Hp, Fc, "SPHERICAL",
                                    dict(key=key, alpha=alpha, alpha_o=alpha_o, sigma=sg,
                                         other=other, uo=uo)),
                              label))

    def _pyramid_back(self, base, piece, lab, GL, GR, Q, t_):
        """The far two faces of a pyramid on a V (Birmingham 50). The V's two
        triangles are the glued faces; a face hinges off the sloping edge of
        each, and the two meet at the back, joined by a tab. Their shared
        corner is free: it's where the two faces' edges can still meet."""
        L, R = self.panels[f"{base}.HalfL"], self.panels[f"{base}.HalfR"]

        def at(p, x):
            return p @ Vector((x[0], x[1], 0.0))

        def corners(t):
            a, b = L.asm(t), R.asm(t)
            return at(a, GL), at(b, GR), at(a, Q), at(a, (0.0, 0.0))

        # as it stands at full opening: the fourth corner, on the page
        P1, P3, A, P0 = corners(self.tmax)
        P2 = P1 + P3 - P0
        s1, s3, e = (P2 - P1).length, (P2 - P3).length, (P2 - A).length

        def corner(t):
            P1, P3, A, P0 = corners(max(t, 0.5))  # (P1 and P3 meet when shut)
            d = (P3 - P1).length
            ex = (P3 - P1) / d
            i = ex.dot(A - P1)
            ey = (A - P1 - i * ex).normalized()
            ez = ex.cross(ey)
            j = ey.dot(A - P1)
            x = (s1 * s1 - s3 * s3 + d * d) / (2.0 * d)
            y = (s1 * s1 - e * e + i * i + j * j) / (2.0 * j) - (i / j) * x
            z = math.sqrt(max(0.0, s1 * s1 - x * x - y * y))
            if ez.dot(P0 - P1) > 0:
                z = -z
            return P1 + x * ex + y * ey + z * ez, (P1, P3, A)

        def net(G, far):
            """The free corner in the pattern: e from the apex, far from the
            glued edge's end, away from the V point."""
            d = Vector((G[0] - Q[0], G[1] - Q[1]))
            D = d.length
            x = (e * e - far * far + D * D) / (2.0 * D)
            h = math.sqrt(max(0.0, e * e - x * x))
            u = d / D
            n = Vector((-u.y, u.x))
            if n.dot(Vector((-Q[0], -Q[1]))) > 0:
                n = -n
            p = Vector((Q[0], Q[1])) + x * u + h * n
            return (p.x, p.y)

        def flat(o, x, y):
            """Frame of a flat triangle: at o, x along o to x, y towards y."""
            return frame(o, x - o, y - o)

        faces = {}
        for side, G, far, half in (("L", GL, s1, L), ("R", GR, s3, R)):
            F = net(G, far)
            pat = flat(Vector((Q[0], Q[1], 0)), Vector((G[0], G[1], 0)),
                       Vector((F[0], F[1], 0))).inverted()

            def asm(t, pat=pat, left=side == "L"):
                P2, (P1, P3, A) = corner(t)
                return flat(A, P1 if left else P3, P2) @ pat

            hf = hinge_frame_2d(G, (Q[0] - G[0], Q[1] - G[1]))
            poly = ccw([G, Q, F])
            faces[side] = (self.add(Panel(f"{base}.Back{side}", piece, "panel", [poly], asm,
                                          half.name, Hinge(hf, hf, "TABLE"),
                                          f"{lab}: back face")), F)
        # a tab along the left back face's free edge, inside the right one
        (bl, FL), (br, _FR) = faces["L"], faces["R"]
        q, f = Vector((Q[0], Q[1], 0)), Vector((FL[0], FL[1], 0))
        u = (f - q).normalized()
        out = Vector((-u.y, u.x, 0))
        if out.dot(Vector((GL[0], GL[1], 0)) - q) > 0:
            out = -out
        t_ = min(t_, 0.3 * (f - q).length)
        a, b = q + u * t_, f - u * t_
        poly = ccw([(q.x, q.y), (f.x, f.y), ((b + out * t_).x, (b + out * t_).y),
                    ((a + out * t_).x, (a + out * t_).y)])
        pat = flat(q, f, q + out).inverted()

        def asm_tab(t):
            P2, (P1, P3, A) = corner(t)
            return flat(A, P2, P3) @ pat

        self.add(Panel(f"{base}.BackTab", piece, "tab", [poly], asm_tab, br.name, None,
                       f"{lab}: tab joining the back"))
        self.soft.add(frozenset((bl.name, br.name)))

    def _vfold(self, m, host):
        uid = m["uid"]
        lab = m["label"]
        H = self.H
        yP = float(m["y"])
        if m.get("on_top"):
            # at the very top of the lifting piece's crease
            lift = next((x for x in self.mechs if x["uid"] == m.get("host")), None)
            if lift is not None and lift.get("type") == "VFOLD":
                yP = float(lift["height"])
        if m.get("shape") == "PYRAMID":
            # four equal triangles: the base side along each glue line, the
            # edge up the crease; the piece's angle follows from the two
            s_, l_ = float(m["glue"]), float(m["height"])
            if s_ > 1.6 * l_:
                self.warn(f"{lab}: a base {s_:.0f} mm a side needs edges longer than "
                          f"{s_ / 1.6:.0f} mm")
                l_ = s_ / 1.6
            beta = math.degrees(math.acos(0.5 * s_ / l_))
            m = dict(m, height=l_, alpha_l=beta, alpha_r=beta, glue_r=s_)
        phl, phr = math.radians(m["phi_l"]), math.radians(m["phi_r"])
        all_, alr = math.radians(m["alpha_l"]), math.radians(m["alpha_r"])
        g, Lc, t_ = float(m["glue"]), float(m["height"]), float(m["tab"])
        # an asymmetric V-fold can glue down along different lengths each side
        gs = {"L": g, "R": float(m.get("glue_r", g) or g)}
        base = f"VFold{uid}"
        piece = base
        if math.sin(all_) < 1e-3 or math.sin(alr) < 1e-3:
            self.warn(f"{lab}: piece angle must be between 0 and 180 degrees")
            return
        # art tile: the V point sits low in the tile, the halves rise above it
        self.add_piece(Piece(piece, lab, m["slot"] if "slot" in m else 1 + uid, (0.0, 0.3 * 297.0)))
        if not (0 <= yP <= H) and not m.get("free_y"):
            self.warn(f"{lab}: the V point is off the card")

        uLf = (-math.sin(phl), math.cos(phl))
        uRf = (math.sin(phr), math.cos(phr))
        # flip: the net drawn mirrored, so the printed side of each half
        # faces the other half (a stage set's background, seen from inside)
        fl = -1.0 if m.get("flip") else 1.0
        uLp = (-fl * math.sin(all_), math.cos(all_))
        uRp = (fl * math.sin(alr), math.cos(alr))
        self.joints[base] = dict(host=host, y=yP, uL=uLf, uR=uRf, aL=all_, aR=alr)
        if m.get("pref"):
            self.joints[base]["pref"] = m["pref"]

        # Pattern: crease along +Y' from P' = (0, 0); halves either side.
        GL = (gs["L"] * uLp[0], gs["L"] * uLp[1])
        GR = (gs["R"] * uRp[0], gs["R"] * uRp[1])
        Q = (0.0, Lc)
        shape = m.get("shape", "QUAD")
        # beak: a triangle to the crease's end; panel: a four-sided half.
        # Either side can be either (beak on one side, panel on the other)
        if shape == "FAN":
            self._fan(m, host, base, piece, lab, yP, uLf, Lc, t_)
            return
        if shape == "ZIGZAG":
            self._zigzag(m, host)
            return
        if shape in ("TRI", "BEAK_L", "PYRAMID"):
            halfL = [(0, 0), Q, GL]
        else:
            halfL = [(0, 0), Q, (GL[0], GL[1] + Lc), GL]
        if shape in ("TRI", "BEAK_R", "PYRAMID"):
            halfR = [(0, 0), GR, Q]
        else:
            halfR = [(0, 0), GR, (GR[0], GR[1] + Lc), Q]
        if shape == "M":
            # Birmingham 28-29: each half stops at a bend in its glue line,
            # where a crease (D) and crease H fan out; the half is the part
            # inside crease D
            Lh = float(m.get("m_outer_h", 40.0))
            mg = self._mgeom(m)
            halves_m = {}
            for sd, up in (("L", uLp), ("R", uRp)):
                P_, k2, _, _ = mg(up, gs[sd])
                T1_ = P_ + k2 * Lh
                halves_m[sd] = [[(0.0, 0.0), P_[:], T1_[:]], [(0.0, 0.0), T1_[:], (0.0, Lc)]]
            halfL, halfR = halves_m["L"], halves_m["R"]
        b_ = float(m.get("top_below", 0.0) or 0.0) if m.get("on_top") else 0.0
        if b_ > 0:
            # Birmingham 21: the top piece carries on below the join, down its
            # crease (D) past the lifting piece's point
            halfL = [(0.0, -b_), Q] + [p_ for p_ in halfL[2:-1]] + [GL, (GL[0], GL[1] - b_)] \
                if shape not in ("TRI", "BEAK_L") else [(0.0, -b_), Q, GL, (GL[0], GL[1] - b_)]
            halfR = [(0.0, -b_), (GR[0], GR[1] - b_), GR] + \
                ([(GR[0], GR[1] + Lc)] if shape not in ("TRI", "BEAK_R") else []) + [Q]
        FcL = hinge_frame_2d((0, 0), uLp)
        FcR = hinge_frame_2d((0, 0), uRp)
        # glued away from the spine (Birmingham 18-20): the glue lines still
        # meet at the fold, the tabs start further out along them, and the
        # piece is cut away in an arch between them
        off = {"L": float(m.get("glue_from", 0.0) or 0.0),
               "R": float(m.get("glue_from_r", m.get("glue_from", 0.0)) or 0.0)}
        for sd in ("L", "R"):
            if off[sd] > gs[sd] - 3.0:
                off[sd] = max(0.0, gs[sd] - 3.0)
                self.warn(f"{lab}: tabs start past the end of their glue line; shortened")
        halves = {"L": halfL if shape == "M" else [halfL],
                  "R": halfR if shape == "M" else [halfR]}
        if off["L"] > 0 or off["R"] > 0:
            ah = float(m.get("arch", 0.0) or 0.0) or max(off["L"], off["R"])
            ah = min(ah, Lc - 3.0)
            how = m.get("arch_shape", "STRAIGHT")
            for sd, up in (("L", uLp), ("R", uRp)):
                c0 = off[sd]
                if c0 <= 0:
                    continue
                halves[sd] = self._arch_cut(halves[sd][0], ah, c0, up, how)
        halfL, halfR = halves["L"], halves["R"]
        bite = self._bite_split(m, lab, shape, halves, GL, GR, Lc) if m.get("bite") else None
        if bite is not None:
            halfL, halfR = bite[0][-1.0], bite[0][1.0]

        # Tabs: fold flat onto the host along the glue line, inside or outside
        bis = Vector((uLf[0] + uRf[0], uLf[1] + uRf[1], 0))
        if bis.length < 1e-6:
            bis = Vector((0, 1, 0))
        inside = m.get("tab_side", "IN") == "IN"
        tabs = []
        for side, uf, up, Fc, sigma in (("L", uLf, uLp, FcL, fl), ("R", uRf, uRp, FcR, -fl)):
            Xc = Vector((up[1], -up[0], 0))  # pattern X of the hinge frame
            s2 = -sigma * Xc  # tab side in the pattern (away from the half)
            q = Vector((uf[1], -uf[0], 0))
            if (q.dot(bis) > 0) != inside:
                q = -q
            lift = host.lift[0 if side == "L" else 1]
            # Tab pattern -> virtual page: Y'(up) -> uf, X' -> -sigma * q
            T = frame(Vector((0, yP, lift * TAB_LIFT)), -sigma * q,
                      Vector((uf[0], uf[1], 0))) @ Fc.inverted()
            gp = (gs[side] * up[0], gs[side] * up[1])
            c0 = off[side]
            ins = min(0.5 * t_, 0.3 * (gs[side] - c0))
            if c0 > 0:  # glued away from the spine: the tab starts c0 out
                cp = (c0 * up[0], c0 * up[1])
                poly = [cp, gp,
                        (gp[0] + t_ * s2.x - ins * up[0], gp[1] + t_ * s2.y - ins * up[1]),
                        (cp[0] + t_ * s2.x + ins * up[0], cp[1] + t_ * s2.y + ins * up[1])]
            else:
                poly = [(0, 0), gp,
                        (gp[0] + t_ * s2.x - ins * up[0], gp[1] + t_ * s2.y - ins * up[1]),
                        (t_ * s2.x, t_ * s2.y)]
            # stay on this side of the fold: virtual x <= -gap (left), >= gap (right)
            sgn = -1.0 if side == "L" else 1.0
            n2 = (sgn * T[0][0], sgn * T[0][1])
            poly = clip_halfplane(poly, n2, 0.5 - sgn * T[0][3])
            tabs.append([side, poly, T, s2 + 0.5 * Vector((up[0], up[1], 0))])
        # keep the two tabs apart where they meet at the V point
        sep = tabs[0][3] - tabs[1][3]
        if sep.length > 1e-6:
            sep.normalize()
            tabs[0][1] = clip_halfplane(tabs[0][1], (sep.x, sep.y), 0.4)
            tabs[1][1] = clip_halfplane(tabs[1][1], (-sep.x, -sep.y), 0.4)

        self._half(f"{base}.HalfL", piece, halfL, (0, 0), uLp, (0, 1), "L", base,
                   f"{lab}: left half")
        self._half(f"{base}.HalfR", piece, halfR, (0, 0), uRp, (0, 1), "R", base,
                   f"{lab}: right half")
        self.match_lift(f"{base}.HalfL", f"{base}.HalfR")
        if shape == "PYRAMID":
            self._pyramid_back(base, piece, lab, GL, GR, Q, t_)
        if int(m.get("rev_n", 0) or 0) > 0:
            if shape not in ("QUAD", "TRI", "BEAK_L", "BEAK_R") or bite is not None or \
                    m.get("lines") or int(m.get("vpleats", 0) or 0) > 0:
                self.warn(f"{lab}: reverse-fold tiers go on a plain V-fold (panels or beak; "
                          f"no bite, drawn lines or 45° pleats); none folded")
            else:
                self._tiers(m, base, piece, lab)
        on_top = bool(m.get("on_top"))
        for side, poly, T, _ in tabs:
            parent, Tp = (host.p1, host.T1) if side == "L" else (host.p2, host.T2)
            pa = self.panels[parent].asm
            Tpat = Tp @ T
            up = uLp if side == "L" else uRp
            if on_top and self._top_tabs(m, base, side, parent, Tpat, up, gs[side], t_):
                continue
            self.add(Panel(f"{base}.Tab{side}", piece, "tab", [poly],
                           (lambda t, pa=pa, T=Tpat: pa(t) @ T), parent, None,
                           f"{lab}: tab {side}"))

        if bite is not None:
            hl, hr = self.panels.get(f"{base}.HalfL"), self.panels.get(f"{base}.HalfR")
            n_ = max(1, len(bite[1]))
            for j, st_ in enumerate(bite[1]):
                if hl is None or hr is None:
                    break
                tag = "Bite" if j == 0 else f"Bite{j + 1}"
                self._muzzle(m, piece, hl, hr, st_["O"], st_["up"],
                             (hl, st_["ends"][-1.0]), (hr, st_["ends"][1.0]),
                             polys=st_["facets"], dart_deg=st_["dart"],
                             names=(tag, "bite" if j == 0 else f"bite step {j + 1}"),
                             join=min(6.0, 0.25 * float(m.get("bite_len", 20.0) or 20.0) / n_))
                hl, hr = self.panels.get(f"{base}.{tag}L"), self.panels.get(f"{base}.{tag}R")
        self.line_frames[uid] = (piece, lambda q: q, None)
        halves = [f"{base}.HalfL", f"{base}.HalfR"]
        doors = self._door_lines(piece, halves, True)
        if m.get("lines") or doors:
            from .folds import build as fold_build, expand
            fold_build(self, piece, halves, lab, expand(m.get("lines")) + doors, base,
                       float(m.get("pleat", 0.0) or 0.0))

        self._vfold_hosts(uid, base, host, yP, (gs["L"], gs["R"]), Lc, (uLf, uRf), (uLp, uRp))
        if int(m.get("vpleats", 0) or 0) > 0:
            if shape not in ("QUAD", "TRI", "BEAK_L", "BEAK_R") or bite is not None or \
                    m.get("flip") or off["L"] > 0 or off["R"] > 0 or on_top:
                self.warn(f"{lab}: 45° pleats go on a plain V-fold (panels or beak, no bite, "
                          f"glued from the spine); none folded")
            else:
                self._vpleats(m, base, piece, lab, Lc, {"L": GL, "R": GR})
        if shape == "M":
            self._mfold_outer(m, host, base, piece, lab, yP, (uLf, uRf), (uLp, uRp), gs, Lc, t_)

        tears = [s for s in self.samples if not self.crease(base, s)[3]]
        if tears:
            self.warn(f"{lab}: tears if opened past {min(tears):.0f} degrees (pointing "
                      f"forward, make each piece angle at least its glue angle; or turn on "
                      f"Fold Flat)")

    def _vpleats(self, m, base, piece, lab, Lc, G):
        """Jack in the box style 45 degree pleats up a V-fold's crease. Each
        pleat is a pair of parallel chevron creases across both halves, a
        band (Pleat Depth) apart: stiff paper can only bend a V at a chevron
        by turning the V inside out, so the band between the two is turned
        inside out (the jack's chest) and above it the V is the right way
        round again, parallel and stepped. Pointing down (V, Back) the part
        above steps back into the V as the card closes; pointing up
        (Forward) it steps out towards you. At each chevron the V-fold above is a V-fold of its
        own glued along it on the one below, its crease the next one's fold."""
        n = max(0, min(8, int(m.get("vpleats", 0) or 0)))
        E = math.radians(max(20.0, min(70.0, float(m.get("vpleat_angle", 45.0) or 45.0))))
        sE, cE = math.sin(E), math.cos(E)
        y0 = float(m.get("vpleat_from", 20.0) or 20.0)
        gap = max(2.0, float(m.get("vpleat_gap", 15.0) or 15.0))
        band = max(1.0, float(m.get("vpleat_depth", 6.0) or 6.0))
        fwd = list(m.get("vpleat_fwd") or [])
        hl, hr = f"{base}.HalfL", f"{base}.HalfR"
        if hl not in self.panels or hr not in self.panels:
            return
        if band > gap - 1.0:
            band = max(1.0, gap - 1.0)
            self.warn(f"{lab}: pleat depth made {band:.0f} mm to fit between the pleats")
        orig = {"L": list(self.panels[hl].polys), "R": list(self.panels[hr].polys)}
        reach = max(abs(q[0]) for sd in orig for poly in orig[sd] for q in poly)
        ups, ys, tags = [], [], []  # (each chevron: its direction, point, name)
        for j in range(n):
            y = y0 + j * gap
            u = -1.0 if (j < len(fwd) and fwd[j]) else 1.0  # (V: back; up: forward)
            if not 1.0 < y < Lc - band - 1.0:
                self.warn(f"{lab}: pleat {j + 1} is off the crease's end; left out")
                break
            if ups and ups[-1] > 0 > u and (y - ys[-1]) / 2.0 * sE / cE < reach - 1e-6:
                # (a V then an upturned one: their creases cross on the halves)
                need = 2.0 * reach * cE / sE + band
                self.warn(f"{lab}: pleat {j + 1} (forward) crosses pleat {j} (back): space "
                          f"them at least {need:.0f} mm apart; left out")
                break
            for k_, yk in enumerate((y, y + band)):
                ups.append(u)
                ys.append(yk)
                tags.append((j + 1, k_))
        if not ys:
            return

        def above(j, sg):  # (n, d): the part above chevron j on side sg is n.p >= d
            g = (sg * sE, ups[j] * cE)
            nv = (-g[1], g[0])
            if nv[1] < 0:
                nv = (-nv[0], -nv[1])
            return nv, nv[1] * ys[j]

        def part(sd, lo, hi):
            sg = -1.0 if sd == "L" else 1.0
            out = []
            for poly in orig[sd]:
                q = list(poly)
                if lo is not None:
                    nv, d = above(lo, sg)
                    q = clip_halfplane(q, nv, d)
                if hi is not None and len(q) >= 3:
                    nv, d = above(hi, sg)
                    q = clip_halfplane(q, (-nv[0], -nv[1]), -d)
                if len(q) >= 3 and abs(poly_area(q)) > 0.5:
                    out.append(q)
            return out

        # the first pleat must clear the glue line (its foot stays whole)
        for sd, sg in (("L", -1.0), ("R", 1.0)):
            nv, d = above(0, sg)
            if nv[0] * G[sd][0] + nv[1] * G[sd][1] > d + 1e-6:
                self.warn(f"{lab}: the first pleat crosses the glue line: start it further "
                          f"up the crease; none folded")
                return
        for sd, h in (("L", hl), ("R", hr)):
            self.panels[h].polys = [ccw(q) for q in part(sd, None, 0)]
        prev = (hl, hr)
        n0 = len(self.order)
        keys = []
        self.vpleat_parts[m["uid"]] = parts = []
        for j, y in enumerate(ys):
            pj, k_ = tags[j]
            T = Matrix.Identity(4)
            hj = Host(self, prev[0], 0.0, 0.0, prev[1], 0.0, 0.0,
                      f"{lab}: crease below pleat {pj}" if k_ == 0 else
                      f"{lab}: pleat {pj}'s band", T, T.copy()).finish()
            hj.trig = False
            nm = f"Pl{pj}" if k_ == 0 else f"Up{pj}"
            key = f"{base}.{nm}"
            a_ = E if ups[j] > 0 else math.pi - E
            self.joints[key] = dict(host=hj, y=y, uL=(-sE, ups[j] * cE), uR=(sE, ups[j] * cE),
                                    aL=a_, aR=a_, rise=True)
            keys.append(key)
            names = []
            what = f"pleat {pj}'s band" if k_ == 0 else f"above pleat {pj}"
            for sd, sg in (("L", -1.0), ("R", 1.0)):
                polys = part(sd, j, j + 1 if j + 1 < len(ys) else None)
                if not polys:
                    self.warn(f"{lab}: pleat {pj} leaves no paper above it; stopped")
                    break
                names.append(self._half(
                    f"{key}{sd}", piece, polys, (0.0, y), (sg * sE, ups[j] * cE),
                    (0.0, 1.0), sd, key,
                    f"{lab}: {'left' if sd == 'L' else 'right'} half, {what}").name)
            if len(names) < 2:
                break
            self.match_lift(*names)
            parts.append((pj, k_, y, names[0], names[1]))
            # its crease a fold of its own for other mechanisms (picked by
            # where they sit up the V-fold's crease): pattern = its coordinates
            hp = Host(self, names[0], 0.0, 0.0, names[1], 0.0, 0.0,
                      f"{lab}: crease {what}", T.copy(), T.copy()).finish()
            hp.trig = False
            hp.key = (m["uid"], f"V{nm}")
            self.hosts[hp.key] = hp
            prev = tuple(names)
        for name in self.order[n0:]:
            hg = self.panels[name].hinge
            if hg is not None and hg.kind in ("LINEAR", "SPHERICAL", "EXPR"):
                hg.kind = "TABLE"  # (on folds that don't open evenly with the card)
        for k in keys:
            if any(not self.crease(k, s)[3] for s in self.samples):
                self.warn(f"{lab}: its 45° pleats tear on this V-fold")
                break

    @staticmethod
    def _arch_cut(half, ah, c0, up, how):
        """A V-fold half with the arch between its tab start (c0 out along the
        glue line, direction up) and the crease (ah up it) cut away: convex
        pieces."""
        A = Vector((c0 * up[0], c0 * up[1]))
        B = Vector((0.0, ah))
        if how == "STRAIGHT":
            n = Vector((-(B - A).y, (B - A).x))
            if n.dot(-B) > 0:  # (pointing away from the V point)
                n = -n
            cut = clip_halfplane(half, (n.x, n.y), n.dot(B))
            return [cut] if len(cut) >= 3 else []
        e_c, e_g = Vector((0.0, ah)), Vector((c0 * up[0], c0 * up[1]))
        pts = []
        N = 16
        if how == "BOX":
            # (square: straight up from the tab start, then straight across)
            pts = [A, A + e_c, B]
        for i in range(N + 1 if how != "BOX" else 0):
            s_ = 0.5 * math.pi * i / N
            if how == "POINTED":
                # a gothic arch: rising from the tab start, curving in to a
                # point on the crease
                u_ = i / N
                K = A + 0.75 * e_c
                p = (1 - u_) ** 2 * A + 2 * (1 - u_) * u_ * K + u_ * u_ * B
            else:
                k = 1.0 if how == "ROUND" else 0.2  # SQUARE: a rounded square
                c, sn = max(0.0, math.cos(s_)), max(0.0, math.sin(s_))
                p = e_g * (c ** k) + e_c * (sn ** k)
            pts.append(p)
        # the half with its corner at the V point swapped for the arch, then
        # cut into even triangles (not a fan of slivers from one corner)
        h0 = [Vector(q) for q in half]
        i0 = min(range(len(h0)), key=lambda i: h0[i].length)
        if h0[i0].length > 1e-4:
            return [half]
        # (the arch resampled evenly, about as fine as the triangles: a long
        # thin one where short arch steps meet a coarse grid otherwise)
        hq = max(3.0, math.sqrt(abs(poly_area(half))) / 6.0)
        if how != "BOX":
            cum = [0.0]
            for a_, b_ in zip(pts, pts[1:]):
                cum.append(cum[-1] + (b_ - a_).length)
            m_ = max(6, int(round(cum[-1] / (0.8 * hq))))
            res = []
            j = 0
            for k in range(m_ + 1):
                d_ = cum[-1] * k / m_
                while j < len(cum) - 2 and cum[j + 1] < d_:
                    j += 1
                seg = max(cum[j + 1] - cum[j], 1e-9)
                res.append(pts[j].lerp(pts[j + 1], (d_ - cum[j]) / seg))
            pts = res
        prv = h0[i0 - 1]
        # (from the corner before it round to the one after: the arch from
        # its crease end when the one before is up the crease)
        arc = list(reversed(pts)) if abs(prv.x) < 1e-4 else list(pts)
        ring = h0[:i0] + arc + h0[i0 + 1:]
        ring = clean([q[:] for q in ring])
        if len(ring) < 3 or abs(poly_area(ring)) < 1.0:
            return [half]
        from .geom import quality_tris
        return quality_tris(ring, hq)

    @staticmethod
    def _hull(pts):
        """Convex hull, anticlockwise."""
        pts = sorted(set((round(x, 7), round(y, 7)) for x, y in pts))
        if len(pts) < 3:
            return pts

        def cr(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        lo, hi = [], []
        for q in pts:
            while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 1e-12:
                lo.pop()
            lo.append(q)
        for q in reversed(pts):
            while len(hi) >= 2 and cr(hi[-2], hi[-1], q) <= 1e-12:
                hi.pop()
            hi.append(q)
        return lo[:-1] + hi[:-1]

    def _top_tabs(self, m, base, side, parent, Tpat, up, g, depth):
        """A V-fold on top of a V-fold (Birmingham 21-22): the lifting piece's
        top is cut to a point along the glue lines, and its own tabs (A) fold
        over them and stick under the top piece. False: not on a V-fold's
        half, so the top piece keeps its usual tabs."""
        import re
        lab = m["label"]
        if not re.fullmatch(r"VFold\d+\.Half[LR]", parent):
            if side == "L":
                self.warn(f"{lab}: On Top stands on a V-fold's crease; usual tabs")
            return False
        P = self.panels[parent]
        # the glue line, in the lifting piece's pattern
        a0 = (Tpat @ Vector((0.0, 0.0, 0.0))).to_2d()
        a1 = (Tpat @ Vector((g * up[0], g * up[1], 0.0))).to_2d()
        u = (a1 - a0).normalized()
        n = Vector((-u.y, u.x))
        V = Vector((0.0, 0.0))  # the lifting piece's V point
        if n.dot(V - a0) > 0:
            n = -n  # (pointing out, away from the lifting piece)
        cx = sum(q[0] for poly in P.polys for q in poly)
        sx = 1.0 if cx > 0 else -1.0
        if u.y > 0.02 and u.x * sx > 0 and P.polys:
            # Birmingham 22: the lines rise from the crease's top, so the top
            # is a V. The half's outer side grows up to meet its line
            xo = max(abs(q[0]) for poly in P.polys for q in poly)
            Pe = a0 + u * (abs(xo - abs(a0.x)) / max(abs(u.x), 1e-9))
            k = max(range(len(P.polys)), key=lambda i: max(
                (abs(q[0]), q[1]) for q in P.polys[i]))
            P.polys[k] = self._hull(list(P.polys[k]) + [Pe[:]])
        # how far along the line the lifting piece reaches
        reach = 0.0
        for poly in P.polys:
            for i in range(len(poly)):
                p_, q_ = Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])
                d = q_ - p_
                den = u.x * d.y - u.y * d.x
                if abs(den) < 1e-9:
                    continue
                w = p_ - a0
                s_ = (w.x * d.y - w.y * d.x) / den
                r_ = (w.x * u.y - w.y * u.x) / den
                if -1e-6 <= r_ <= 1.0 + 1e-6:
                    reach = max(reach, s_)
        if reach < 3.0:
            self.warn(f"{lab}: the glue lines miss the lifting piece; usual tabs")
            return False
        # the lifting piece's top, cut to the glue lines
        cuts = [clip_halfplane(q, (-n.x, -n.y), -n.dot(a0)) for q in P.polys]
        def dedupe(q):
            out = []
            for p_ in q:
                if not out or (abs(p_[0] - out[-1][0]) + abs(p_[1] - out[-1][1])) > 1e-4:
                    out.append(p_)
            while len(out) > 1 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) \
                    <= 1e-4:
                out.pop()
            return out
        cuts = [clean(ccw(dedupe(q))) for q in cuts if len(q) >= 3 and abs(poly_area(q)) > 1e-6]
        cuts = [q for q in cuts if len(q) >= 3]
        if not cuts:
            return False
        P.polys = cuts
        L = min(g, reach)
        b1 = a0 + u * L
        ins = min(0.5 * depth, 0.3 * L)
        tab = [a0[:], b1[:], (b1 + n * depth - u * ins)[:], (a0 + n * depth + u * ins)[:]]
        # keep clear of the lifting piece's own crease (x = 0 in its pattern)
        sg = 1.0 if cx > 0 else -1.0
        tab = clip_halfplane(tab, (sg, 0.0), 0.4)
        half = self.panels[f"{base}.Half{side}"]
        # and on the top piece: inside its half
        for hp in half.polys[:1]:
            over = ccw([(Tpat @ v3(q)).to_2d()[:] for q in hp])
            for nn, dd in halfplanes(over):
                tab = clip_halfplane(tab, nn, dd + 0.3 * math.hypot(*nn))
        tab = clean(tab) if len(tab) >= 3 else tab
        if len(tab) < 3 or abs(poly_area(tab)) < 1.0:
            return False
        Ti = Tpat.inverted()
        self.add(Panel(f"{base}.TopTab{side}", P.piece, "tab", [tab],
                       (lambda t, ha=half.asm, T=Ti: ha(t) @ T), half.name, None,
                       f"{lab}: tab A {side} (on the lifting piece)"))
        self.top_cut.add(parent)
        return True

    def _fan(self, m, host, base, piece, lab, yP, uLf, R_, t_):
        """A pleated fan: a row of small V-folds side by side, sharing their
        glue lines. Its paper spans Spread degrees, more than the gap between
        its two glued edges ever is, so the pleats are what make it fit: the
        valleys lie evenly across the plane of the two glue lines, each ridge
        stands out of it just far enough for its two sectors to reach. Shut,
        every sector lies flat against the next; open, it fans out, and never
        quite flat (there's more paper than room)."""
        N = max(1, int(m.get("fan_pleats", 3)))
        Phi = math.radians(float(m.get("fan_spread", 180.0)))
        d = 0.5 * Phi / N  # each sector's angle at the V point
        E = math.radians(float(m.get("fan_stand", 60.0)))  # how far the middle stands
        J = self.joints[base]
        tr = self.t_ref
        _b, _k, n0, nl0, nr0, uL0, uR0, _ok, _P = self._crease_parts(J, tr)
        want = nl0 + nr0
        if J.get("gap") and self.normals_out(host):
            want = -want
        sn = 1.0 if uL0.cross(uR0).dot(want) >= 0 else -1.0
        cache = {}
        tight = []
        # Stand: the middle's rise out of the glue lines' plane, fully open
        x0 = 0.5 * math.acos(max(-1.0, min(1.0, self._crease_parts(J, self.tmax)[5].dot(
            self._crease_parts(J, self.tmax)[6]))))
        kst = (math.acos(max(-1.0, min(1.0, math.cos(x0) * math.cos(E)))) / x0
               if x0 > 1e-6 else 1.0)

        def rays(t):
            """World directions of the 2N+1 creases from the V point, and it."""
            r = cache.get(t)
            if r is not None:
                return r
            _b, _k, _n, nl, nr, uL, uR, _ok, P3 = self._crease_parts(J, t)
            G = max(-1.0, min(1.0, uL.dot(uR)))
            Th = math.acos(G)
            cr = uL.cross(uR)
            if cr.length > 1e-9:
                n = sn * cr.normalized()
                cache["n"] = n
            else:  # shut flat: the side it stood out to a moment before
                n = cache.get("n", nl.normalized())
            # the middle stands out of the glue lines' plane (Stand), more the
            # further the card opens: valleys follow one glue line up over it
            # and down to the other, evenly; shut, it lies down with the rest
            w = uR - G * uL  # across the glue lines' plane, towards the other one
            w = w.normalized() if w.length > 1e-9 else n.cross(uL).normalized()
            mid = (math.cos(0.5 * Th) * uL + math.sin(0.5 * Th) * w).normalized()
            # the middle is the crease of a V-fold whose piece angle is k times
            # half the gap between the glue lines: it always stays in the gap
            # between the pages, and lies down as they close (Stand sets k)
            x = 0.5 * Th
            # eased: near shut the pleats collapse first (as a hand fan closes)
            # and only then does the middle lie down with them
            f = max(0.0, min(1.0, t / max(1.0, self.tmax))) ** 2
            k = 1.0 + (kst - 1.0) * f
            ce = math.cos(min(math.pi, k * x)) / max(1e-9, math.cos(x))
            e = math.acos(max(-1.0, min(1.0, ce)))
            c = (math.cos(e) * mid + math.sin(e) * n).normalized()
            A1 = math.acos(max(-1.0, min(1.0, uL.dot(c))))
            A2 = math.acos(max(-1.0, min(1.0, c.dot(uR))))
            Ltot = A1 + A2

            def along(sv):
                """The point sv of the way (radians) along the valleys' path."""
                a, b, ang, s0 = (uL, c, A1, sv) if sv <= A1 else (c, uR, A2, sv - A1)
                if ang < 1e-9:
                    return a.copy()
                f = s0 / ang
                return ((math.sin((1 - f) * ang) * a + math.sin(f * ang) * b) /
                        math.sin(ang)).normalized()

            vs = [along(Ltot * i / N) for i in range(N + 1)]
            out = []
            for i in range(N + 1):
                out.append(vs[i])
                if i == N:
                    break
                a, b = vs[i], vs[i + 1]
                beta = math.acos(max(-1.0, min(1.0, a.dot(b))))
                ch = math.cos(d) / max(1e-9, math.cos(0.5 * beta))
                if ch > 1.0 + 1e-9:
                    tight.append(t)
                ch = min(1.0, ch)
                sh = math.sqrt(max(0.0, 1.0 - ch * ch))
                mm = a + b
                mm = mm.normalized() if mm.length > 1e-9 else a.copy()
                nn = a.cross(b)
                if nn.length < 1e-9:
                    nn = n.copy()  # shut: they lift the way the fan opens
                nn.normalize()
                if nn.dot(n) < 0:
                    nn = -nn  # ridges stand out on the same side as the middle
                out.append((ch * mm + sh * nn).normalized())
            r = (out, P3)
            if len(cache) > 4000:
                cache.clear()
            cache[t] = r
            return r

        a0 = 0.5 * math.pi + 0.5 * Phi
        pat = [(math.cos(a0 - k * d), math.sin(a0 - k * d)) for k in range(2 * N + 1)]

        def basis(a, b):
            e1 = Vector(a).normalized()
            e2 = (Vector(b) - e1 * e1.dot(Vector(b))).normalized()
            return Matrix((e1, e2, e1.cross(e2))).transposed()

        def make(k, mx):
            pa = Vector((mx * pat[k][0], pat[k][1], 0.0))
            pb = Vector((mx * pat[k + 1][0], pat[k + 1][1], 0.0))
            F = basis(pa, pb)

            def asm(t, k=k, F=F):
                W, P3 = rays(t)
                Rm = basis(W[k], W[k + 1]) @ F.transposed()
                M = Rm.to_4x4()
                M.translation = P3
                return M
            return asm

        # the printed side faces into the card (as a V-fold's does)
        mx = 1.0
        if (make(0, 1.0)(self.tmax).to_3x3() @ Vector((0, 0, 1))).dot(
                self._crease_parts(J, self.tmax)[3]) < 0:
            mx = -1.0
        seg = max(2, int(math.ceil(24 / (2 * N))))
        prev = host.p1
        names = []
        # glued away from the spine: the fan's hub is cut away and its tabs
        # start that far out along the end edges
        offL = min(float(m.get("glue_from", 0.0) or 0.0), R_ - 3.0)
        offR = min(float(m.get("glue_from_r", m.get("glue_from", 0.0)) or 0.0), R_ - 3.0)

        def hub(k):
            return offL + (offR - offL) * k / (2 * N)
        for k in range(2 * N):
            poly = [(0.0, 0.0)]
            for j in range(seg + 1):
                a = a0 - (k + j / seg) * d
                poly.append((mx * R_ * math.cos(a), R_ * math.sin(a)))
            if hub(k) > 0 or hub(k + 1) > 0:
                A_ = Vector((mx * pat[k][0], pat[k][1])) * hub(k)
                B_ = Vector((mx * pat[k + 1][0], pat[k + 1][1])) * hub(k + 1)
                nn = Vector((-(B_ - A_).y, (B_ - A_).x))
                if nn.dot(-A_ - B_) > 0:
                    nn = -nn  # (away from the hub)
                poly = clip_halfplane(poly, (nn.x, nn.y), nn.dot(A_))
            name = f"{base}.Fan{k + 1}"
            asm = make(k, mx)
            Fc = hinge_frame_2d((0.0, 0.0), (mx * pat[k][0], pat[k][1]))
            Hp = self.panels[prev].asm(tr).inverted() @ asm(tr) @ Fc
            hg = Hinge(Hp, Fc, "TABLE")
            hg.corner_ok = True
            hg.host_bound = True
            self.add(Panel(name, piece, "panel", [poly], asm, prev, hg,
                           f"{lab}: pleat {k // 2 + 1} {'right' if k % 2 else 'left'}"))
            names.append(name)
            prev = name
        # glue tabs along the two end edges, flat on their pages
        inside = m.get("tab_side", "IN") == "IN"
        for side, ke, page, k_in in (("L", 0, host.p1, 1), ("R", 2 * N, host.p2, 2 * N - 1)):
            p = Vector((mx * pat[ke][0], pat[ke][1], 0.0))
            pin = Vector((mx * pat[k_in][0], pat[k_in][1], 0.0))
            s2 = Vector((p.y, -p.x, 0.0))
            if s2.dot(pin) > 0:
                s2 = -s2  # away from the fan
            c0 = offL if side == "L" else offR
            ins = min(0.5 * t_, 0.3 * (R_ - c0))
            poly = [(c0 * p.x, c0 * p.y), (R_ * p.x, R_ * p.y),
                    (R_ * p.x + t_ * s2.x - ins * p.x, R_ * p.y + t_ * s2.y - ins * p.y),
                    (c0 * p.x + t_ * s2.x + (ins if c0 > 0 else 0) * p.x,
                     c0 * p.y + t_ * s2.y + (ins if c0 > 0 else 0) * p.y)]
            W, P3 = rays(tr)
            u = W[ke]
            other = W[2 * N] if side == "L" else W[0]
            npage = self.panels[page].asm(tr).to_3x3() @ Vector((0, 0, 1))
            q = u.cross(npage).normalized()
            if (q.dot(other) > 0) != inside:
                q = -q
            lift = host.lift[0 if side == "L" else 1]
            Wt = frame(P3 + lift * TAB_LIFT * npage, q, u) @ frame((0, 0, 0), s2, p).inverted()
            Tc = self.panels[page].asm(tr).inverted() @ Wt
            # stay on this side of the fold it stands on, as a V-fold's tabs do
            Tv = (host.T1 if side == "L" else host.T2).inverted() @ Tc
            sgn = -1.0 if side == "L" else 1.0
            poly = clip_halfplane(poly, (sgn * Tv[0][0], sgn * Tv[0][1]), 0.5 - sgn * Tv[0][3])
            pa_ = self.panels[page].asm
            self.add(Panel(f"{base}.Tab{side}", piece, "tab", [poly],
                           (lambda t, pa=pa_, T=Tc: pa(t) @ T), page, None, f"{lab}: tab {side}"))
        if m.get("lines"):
            self.warn(f"{lab}: a fan makes its own creases; extra lines are left out")
        rays(self.tmax)
        if tight:
            self.warn(f"{lab}: not enough Spread for the gap it bridges (it would tear "
                      f"opened past about {min(tight):.0f} degrees): widen Spread or "
                      f"narrow the glue angles")

    def _vfold_hosts(self, uid, base, host, yP, gs, Lc, uf, up):
        """Each half's glue line is a fold too: a stand-up (or a glued box)
        can stand in front of a half (FL, FR: between it and the page outside
        the V) or behind it (BL, BR: inside the V). The half is the
        background, the page the floor; positions run out along the glue
        line from the V point. These folds don't open with the card's own
        angle, so what stands on them is tabulated."""
        # its own centre crease: a spine of its own, the halves its pages (in
        # the piece's pattern the crease runs up x = 0, both halves alike)
        hl, hr = f"{base}.HalfL", f"{base}.HalfR"
        if hl in self.panels and hr in self.panels:
            def cx(n):
                pts = [q for poly in self.panels[n].polys for q in poly]
                return sum(q[0] for q in pts) / max(1, len(pts))
            p1, p2 = (hl, hr) if cx(hl) < cx(hr) else (hr, hl)
            h = Host(self, p1, 0.0, 0.0, p2, 0.0, 0.0,
                     f"{self.panels[hl].label.split(':')[0]}: crease").finish()
            h.trig = False
            h.size = (max(gs), Lc)
            h.key = (uid, "V")
            self.hosts[(uid, "V")] = h
        if uf is None:
            return  # (an M-fold's halves aren't glued: only its crease)
        bis = Vector((uf[0][0] + uf[1][0], uf[0][1] + uf[1][1], 0.0))
        if bis.length < 1e-6:
            bis = Vector((0.0, 1.0, 0.0))
        for side, k in (("L", 0), ("R", 1)):
            half = f"{base}.Half{side}"
            if half not in self.panels:
                continue
            u_f = Vector((uf[k][0], uf[k][1], 0.0))
            u_p = Vector((up[k][0], up[k][1], 0.0))
            # into the half, away from its glue edge (towards the centre fold)
            into = Vector((u_p.y, -u_p.x, 0.0))
            if into.dot(Vector((0.0, Lc, 0.0))) < 0:
                into = -into
            inside = Vector((u_f.y, -u_f.x, 0.0))  # on the page, into the V
            if inside.dot(bis) < 0:
                inside = -inside
            page, Tp = (host.p1, host.T1) if side == "L" else (host.p2, host.T2)
            T1 = frame(Vector((0.0, 0.0, 0.0)), -into, u_p)
            for key, x2, txt in (("F" + side, -inside, "in front of"),
                                 ("B" + side, inside, "behind")):
                T2 = Tp @ frame(Vector((0.0, yP, 0.0)), x2, u_f)
                h = Host(self, half, 0.0, 0.0, page, 0.0, 0.0,
                         f"{self.panels[half].label} ({txt})", T1, T2).finish()
                h.trig = False
                h.size = (gs[k], Lc)
                h.key = (uid, key)  # its foot may sit on the V-fold's own tab
                self.hosts[(uid, key)] = h

    # ----------------------------------------------------------------- mouth
    def _mouth(self, m, host):
        """Pop-up mouth cut into the paper: a slit across the fold and two
        pairs of triangles (upper and lower jaw) that fold out as the card
        opens. Each jaw is a V joint whose halves are cut from the host."""
        uid, lab = m["uid"], m["label"]
        y0 = float(m["y"])
        Lj, a, b = float(m["jaw"]), float(m["upper"]), float(m["lower"])
        if not host.cut_ok:
            self.warn(f"{lab}: a mouth must be cut across one fold of one piece of "
                      f"paper; skipped")
            return
        piece = self.panels[host.p1].piece
        v = host.v1
        left = self.carve(piece, [v(0, y0 - b), v(0, y0 + a), v(-Lj, y0)], {host.p1}, lab)
        if left is None:
            return
        right = self.carve(piece, [v(0, y0 - b), v(Lj, y0), v(0, y0 + a)], {host.p2}, lab)
        if right is None:
            self.warn(f"{lab}: the right half does not fit; the cut is incomplete")
            return
        ny = host.d1(0.0, 1.0)
        p0 = v(0.0, y0)
        ul, ll = self.split_cells(left, ny, ny[0] * p0[0] + ny[1] * p0[1])
        ur, lr = self.split_cells(right, ny, ny[0] * p0[0] + ny[1] * p0[1])
        base = f"Mouth{uid}"
        for jaw, yP, gL, gR, cp, cl, cr, name in (
            ("U", y0 + a, unit2(-Lj, -a), unit2(Lj, -a), (0, -1), ul, ur, "upper jaw"),
            ("D", y0 - b, unit2(-Lj, b), unit2(Lj, b), (0, 1), ll, lr, "lower jaw"),
        ):
            key = f"{base}.{jaw}"
            alpha = math.acos(max(-1.0, min(1.0, gL[0] * cp[0] + gL[1] * cp[1])))
            self.joints[key] = dict(host=host, y=yP, uL=gL, uR=gR, aL=alpha, aR=alpha)
            P = v(0.0, yP)
            d = host.d1
            self._half(f"{key}L", piece, cl, P, d(*gL), d(*cp), "L", key, f"{lab}: {name} left")
            self._half(f"{key}R", piece, cr, P, d(*gR), d(*cp), "R", key, f"{lab}: {name} right")
            self.match_lift(f"{key}L", f"{key}R")
            self.cut_panels |= {f"{key}L", f"{key}R"}


class VPlatforms:
    """The V-fold platform: two matching V-folds, one behind the other along
    the fold, their halves' top edges glued under a platform. Each half's
    top edge runs parallel to its glue line, so the platform's two halves
    stay parallel to the pages: a raised copy of the card, whose own centre
    crease takes more mechanisms (another platform, stacked). Mixed into
    Model (model.py)."""

    def _vplat(self, m, host):
        uid, lab = m["uid"], m["label"]
        yf = float(m["y"])
        D = float(m.get("depth", 30.0))
        w = float(m.get("width", 40.0))
        Lc = float(m.get("height", 30.0))
        phi = float(m.get("phi_l", 55.0))
        alpha = float(m.get("alpha_l", 70.0))
        tb = float(m.get("tab", 8.0))
        if D < 2 * tb + 2.0:
            self.warn(f"{lab}: the platform is too shallow for the V-folds' top tabs "
                      f"(make it deeper than {2 * tb + 2:.0f} mm)")
            return
        down = bool(m.get("vplat_down"))
        if down:  # (its V-folds point back down the fold: their glue lines turned over)
            phi = 180.0 - phi
        common = dict(type="VFOLD", shape="QUAD", glue=w, height=Lc, phi_l=phi, phi_r=phi,
                      alpha_l=alpha, alpha_r=alpha, symmetric=True, tab=tb,
                      tab_side=m.get("tab_side", "IN"))
        fronts = (("front", uid, yf, 1 + uid), ("back", uid + 50000, yf + D, 650 + uid))
        for word, u, y, slot in fronts:
            vm = dict(common, uid=u, label=f"{lab} ({word} V-fold)", y=y, slot=slot)
            self._vfold(vm, host)
            if f"VFold{u}.HalfL" not in self.panels:
                self.warn(f"{lab}: its {word} V-fold can't be built; skipped")
                return
        pf = f"VPlat{uid}"
        self.add_piece(Piece(pf, f"{lab} platform", 600 + uid, (0.0, yf + 0.5 * D)))
        ph = math.radians(phi)
        uL, uR = Vector((-math.sin(ph), math.cos(ph))), Vector((math.sin(ph), math.cos(ph)))
        hl = f"VFold{uid}.HalfL"
        Pl = Vector((0.0, yf, 0.0))

        def shift(t):
            C = self.panels[hl].asm(t) @ Vector((0.0, Lc, 0.0))
            return Matrix.Translation(C - host.L(t) @ Pl)

        polys = {}
        for side, u in (("L", uL), ("R", uR)):
            a, b = Vector((0.0, yf)), Vector((0.0, yf + D))
            pts = [a, a + w * u, b + w * u, b]
            polys[side] = ccw([p[:] for p in pts])
        al = math.radians(alpha)
        # the halves' top edge on the V-fold's own pattern (crease up +Y)
        uLp = Vector((-math.sin(al), math.cos(al)))
        uRp = Vector((math.sin(al), math.cos(al)))
        Q = Vector((0.0, Lc))
        names = {}
        for side, u, up, V in (("L", uL, uLp, host.L), ("R", uR, uRp, host.R)):
            half = f"VFold{uid}.Half{side}"
            Hp = hinge_frame_2d(Q[:], up[:])
            Fc = hinge_frame_2d((0.0, yf), u[:])

            def asm(t, V=V):
                return shift(t) @ V(t)
            p = self.add(Panel(f"{pf}.{side}", pf, "panel", [polys[side]], asm, half,
                               Hinge(Hp, Fc, "TABLE"),
                               f"{lab}: platform {'left' if side == 'L' else 'right'}"))
            names[side] = p.name
        self.soft.add(frozenset((names["L"], names["R"])))
        self.soft.add(frozenset((names["R"], f"VFold{uid}.HalfR")))
        self.fold_kind[frozenset((names["L"], names["R"]))] = "valley"
        # each V-fold half's top edge: a tab glued under the platform
        for word, u_, y in (("front", uid, yf), ("back", uid + 50000, yf + D)):
            for side, u, up in (("L", uL, uLp), ("R", uR, uRp)):
                sg = -1.0 if side == "L" else 1.0
                n_out = Vector((-up.y, up.x)) * (-sg)  # (off the half, past its top)
                if n_out.y < 0:
                    n_out = -n_out
                ins = min(0.3 * tb, 0.2 * w)
                A_, B_ = Q, Q + w * up
                poly = ccw([A_[:], B_[:], (B_ + tb * n_out - ins * up)[:],
                            (A_ + tb * n_out + ins * up)[:]])
                inward = Vector((0.0, 1.0 if word == "front" else -1.0))
                Vq = Vector((0.0, y, -TAB_LIFT))
                M = frame(Vq, Vector((u.x, u.y, 0.0)), Vector((inward.x, inward.y, 0.0))) @ \
                    frame(Vector((Q.x, Q.y, 0.0)), Vector((up.x, up.y, 0.0)),
                          Vector((n_out.x, n_out.y, 0.0))).inverted()
                # kept on its half of the platform: clear of its centre crease
                # and outer edge
                pv = [(M @ Vector((q[0], q[1], 0.0))).to_2d() for q in poly]
                xw = w * math.sin(ph)
                pv = clip_halfplane([q[:] for q in pv], (sg, 0.0), 0.5)
                pv = clip_halfplane(pv, (-sg, 0.0), -(xw - 0.5))
                Mi = M.inverted()
                poly = ccw([(Mi @ Vector((q[0], q[1], -TAB_LIFT))).to_2d()[:] for q in pv])
                if len(poly) < 3:
                    continue
                pn = names[side]
                pa = self.panels[pn].asm
                self.add(Panel(f"VFold{u_}.Top{side}", f"VFold{u_}", "tab", [poly],
                               (lambda t, pa=pa, M=M: pa(t) @ M), pn, None,
                               f"{lab}: {word} V-fold's tab {side} under the platform"))
                if word == "back":
                    self.soft.add(frozenset((pn, f"VFold{u_}.Half{side}")))
        # its centre crease: a raised spine for more mechanisms
        hh = Host(self, names["L"], 0.0, 0.0, names["R"], 0.0, 0.0,
                  f"{lab}: platform").finish()
        hh.trig = False
        hh.key = (uid, "A")
        hh.size = (w * math.sin(ph), D)
        self.hosts[(uid, "A")] = hh
