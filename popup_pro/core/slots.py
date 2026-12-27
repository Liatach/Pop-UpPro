"""A piece jutting out through a slot (Birmingham 59-60): glued down on a
page by a sticking strip parallel to the spine, it passes through a slot cut
in a face of another mechanism, and the slot rides along it as the card
opens and closes.

model.py has the module's overview and the Model class."""
import math

from mathutils import Matrix, Vector

from .base import Panel, Piece, TAB_LIFT
from .geom import ccw, frame


class Slots:
    """Slotted-piece builder. Mixed into Model (model.py)."""

    def _slotted(self, m):
        """The piece hinges on its sticking strip, a line on the page along
        the spine; the slot, cut in the face square to the fold (parallel to
        its creases), is a line along the spine too. Both lines run the same
        way at every opening, so the piece's plane is the one through both:
        it turns about its strip as the face moves, sliding through the
        slot. Its length is how far the slot is from the strip when the card
        is open plus how far it juts out past the face; the strip's distance
        from the spine sets the angle it juts at."""
        from .openings import face_frame
        uid, lab = m["uid"], m["label"]
        face = m.get("face") or ""
        if (face not in self.panels or self.panels[face].kind == "page") and m.get("host"):
            # (not picked yet: the front of what it goes through, or its first face)
            from .align import uid_of
            own = [n for n in self.order if uid_of(n) == m["host"] and
                   self.panels[n].kind == "panel" and self.panels[n].polys]
            face = next((n for n in own if self.panels[n].label.lower().endswith("front")),
                        own[0] if own else face)
        if face not in self.panels:
            self.warn(f"{lab}: pick the face its slot cuts through; skipped")
            return
        fp = self.panels[face]
        if m.get("slot_run", "ACROSS") == "UP":
            self._slot_up(m, face)
            return
        if fp.kind == "page":
            self.warn(f"{lab}: its slot cuts through a face of a mechanism, not a page; skipped")
            return
        fr = face_frame(self, face)
        if fr is None:
            self.warn(f"{lab}: its face has no paper; skipped")
            return
        origin, across, up, _ = fr
        page = self.panels["Page.L" if m.get("slot_page", "L") == "L" else "Page.R"]
        sgp = -1.0 if page.name == "Page.L" else 1.0  # (the page's pattern runs out this way)
        w = max(3.0, float(m.get("img_w", 20.0)))
        jut = max(2.0, float(m.get("slot_jut", 30.0)))
        strip = max(1.0, float(m.get("slot_strip", 20.0)))
        tab = max(4.0, min(float(m.get("tab", 8.0)), 15.0))
        x0, y0 = float(m.get("x", 0.0)), float(m.get("y", 20.0))
        c_pat = Vector((origin[0] + x0 * across[0] + y0 * up[0],
                        origin[1] + x0 * across[1] + y0 * up[1], 0.0))
        if m.get("slot_run", "ACROSS") == "SAW":
            self._slot_saw(m, face, c_pat, page)
            return
        tm = self.tmax
        # the slot's way: the line the face turns about, seen from the page
        # (the crease it's hinged on, or the spine's way for a box fold's
        # faces): kept along that line, the slot runs the same way as a
        # strip on the page at every opening (or the face doesn't suit)
        P0 = page.asm(tm)

        def rel(t):
            return (page.asm(t).inverted() @ fp.asm(t)).to_3x3()

        R0 = rel(tm)
        ax = None
        for t in self.samples:
            q = (rel(t) @ R0.transposed()).to_quaternion()
            if q.angle < 1e-3:
                continue
            a_ = q.axis.normalized()
            if ax is None:
                ax = a_
            elif ax.cross(a_).length > 0.01:
                ax = False
                break
        fname = fp.label.split(": ", 1)[-1]
        if ax is False or (ax is not None and abs(ax.z) > 0.05):
            self.warn(f"{lab}: {fname} doesn't turn about a line on the "
                      f"{'left' if sgp < 0 else 'right'} page, so a slot in it can't ride "
                      f"along a piece glued there (try the other page); skipped")
            return
        a_page = Vector((0.0, 1.0, 0.0)) if ax is None else Vector((ax.x, ax.y, 0.0)).normalized()
        if a_page.y < 0:
            a_page = -a_page
        d3 = R0.inverted() @ a_page
        dY = Vector((d3.x, d3.y, 0.0))
        if dY.length < 0.95:
            self.warn(f"{lab}: {fname} doesn't turn about a line in it; skipped")
            return
        dY.normalize()
        dN = Vector((-dY.y, dY.x, 0.0))
        half, sw = 0.5 * w + 1.0, 1.0  # (the slot: the piece's width and a little, 2 mm wide)
        self.slots.setdefault(fp.piece, []).append(
            [(c_pat + a * dY + b * dN).to_2d()[:] for a, b in
             ((-half, -sw), (half, -sw), (half, sw), (-half, sw))])
        # the strip: on the page along the slot's way, Strip From Spine out
        # from the spine, level with the slot (square across its way)
        s0 = fp.asm(tm) @ c_pat
        yc = (P0.inverted() @ s0).y
        hp = Vector((sgp * strip, yc, 0.0))
        sp_ = P0.inverted() @ s0
        hp += (Vector((sp_.x, sp_.y, 0.0)) - hp).dot(a_page) * a_page  # (level with it)

        # (aimed a paper's breadth out the face's far side from the strip as
        # it opens out, so open flat, face and piece both lying on the page,
        # it still comes out on top of the face through the slot rather than
        # under it)
        tq = max(5.0, tm - 15.0)
        Fq = fp.asm(tq)
        nq = (Fq.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        out_ = -1.0 if (page.asm(tq) @ hp - Fq @ c_pat).dot(nq) > 0 else 1.0

        def ends(t):
            """The strip's point and the way from it square to the slot's
            line, opening t, and the slot's way."""
            Pt = page.asm(t)
            h = Pt @ hp
            Yt = (Pt.to_3x3() @ a_page).normalized()
            lift = 1.0 * min(1.0, max(0.0, (float(t) - 90.0) / 60.0))
            s = fp.asm(t) @ (c_pat + Vector((0.0, 0.0, lift * out_)))
            d = s - h
            d -= d.dot(Yt) * Yt
            return h, d, Yt

        reach = {t: ends(t)[1].length for t in self.samples + [tm]}
        H = max(0.0, float(m.get("slot_up", 0.0) or 0.0))
        if H > 0.05:
            self._slot_bent(m, lab, face, page, ends, reach, H, jut, w, tab, hp, a_page, sgp)
            return
        L = reach[tm] + jut
        if max(reach.values()) > L - 3.0:
            far = max(reach, key=reach.get)
            L = reach[far] + 3.0
            self.warn(f"{lab}: lengthened to {L:.0f} mm: at {far:.0f} degrees the slot is "
                      f"{reach[far]:.0f} mm from its strip, and the piece must still reach "
                      f"through it")
        if min(reach.values()) < 2.0:
            self.warn(f"{lab}: the slot comes right down onto its strip as the card closes; "
                      f"move the strip further from the spine or the slot higher")
        piece = f"Slot{uid}"
        self.add_piece(Piece(piece, lab, 1 + uid, (0.5 * L, 0.0)))

        def asm_p(t):
            h, d, Yt = ends(t)
            if d.length < 1e-6:
                d = page.asm(t).to_3x3() @ Vector((-sgp, 0.0, 0.0))
            return frame(h, d, Yt)

        body = self.add(Panel(f"{piece}.Piece", piece, "panel",
                              [[(0.0, -0.5 * w), (L, -0.5 * w), (L, 0.5 * w), (0.0, 0.5 * w)]],
                              asm_p, page.name, None, f"{lab}: piece"))
        body.free = True  # (held by its strip and the slot: posed opening by opening)
        self._slot_strip(lab, piece, page, body, hp, a_page, sgp, w, tab)
        self.stack_ok.add(frozenset((lab, fp.label.split(":")[0])))

    def _slot_strip(self, lab, piece, page, body, hp, a_page, sgp, w, tab):
        """A slotted piece's sticking strip, folded under onto the page."""
        # (its sticking strip folds under onto the page towards the spine,
        # or away from it when it would reach across)
        tdir = Vector((-a_page.y, a_page.x, 0.0))
        if tdir.x * sgp > 0:
            tdir = -tdir
        if abs(hp.x) < tab + 1.0:
            tdir = -tdir
        xv = -tdir  # (the strip's pattern runs back from the piece, x < 0)
        Mt = Matrix(((xv.x, a_page.x, 0.0, hp.x), (xv.y, a_page.y, 0.0, hp.y),
                     (0.0, 0.0, 1.0, TAB_LIFT), (0.0, 0.0, 0.0, 1.0)))
        if Mt.to_3x3().determinant() < 0:
            Mt = Matrix(((xv.x, a_page.x, 0.0, hp.x), (xv.y, a_page.y, 0.0, hp.y),
                         (0.0, 0.0, -1.0, TAB_LIFT), (0.0, 0.0, 0.0, 1.0)))

        def asm_t(t, pa=page.asm, Mt=Mt):
            return pa(t) @ Mt

        tn = f"{piece}.Strip"
        self.add(Panel(tn, piece, "tab", [[(-tab, -0.5 * w), (0.0, -0.5 * w), (0.0, 0.5 * w),
                                           (-tab, 0.5 * w)]], asm_t, page.name, None,
                       f"{lab}: sticking strip"))
        self.fold_kind[frozenset((body.name, tn))] = "valley"

    def _slot_bent(self, m, lab, face, page, ends, reach, H, jut, w, tab, hp, a_page, sgp):
        """Birmingham 64: an upright on the sticking strip, then an arm
        creased off its top and out through the slot: strip, upright, arm and
        face make four sides of one section, so it folds flat when the arm's
        length to the slot is the flat-folding one (the book's E + G = F + H)."""
        uid = m["uid"]
        tm = self.tmax
        d0 = ends(1.0)[1].length  # (strip to slot with the card shut)
        span = f"{min(reach.values()):.0f} to {max(reach.values()):.0f}"

        def joint(t, F):
            h, d, Yt = ends(t)
            D = max(d.length, 1e-6)
            x = d / D
            n = Yt.cross(x)
            if n.dot(page.asm(t).to_3x3() @ Vector((0.0, 0.0, 1.0))) < 0:
                n = -n
            along = max(-H, min(H, (D * D + H * H - F * F) / (2.0 * D)))
            C = h + x * along + n * math.sqrt(max(H * H - along * along, 0.0))
            return h, C, h + d, Yt

        def level(F):  # how far off level with the page the arm runs, card open
            h, C, s, Yt = joint(tm, F)
            up = page.asm(tm).to_3x3() @ Vector((0.0, 0.0, 1.0))
            return abs((s - C).normalized().dot(up.normalized()))

        def reaches(F):
            return all(abs(H - F) - 0.5 <= D <= H + F + 0.5 for D in reach.values())

        cands = [F for F in (d0 - H, d0 + H, H - d0) if F > 3.0 and reaches(F)]
        if not cands:
            self.warn(f"{lab}: an upright of {H:.0f} mm can't make a loop that follows the "
                      f"slot, {span} mm from the strip as the card moves, and fold flat; "
                      f"move the slot, the strip or change Upright (skipped)")
            return
        F = min(cands, key=level)
        L = F + jut
        piece = f"Slot{uid}"
        self.add_piece(Piece(piece, lab, 1 + uid, (0.5 * (H + L), 0.0)))

        def asm_up(t):
            h, C, s, Yt = joint(t, F)
            return frame(h, C - h, Yt)

        def asm_arm(t):
            h, C, s, Yt = joint(t, F)
            return frame(C, s - C, Yt) @ Matrix.Translation((-H, 0.0, 0.0))

        up = self.add(Panel(f"{piece}.Upright", piece, "panel",
                            [[(0.0, -0.5 * w), (H, -0.5 * w), (H, 0.5 * w), (0.0, 0.5 * w)]],
                            asm_up, page.name, None, f"{lab}: upright"))
        arm = self.add(Panel(f"{piece}.Arm", piece, "panel",
                             [[(H, -0.5 * w), (H + L, -0.5 * w), (H + L, 0.5 * w),
                               (H, 0.5 * w)]], asm_arm, up.name, None, f"{lab}: arm"))
        up.free = arm.free = True
        self._slot_strip(lab, piece, page, up, hp, a_page, sgp, w, tab)
        self.stack_ok.add(frozenset((lab, self.panels[face].label.split(":")[0])))

    def _slot_up(self, m, face):
        """Birmingham 61: a slot running up a V-fold half, the piece standing
        on a strip in front of the V. The piece's strip line runs through the
        point where the slot's line meets the half's glue line, which stays
        put on the page: so the two lines always share a plane, and the piece
        turns about its strip with no bending at all."""
        uid, lab = m["uid"], m["label"]
        host = next((x for x in self.mechs if x["uid"] == m.get("host")), None)
        fp = self.panels[face]
        side = face[-1]
        if host is None or host.get("type") != "VFOLD" or \
                face != f"VFold{host['uid']}.Half{side}":
            self.warn(f"{lab}: a slot running up the face goes in a V-fold's half (pick it "
                      f"in Face); skipped")
            return
        J = self.joints[f"VFold{host['uid']}"]
        page = self.panels[J["host"].p1 if side == "L" else J["host"].p2]
        xs = [q[0] for poly in fp.polys for q in poly]
        sx = 1.0 if sum(xs) > 0 else -1.0
        alpha = J["aL"] if side == "L" else J["aR"]
        x0 = max(3.0, abs(float(m.get("x", 0.0) or 30.0)))  # out from the centre crease
        lam = x0 / math.sin(alpha)  # along the glue line to where the slot's line meets it
        X = Vector((sx * x0, lam * math.cos(alpha), 0.0))
        w = max(3.0, float(m.get("img_w", 20.0)))
        r0 = float(m.get("y", 20.0)) - X.y  # the slot, up its line from that point
        r1 = r0 + w
        if r0 < 2.0:
            r0, r1 = 2.0, 2.0 + w
            self.warn(f"{lab}: the slot would cross the glue line; started just above it")
        self.slots.setdefault(fp.piece, []).append(
            [(X.x + a, X.y + b) for a, b in ((-1.0, r0), (1.0, r0), (1.0, r1), (-1.0, r1))])
        tm = self.tmax
        sgp = -1.0 if page.name == "Page.L" else 1.0
        th = math.radians(max(5.0, min(120.0, float(m.get("slot_turn", 70.0)))))
        P0 = page.asm(tm)
        X_page = P0.inverted() @ (fp.asm(tm) @ X)
        s_pat = Vector((sgp * math.sin(th), -math.cos(th), 0.0))

        def lines(t):
            Pt = page.asm(t)
            o = Pt @ X_page
            s = (Pt.to_3x3() @ s_pat).normalized()
            up = (fp.asm(t).to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
            return o, s, up

        def beta(t):
            o, s, up = lines(t)
            return s.angle(up)

        angles = [beta(t) for t in self.samples + [tm]]
        b1, b2 = min(angles), max(angles)
        if b1 < math.radians(12.0):
            o, s, up = lines(0.5)  # (shut, the slot lies flat on the page)
            flat = page.asm(0.5).to_3x3().inverted() @ up
            at_ = math.degrees(math.atan2(sgp * flat.x, -flat.y))
            self.warn(f"{lab}: the strip runs almost along the slot, which folds down "
                      f"{at_:.0f} degrees from the spine; set Strip Turn further than that; "
                      f"skipped")
            return
        d = max(2.0, float(m.get("slot_strip", 20.0)))
        Ls = max(8.0, float(m.get("slot_jut", 30.0)))
        lo, hi = b1 - math.radians(3.0), min(b2 + math.radians(4.0), math.radians(178.0))

        def at(r, a):
            return (r * math.cos(a), r * math.sin(a))

        top = (d + Ls) * math.tan(min(lo - math.radians(4.0), math.radians(65.0)))
        ri, ro = r0 + 1.0, r1 - 1.0
        cells = [[(d, 0.0), (d + Ls, 0.0), (d + Ls, top), at(ro, lo), at(ri, lo)]]
        n = max(2, int((hi - lo) / math.radians(12.0)) + 1)
        for k in range(n):
            a_, b_ = lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n
            cells.append([at(ri, a_), at(ro, a_), at(ro, b_), at(ri, b_)])
        cells = [ccw(c) for c in cells]
        piece = f"Slot{uid}"
        self.add_piece(Piece(piece, lab, 1 + uid, (d + 0.5 * Ls, 0.3 * top)))

        def asm_p(t):
            o, s, up = lines(t)
            return frame(o, s, up)

        body = self.add(Panel(f"{piece}.Piece", piece, "panel", cells, asm_p, page.name,
                              None, f"{lab}: piece"))
        body.free = True
        tab = max(4.0, min(float(m.get("tab", 8.0)), 15.0))
        # the sticking strip, folded under the piece's foot, onto the page
        # away from the V
        n_ = Vector((-s_pat.y, s_pat.x, 0.0))
        if n_.y > 0:
            n_ = -n_
        ch = min(0.4 * tab, 0.2 * Ls)
        v = 1.0 if Vector((0.0, 0.0, 1.0)).dot(s_pat.cross(n_)) > 0 else -1.0
        Mt = Matrix(((s_pat.x, v * n_.x, 0.0, X_page.x), (s_pat.y, v * n_.y, 0.0, X_page.y),
                     (0.0, 0.0, v * s_pat.cross(n_).z, TAB_LIFT), (0.0, 0.0, 0.0, 1.0)))

        def asm_t(t, pa=page.asm, Mt=Mt):
            return pa(t) @ Mt

        tp = [(d, 0.0), (d + Ls, 0.0), (d + Ls - ch, v * tab), (d + ch, v * tab)]
        tn = f"{piece}.Strip"
        self.add(Panel(tn, piece, "tab", [ccw(tp)], asm_t, page.name, None,
                       f"{lab}: sticking strip"))
        self.fold_kind[frozenset((body.name, tn))] = "valley"
        self.stack_ok.add(frozenset((lab, fp.label.split(":")[0])))

    def _slot_saw(self, m, face, c_pat, page):
        """Birmingham 120: a toothed blade hinged on a page, parallel to the
        spine, through a slot in a face of a parallel fold. It turns to aim
        through the slot, and the slot slides along it as the card moves: the
        teeth rattle on a flap left at the slot's end."""
        uid, lab = m["uid"], m["label"]
        fp = self.panels[face]
        sgp = -1.0 if page.name == "Page.L" else 1.0
        g = max(4.0, float(m.get("slot_strip", 20.0)))
        w = max(4.0, float(m.get("img_w", 20.0)))
        tab = max(4.0, min(float(m.get("tab", 8.0)), 15.0))
        tm = self.tmax
        Y = Vector((0.0, 1.0, 0.0))

        def local(t):
            M = page.asm(t).inverted() @ fp.asm(t)
            return M, M @ c_pat

        u = (local(tm)[0].to_3x3().inverted() @ Y).normalized()  # (the slot's way)
        ts = self.samples + [tm]
        for t in ts:
            M, q = local(t)
            if (M.to_3x3() @ u).dot(Y) < 0.999 or abs(q.y - local(tm)[1].y) > 0.5:
                self.warn(f"{lab}: a saw needs a face that folds along the spine's way (a "
                          f"box fold's); skipped")
                return
        H = Vector((sgp * g, local(tm)[1].y, TAB_LIFT))

        def aim(t):
            d = local(t)[1] - H
            d.y = 0.0
            return d

        rs = [aim(t).length for t in ts]
        if min(rs) < 4.0:
            self.warn(f"{lab}: the slot comes down onto the saw's hinge as the card moves; "
                      f"glue it further from the spine or raise the slot (skipped)")
            return
        if max(rs) - min(rs) < 3.0:
            self.warn(f"{lab}: it hardly saws from here; glue it nearer or further out")
        # the slot takes the blade and stops half way up its teeth: from there
        # a tongue of the face, cut free on three sides, stands in their way
        lo, tip = -0.5 * w - 1.0, 0.5 * w + 0.6
        nrm = Vector((-u.y, u.x, 0.0))
        cut = [(lo, -1.0), (tip, -1.0), (tip, 1.0), (lo, 1.0)]
        flap = [(tip + 10.0, -3.0), (tip, -3.0), (tip, 3.0), (tip + 10.0, 3.0),
                (tip + 10.0, 2.6), (tip + 0.4, 2.6), (tip + 0.4, -2.6), (tip + 10.0, -2.6)]
        for outline in (cut, flap):
            self.slots.setdefault(fp.piece, []).append(
                [(c_pat + a * u + b * nrm).to_2d()[:] for a, b in outline])
        L = max(rs) + 10.0
        piece = f"Slot{uid}"
        self.add_piece(Piece(piece, lab, 1 + uid, (0.5 * L, 0.0)))
        cells = [[(0.0, -0.5 * w), (L, -0.5 * w), (L, 0.5 * w), (0.0, 0.5 * w)]]
        a = max(6.0, min(rs) - 6.0)
        while a + 4.0 <= L:  # (teeth, along the edge by the flap)
            cells.append([(a, 0.5 * w), (a + 4.0, 0.5 * w), (a + 2.0, 0.5 * w + 2.5)])
            a += 4.0

        def asm_b(t):
            return page.asm(t) @ frame(H, aim(t), Y)

        body = self.add(Panel(f"{piece}.Blade", piece, "panel", [ccw(c) for c in cells],
                              asm_b, page.name, None, f"{lab}: saw blade"))
        body.free = True
        Mt = frame(H, Vector((sgp, 0.0, 0.0)), Y)
        tn = f"{piece}.Tab"
        self.add(Panel(tn, piece, "tab",
                       [ccw([(0.0, -0.5 * w), (tab, -0.5 * w), (tab, 0.5 * w),
                             (0.0, 0.5 * w)])], lambda t: page.asm(t) @ Mt, page.name, None,
                       f"{lab}: glued tab"))
        self.fold_kind[frozenset((body.name, tn))] = "valley"
        self.stack_ok.add(frozenset((lab, fp.label.split(":")[0])))
