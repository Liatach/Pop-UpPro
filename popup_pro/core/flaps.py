"""Pull-tab flaps."""
import math

from mathutils import Matrix, Vector

from .base import Hinge, Panel, Piece, TAB_LIFT, poly_area as _area
from .geom import Z, ccw, frame, hinge_frame_2d


class Flaps:
    """Flap builders. Mixed into Model (model.py)."""

    # ------------------------------------------------------------------ flap
    def _flap(self, m):
        """Pull-tab flap on a page. The flap is glued down along its hinge by a
        tab. A strip glued under the flap runs back through a slit in the page
        and under it to the card edge; pulling it shortens the part above
        the page, which lifts the flap; it swings over towards the pull."""
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        hx = -float(m["x"]) if left else float(m["x"])
        hy = float(m["y"])
        uu = {"TOP": (0, -1), "BOTTOM": (0, 1), "LEFT": (1, 0), "RIGHT": (-1, 0)}[m.get("hinge", "TOP")]
        U = Vector((uu[0], uu[1], 0))
        Hd = Z.cross(U)
        Wf, Lf = float(m["width"]), float(m["length"])
        # x, y is where the hinge starts; it runs Width from there: away from
        # the spine (a hinge across the page) or up the card (one along it)
        along = (Vector(((-1.0 if left else 1.0), 0.0, 0.0)) if uu[1] != 0
                 else Vector((0.0, 1.0, 0.0)))
        hx, hy = hx + 0.5 * Wf * along.x, hy + 0.5 * Wf * along.y
        tb = min(float(m.get("tab", 10.0)), 30.0)
        amax = float(m.get("angle", 150.0))
        ws = min(float(m.get("strip", 10.0)), Wf - 2)
        delayed = float(m.get("flap_delay", 0.0) or 0.0) > 0 and int(m.get("flaps", 1)) > 1
        if delayed:  # (its windows need strong paper either side)
            if Wf >= self.CATCH_STRIP + 2.0:
                ws = max(ws, self.CATCH_STRIP)
            else:
                self.warn(f"{lab}: a delay needs flaps {self.CATCH_STRIP + 2:.0f} mm wide "
                          f"or more")
                delayed = False
        g = max(3.0, min(float(m.get("glue_at", 0.5 * Lf)), Lf - 2))
        gap = float(m.get("gap", 4.0))
        sl = tb + gap  # slit distance behind the hinge
        pdir = -U  # the flap swings over towards the pull
        H3 = Vector((hx, hy, 0.0))
        S3 = H3 - sl * U

        def on_page(pt):
            x0, x1 = (-W, 0.0) if left else (0.0, W)
            return x0 - 1e-6 <= pt.x <= x1 + 1e-6 and -1e-6 <= pt.y <= H + 1e-6

        corners = [H3 + a * U + b * Hd for a in (-tb, Lf) for b in (-Wf / 2, Wf / 2)]
        if not all(on_page(c) for c in corners):
            self.warn(f"{lab}: the flap runs off its page")
        # distance from the slit to the page edge along the pull direction
        x0, x1 = (-W, 0.0) if left else (0.0, W)
        dists = []
        for axis, lo, hi in ((0, x0, x1), (1, 0.0, H)):
            dv = pdir[axis]
            if abs(dv) > 1e-9:
                for edge in (lo, hi):
                    tt = (edge - S3[axis]) / dv
                    if tt > 0:
                        dists.append((tt, axis, edge))
        if not dists:  # the slit is off the page already
            self.warn(f"{lab}: its pull slit lands off the page; skipped")
            return
        tt, axis, edge = min(dists)
        if axis == 0 and abs(edge) < 1e-9:
            self.warn(f"{lab}: the pull strip would run across the spine; turn the flap "
                      f"or swap Pull so it exits an outer edge")
        out = float(m.get("pull_out", 30.0))
        Lu = tt + out
        A = math.radians(amax)
        # with pop-ups in its gully the flap never lies quite flat: it rests
        # REST_GULLY degrees up on them
        a0 = self.REST_GULLY if any(x.get("host") == uid and x["type"] != "FLAP"
                                    for x in self.mechs) else 0.0
        # (as part of the pull: see Model.pull_q)
        self.pull_rest[uid] = a0 / amax if amax > 1e-6 else 0.0

        def th_of(q):
            return A * q
        # more flaps in a row on the same strip, each Step further along it
        # towards the pull, all lifting together
        n = max(1, min(4, int(m.get("flaps", 1))))
        step = float(m.get("flap_step", 0.0)) or (Lf + tb + gap + 6.0)
        # never one on top of another: each one's slit and hinge tab need room;
        # and rather than drop a flap off the end, close them up to fit
        least = tb + gap + 8.0
        if n > 1 and step < least:
            step = least
        if n > 1 and (n - 1) * step > tt - 6.0 and (tt - 6.0) / (n - 1) >= least:
            step = (tt - 6.0) / (n - 1)
            if step < Lf + tb:
                self.warn(f"{lab}: its flaps were closed up to {step:.0f} mm apart to fit "
                          f"before the edge, so they overlap; shorten them or move it")
        while n > 1 and (n - 1) * step > tt - 6.0 + 1e-6:
            n -= 1
            self.warn(f"{lab}: only {n} flap(s) fit along the strip before the card edge")

        pf, ps = f"Flap{uid}", f"Pull{uid}"
        self.pull.setdefault(uid, 0.0)
        pa = self.panels[page].asm

        def theta(t=None):
            return th_of(self.pull_q(uid, t))

        def fdir(th):
            return math.cos(th) * U + math.sin(th) * Z

        flap_poly = [(0, -Wf / 2), (Lf, -Wf / 2), (Lf, Wf / 2), (0, Wf / 2)]
        ch = min(0.3 * tb, 0.2 * Wf)
        tab_poly = [(-tb, -Wf / 2 + ch), (0, -Wf / 2), (0, Wf / 2), (-tb, Wf / 2 - ch)]
        hf = hinge_frame_2d((0, 0), (0, 1))
        # the strip: glue end under the flap | link to the slit | under the page
        eps = 2 * TAB_LIFT
        zl = TAB_LIFT

        def travel_of(g_):  # strip drawn to lift a flap glued g_ up, all the way
            return (sl + g_) - math.hypot(-sl - g_ * math.cos(A) - eps * math.sin(A),
                                          -zl - g_ * math.sin(A) + eps * math.cos(A))

        def glued_for(d):
            lo_, hi_ = 0.0, Lf
            for _ in range(50):
                mid_ = 0.5 * (lo_ + hi_)
                lo_, hi_ = (mid_, hi_) if travel_of(mid_) < d else (lo_, mid_)
            return hi_

        # 101: each further flap waits for Delay more of the pull, its strip's
        # end sliding in a window in the main strip till that catches it. It is
        # glued nearer its hinge, so it still reaches the full Lift; the first
        # flap's glue point moves out if the wait needs a longer pull
        neck = 5.0
        jl = min(10.0, 0.6 * step)
        wait = float(m.get("flap_delay", 0.0) or 0.0) if delayed and n > 1 else 0.0
        if wait:
            least_g = min(g, 4.0)
            g_max = max(g, Lf - 2.0)
            most = min((travel_of(g_max) - travel_of(least_g)) / (n - 1),
                       (step - neck - 9.0) / (n - 1))
            most = max(0.0, most)
            if wait > most + 1e-6:
                self.warn(f"{lab}: its flaps can't wait more than {most:.1f} mm; delaying "
                          f"that much (longer flaps, or a wider Step, allow more)")
                wait = most
            need = travel_of(least_g) + (n - 1) * wait
            if travel_of(g) < need:
                g = min(g_max, glued_for(need))
        glue_at = [g] + [glued_for(travel_of(g) - k * wait) if wait else g
                         for k in range(1, n)]

        def vparts(th):
            # S - G in (U, Z) components
            c_, s_ = math.cos(th), math.sin(th)
            return (-sl - g * c_ - eps * s_, -zl - g * s_ + eps * c_)

        Lk = math.hypot(*vparts(0.0))
        under_poly = [(Lk, -ws / 2), (Lk + Lu, -ws / 2), (Lk + Lu, ws / 2), (Lk, ws / 2)]

        def d_of(q):
            return Lk - math.hypot(*vparts(th_of(q)))

        T = f"radians({amax:.6g}*p)"
        fn_link = (lambda q: math.atan2(vparts(th_of(q))[1], vparts(th_of(q))[0]) - th_of(q))
        ex_link = (f"atan2({-zl:.6g}-{g:.6g}*sin({T})+{eps:.6g}*cos({T}),"
                   f"{-sl:.6g}-{g:.6g}*cos({T})-{eps:.6g}*sin({T}))-{T}")
        hl = hinge_frame_2d((0, 0), (0, 1))
        # |S - G|^2 = K0 + Kc cos(th) + Ks sin(th)
        K0 = sl * sl + g * g + eps * eps + zl * zl
        Kc = 2 * sl * g - 2 * zl * eps
        Ks = 2 * sl * eps + 2 * zl * g
        ex_d = f"{Lk:.9g}-sqrt({K0:.9g}{Kc:+.9g}*cos({T}){Ks:+.9g}*sin({T}))"
        Fc = frame(Vector((Lk, 0, 0)), (0, -1, 0), (1, 0, 0))
        # under the page: below its thickness (the strip's own thickness is
        # drawn towards the page), and below the extra flaps' strips glued on
        th = float(self.card.get("thickness", 0.0) or 0.0)
        du = eps + 2 * th + ((th + TAB_LIFT) if n > 1 else 0.0)
        Mu0 = frame(S3 - du * Z, pdir, Hd) @ Matrix.Translation((-Lk, 0, 0))

        def asm_under(t):
            q = self.pull_q(uid, t)
            return pa(t) @ Matrix.Translation(d_of(q) * pdir) @ Mu0

        def late(t, g_, hold):  # (a waiting flap's angle, glued g_ up it)
            full = math.hypot(sl + g_, zl - eps)
            L = full - max(0.0, d_of(self.pull_q(uid, t)) - hold)
            if L >= full - 1e-9:
                return 0.0
            k0 = sl * sl + g_ * g_ + eps * eps + zl * zl
            kc, ks = 2 * sl * g_ - 2 * zl * eps, 2 * sl * eps + 2 * zl * g_
            c_ = (L * L - k0) / math.hypot(kc, ks)
            return max(0.0, math.atan2(ks, kc) + math.acos(max(-1.0, min(1.0, c_))))

        # (the main strip, with a window for each waiting flap's strip)
        wn = 3.5  # (the window's half width: the strip keeps 5 mm or more beside it)
        windows = [(Lk + k * step + jl - neck - k * wait - 0.5, Lk + k * step + jl + 0.5)
                   for k in range(1, n)] if wait else []
        under_polys = [under_poly]
        if windows:
            def bit(a, b, y0, y1):
                return [(a, y0), (b, y0), (b, y1), (a, y1)]

            under_polys = [bit(Lk, Lk + Lu, -ws / 2, -wn), bit(Lk, Lk + Lu, wn, ws / 2)]
            at = Lk
            for a, b in windows + [(Lk + Lu, Lk + Lu)]:
                if a > at + 1e-6:
                    under_polys.append(bit(at, a, -wn, wn))
                at = b

        under = None
        for k in range(n):
            hold = k * wait

            sfx = "" if k == 0 else f"_{k + 1}"
            lk = lab if k == 0 else f"{lab} ({k + 1})"
            pfk, psk = pf + sfx, ps + sfx
            off = k * step * pdir
            Hk, Sk = H3 + off, S3 + off
            self.add_piece(Piece(pfk, lk, 1 + uid if k == 0 else 800 + 6 * uid + 2 * (k - 1),
                                 (0.5 * Lf, 0.0)))
            self.add_piece(Piece(psk, f"{lk} strip", 500 + uid if k == 0 else
                                 801 + 6 * uid + 2 * (k - 1),
                                 (0.5 * Lu if k == 0 else 0.5 * Lk, 0.0)))
            Tt = frame(Hk + TAB_LIFT * Z, U, Hd)
            tab = self.add(Panel(f"{pfk}.Tab", pfk, "tab", [tab_poly],
                                 lambda t, Tt=Tt: pa(t) @ Tt, page, None, f"{lk}: hinge tab"))

            gk = glue_at[k]
            glk = min(10.0, Lf - gk, 0.5 * gk) if Lf - gk > 1 else 1.0
            Lkk = math.hypot(sl + gk, zl - eps)
            if hold:
                def th_now(t, gk=gk, hold=hold):
                    return late(t, gk, hold)
            else:
                th_now = theta

            def asm_flap(t, Hk=Hk, th_now=th_now):
                return pa(t) @ frame(Hk + TAB_LIFT * Z, fdir(th_now(t)), Hd)

            flap = self.add(Panel(f"{pfk}.Flap", pfk, "panel", [flap_poly], asm_flap, tab.name,
                                  None if hold else
                                  Hinge(hf, hf, "PULL", dict(var="p", uid=uid,
                                                             fn=th_of, expr=T)),
                                  f"{lk}: flap"))

            def Gs(th, Hk=Hk, gk=gk):
                """Glue point under the flap (just below its surface), in page coords."""
                f = fdir(th)
                nf = f.cross(Hd)
                return Hk + zl * Z + gk * f - eps * nf

            def asm_glue(t, Gs=Gs, th_now=th_now):
                th = th_now(t)
                return pa(t) @ frame(Gs(th), -fdir(th), Hd)

            def asm_link(t, Gs=Gs, Sk=Sk, th_now=th_now):
                th = th_now(t)
                return pa(t) @ frame(Gs(th), (Sk - Gs(th)).normalized(), Hd)

            glue = self.add(Panel(f"{psk}.Glue", psk, "tab",
                                  [[(-glk, -ws / 2), (0, -ws / 2), (0, ws / 2), (-glk, ws / 2)]],
                                  asm_glue, flap.name,
                                  None, f"{lk}: strip glue end"))
            link = self.add(Panel(f"{psk}.Link", psk, "panel",
                                  [[(0, -ws / 2), (Lkk, -ws / 2), (Lkk, ws / 2),
                                    (0, ws / 2)]], asm_link, glue.name,
                                  None if hold else
                                  Hinge(hl, hl, "PULL", dict(var="p", uid=uid, fn=fn_link,
                                                             expr=ex_link)),
                                  f"{lk}: strip"))
            if k == 0:
                Hp = Mu0 @ Fc
                under = self.add(Panel(f"{ps}.Under", ps, "panel", under_polys, asm_under,
                                       page, Hinge(Hp, Fc, "SLIDE", dict(var="p", uid=uid,
                                                                         fn=d_of, expr=ex_d)),
                                       f"{lab}: pull tab"))
                under.outside = True
                self.soft.add(frozenset((link.name, under.name)))
            else:
                # its end glued on to the main strip, under it, where it
                # comes through its own slit
                e = Lkk + jl
                join_poly = [(Lkk, -ws / 2), (e, -ws / 2), (e, ws / 2), (Lkk, ws / 2)]
                Mk = (Matrix.Translation(off + (th + TAB_LIFT) * Z) @ Mu0  # (page and strip)
                      @ Matrix.Translation((Lk - Lkk, 0.0, 0.0)))  # (from its own slit)

                def asm_join(t, Mk=Mk, hold=hold):
                    went = max(0.0, d_of(self.pull_q(uid, t)) - hold)
                    return pa(t) @ Matrix.Translation(went * pdir) @ Mk

                join_polys, kind, what = [join_poly], "tab", "strip glued to the pull strip"
                if hold:  # (a neck through the window, a wider end under it)
                    join_polys = [[(Lkk, -ws / 2), (e - neck, -ws / 2), (e - neck, ws / 2),
                                   (Lkk, ws / 2)],
                                  [(e - neck, -3.0), (e, -3.0), (e, 3.0), (e - neck, 3.0)],
                                  [(e, -5.5), (e + 6.0, -5.5), (e + 6.0, 5.5), (e, 5.5)]]
                    kind, what = "panel", "strip hooked through the pull strip"
                join = self.add(Panel(f"{psk}.Join", psk, kind, join_polys, asm_join, page,
                                      None if hold else
                                      Hinge(Mk @ Fc, Fc, "SLIDE", dict(var="p", uid=uid,
                                                                       fn=d_of, expr=ex_d)),
                                      f"{lk}: {what}"))
                join.outside = True  # (under the page, on the strip)
                self.soft.add(frozenset((link.name, join.name)))
                self.soft.add(frozenset((join.name, under.name)))
                if hold:  # (its moves aren't one hinge's: tabulated over the pull)
                    for p_ in (flap, glue, link, join):
                        p_.planar = uid
                    for a_, b_ in ((tab, flap), (glue, link)):
                        self.fold_kind.setdefault(frozenset((a_.name, b_.name)), "valley")
            # slit in the page where the strip comes through
            slot = [Sk + a * U + b * Hd for a, b in ((-0.6, -ws / 2 - 1), (0.6, -ws / 2 - 1),
                                                     (0.6, ws / 2 + 1), (-0.6, ws / 2 + 1))]
            self.carve("Card", [tuple(v[:2]) for v in slot], {page}, lk)
        if m.get("pull_stops"):
            self._pull_stops(m, page, tt, d_of(1.0), Lk, ws, Mu0, (n - 1) * step, under)
        dmax = d_of(1.0)
        if dmax > out - 3:
            self.warn(f"{lab}: pulling {dmax:.0f} mm needs a longer Pull Tab "
                      f"(it would vanish into the card)")
        self.flaps[uid] = dict(label=lab, travel=dmax, count=n)
        # the gully between the (first) flap and the page: pop-ups stand in it
        self._gully[uid] = dict(page=page, H3=H3.copy(), U=U.copy(), Hd=Hd.copy(),
                                amax=amax, a0=a0, Lf=Lf, Wf=Wf, flap=f"{pf}.Flap", label=lab)

    def _pull_stops(self, m, page, tt, travel, Lk, ws, Mu0, last, under):
        """A guide strap under the page, glued down either side of the pull
        strip near the card's edge, and ears on the strip either side of it:
        the ear behind meets the strap at full pull, the ear ahead at rest,
        so the strip can't be over-drawn or pushed back. Distances here run
        from the slit towards the card's edge; on the strip, pattern x = Lk
        + the distance at rest."""
        uid, lab = m["uid"], m["label"]
        sw, ww, ear, pad = 6.0, 4.0, 3.0, 8.0  # strap, ears' length and reach, glue ends
        s0 = tt - 1.0 - sw - ww  # the strap's near side: by the card's edge
        # the ear behind it starts clear of the slit, and of the last extra
        # flap's strip glued on under this one
        need = travel + ww + 2.0 + (last + 10.0 if last > 0 else 0.0)
        if s0 < need:
            self.warn(f"{lab}: no room for a guide strap between its slit and the card's "
                      f"edge ({need + sw + ww + 1.0:.0f} mm needed, {tt:.0f} there); move the "
                      f"flap further from the edge or lift it less")
            return
        half = 0.5 * ws
        for x in (s0 - travel - ww, s0 + sw):  # behind (full pull), ahead (rest)
            for y0, y1 in ((-half - ear, -half), (half, half + ear)):
                under.polys.append(ccw([(Lk + x, y0), (Lk + x + ww, y0), (Lk + x + ww, y1),
                                        (Lk + x, y1)]))
        piece = f"Strap{uid}"
        self.add_piece(Piece(piece, f"{lab} guide strap", 1100 + uid, (Lk + s0 + 0.5 * sw, 0.0)))
        pa = self.panels[page].asm
        # a hair past the strip from the page, so it holds the strip up to it
        th = float(self.card.get("thickness", 0.0) or 0.0)
        Ms = Matrix.Translation(-(th + TAB_LIFT) * Z) @ Mu0
        inner = half + 0.5  # the channel
        x0, x1 = Lk + s0, Lk + s0 + sw
        for nm, kind, ya, yb, txt in (("GlueA", "tab", -inner - pad, -inner, "glued under the page"),
                                      ("Bridge", "panel", -inner, inner, "over the pull strip"),
                                      ("GlueB", "tab", inner, inner + pad, "glued under the page")):
            p = self.add(Panel(f"{piece}.{nm}", piece, kind, [[(x0, ya), (x1, ya), (x1, yb),
                                                               (x0, yb)]],
                               lambda t, Ms=Ms: pa(t) @ Ms, page, None, f"{lab}: strap {txt}"))
            p.outside = True  # (under the page)
            self.soft.add(frozenset((under.name, p.name)))
        for a_, b_ in (("GlueA", "Bridge"), ("Bridge", "GlueB")):
            # one flat strap: nothing to crease
            self.fold_kind[frozenset((f"{piece}.{a_}", f"{piece}.{b_}"))] = "skip"
        x0, x1 = -self.W if page == "Page.L" else 0.0, 0.0 if page == "Page.L" else self.W
        for name in (f"{piece}.GlueA", f"{piece}.GlueB"):
            P = self.panels[name]
            at = pa(self.t_ref).inverted() @ P.asm(self.t_ref)
            pts = [at @ Vector((x, y, 0.0)) for x, y in P.polys[0]]
            if any(not (x0 - 1e-6 <= q.x <= x1 + 1e-6 and -1e-6 <= q.y <= self.H + 1e-6)
                   for q in pts):
                self.warn(f"{lab}: its guide strap runs off the page")
                break

    # ------------------------------------------------------- in a flap's gully
    CATCH_STRIP = 18.0  # a pull strip with catch windows in it is this wide
    REST_GULLY = 4.0  # degrees a flap rests up on what stands in its gully
    GULLY_KINDS = ("VFOLD", "BOX", "STANDUP", "CUBE", "TUBE", "PYRAMID", "PICTURE")

    def _flap_gully(self, uid, kids):
        """Pop-ups standing in the gully between a flap and its page, the
        flap's hinge their spine: built as on a little card of their own
        (the page under the flap its left page, the flap its right, opening
        as far as the flap lifts), then set on the page, with their folds
        following the flap's angle instead of the card's."""
        G_ = self._gully.get(uid)
        if G_ is None:
            for k in kids:
                self.warn(f"{k['label']}: the flap it stands on is missing; skipped")
            return
        Lf, Wf, amax, lab = G_["Lf"], G_["Wf"], G_["amax"], G_["label"]
        U, Hd, H3 = G_["U"], G_["Hd"], G_["H3"]
        sub_mechs = []
        for k in kids:
            k = dict(k)
            if k["type"] not in self.GULLY_KINDS:
                self.warn(f"{k['label']}: in a flap's gully go V-folds, box folds, stand-ups, "
                          f"cubes, tubes, pyramids and paste-ons; skipped")
                continue
            if k.get("host") == uid:
                k["host"] = 0
                k.pop("fold", None)
            k.pop("_skip", None)
            sub_mechs.append(k)
        if not sub_mechs:
            return
        card = dict(W=Lf, H=Wf, hold="LEFT", tmax=amax,
                    sheet=self.card.get("sheet", (2 * Lf, Wf)),
                    piece_sheet=self.card.get("piece_sheet"),
                    thickness=self.card.get("thickness", 0.0), lines=[], doors=[])
        try:
            sub = type(self)(card, sub_mechs)
        except Exception as ex:  # (whatever goes wrong in there: say so, keep the card)
            self.warn(f"{lab}: what stands in its gully can't be built ({ex})")
            return
        for w in sub.warnings:
            self.warn(w.replace("Left page", f"the page under {lab}")
                      .replace("Right page", lab))
        # little card -> page pattern: its spine the flap's hinge (y = 0 at the
        # hinge's far end), its left page the page under the flap
        org = H3 + 0.5 * Wf * Hd + TAB_LIFT * Z  # (the flap turns on its lifted hinge)
        Gm = frame(org, -U, -Hd)
        page, flap = G_["page"], G_["flap"]
        pa = self.panels[page].asm
        fl = self.panels[flap].asm
        Tm = self.tmax
        # its right page -> the flap's own pattern (any lift: they turn together)
        angle = G_.get("angle")  # (a flap the card works: its own angle at each opening)
        if angle:
            th = angle(Tm)
        else:
            was = self.pull.get(uid, 0.0)
            self.pull[uid] = 0.5
            th = amax * self.pull_q(uid, Tm)
        M_RF = fl(Tm).inverted() @ pa(Tm) @ Gm @ sub.panels["Page.R"].asm(th)
        if not angle:
            self.pull[uid] = was
        tmin = sub.TABLE_T[0]

        def to_sub(t):
            return max(tmin, angle(t) if angle else amax * self.pull_q(uid, t))

        curve = tuple((t, to_sub(t)) for t in self.TABLE_T) if angle else None

        import copy
        for name in sub.order:
            sp = sub.panels[name]
            if sp.kind == "page":
                continue
            if getattr(sp, "free", False):
                self.warn(f"{sp.label.split(':')[0]}: parts glued to nothing can't stand in "
                          f"a flap's gully yet; skipped")
                continue
            p = copy.copy(sp)
            p.asm = (lambda t, f=sp.asm: pa(t) @ Gm @ f(to_sub(t)))
            p.lift = 0.0
            if sp.hinge is not None:
                h = copy.copy(sp.hinge)
                if sp.parent == "Page.L":
                    h.Hp = Gm @ h.Hp
                elif sp.parent == "Page.R":
                    h.Hp = M_RF @ h.Hp
                h.gully = (uid, amax, curve)
                p.hinge = h
            p.parent = {"Page.L": page, "Page.R": flap}.get(sp.parent, sp.parent)
            self.panels[name] = p
            self.order.append(name)
        for k, pc in sub.pieces.items():
            if k != "Card" and pc.panels:
                self.pieces[k] = pc
        for attr in ("soft", "facets", "smooth_panels", "cut_panels", "stack_ok", "top_cut"):
            getattr(self, attr).update(getattr(sub, attr, ()))
        for attr in ("blend", "fold_kind"):
            getattr(self, attr).update(getattr(sub, attr, {}))
        # cut into its little card's pages: those cuts would go through the flap
        for nm in ("Page.L", "Page.R"):
            a = sum(abs(_area(q)) for q in sub.panels[nm].polys)
            if abs(a - Lf * Wf) > 1.0:
                self.warn(f"{lab}: pop-ups cut from the paper itself don't cut into a flap "
                          f"or its page (yet); glue them in")
                break
        if uid in self.flaps:  # (a pull-tab flap: it rests on what stands in there)
            self.flaps[uid]["gully"] = [k["uid"] for k in sub_mechs]
