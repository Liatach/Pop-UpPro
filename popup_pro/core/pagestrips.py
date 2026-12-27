"""Strips the page works by itself, and the shutter scene (Birmingham
116, 117, 119).

The automatic strip is glued on the far page, H from the spine, and dives
through a slit s from the spine on this one. It runs straight between the two,
so as the card opens to t it needs sqrt(s^2 + H^2 - 2 s H cos t) of strip
there: 2 H more, fully open than shut, drawn out from under the page.

model.py has the module's overview and the Model class."""
import math

from mathutils import Matrix, Vector

from .base import Panel, Piece, TAB_LIFT
from .geom import ccw, frame

STRIP = 10.0  # (the automatic strip's width)
TAB = 10.0    # (its glued end on the far page)
GAP = 8.0     # (from the flap's or bow's glue line to the slits, at least)
BAND = 3.0    # (the strip and the bow are posed in pieces this long)


def _rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _cuts(a, b, step=BAND):
    n = max(1, int(math.ceil((b - a) / step - 1e-9)))
    return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]


class PageStrips:
    """Automatic strip and shutter builders. Mixed into Model (model.py)."""

    def _sheet(self, m, name, label, polys, pose, planar=False, under=False):
        """A flat part of piece name, posed against this page: pose(t) (or of
        the pull, planar) -> matrix from its pattern to the page's frame."""
        uid, lab = m["uid"], m["label"]
        page = "Page.L" if m.get("side", "R") == "L" else "Page.R"
        pc = f"Auto{uid}{name}"
        if pc not in self.pieces:
            self.add_piece(Piece(pc, f"{lab} {label}",
                                 700 + (uid * 7 + len(self.pieces)) % 260, (0.0, 0.0)))
        pa = self.panels[page].asm
        n = len(self.pieces[pc].panels)
        if planar:
            def asm(t):
                return pa(t) @ pose(self.pull_q(uid, t))
        else:
            def asm(t):
                return pa(t) @ pose(t)
        p = self.add(Panel(f"{pc}.P{n}", pc, "panel", [ccw(q) for q in polys], asm, page,
                           None, f"{lab}: {label}"))
        if p is None:
            return None
        if planar:
            p.planar = uid
        else:
            p.free = True
        p.outside = under
        return p

    def _joined(self, piece, kind="skip"):
        """The bands of a piece, printed as one (no line between them)."""
        names = list(self.pieces[piece].panels)
        for a, b in zip(names, names[1:]):
            self.fold_kind.setdefault(frozenset((a, b)), kind)
            self.soft.add(frozenset((a, b)))

    def _slit(self, m, at, y, wide):
        page = "Page.L" if m.get("side", "R") == "L" else "Page.R"
        sx = -1.0 if page == "Page.L" else 1.0
        cut = _rect(sx * at - 0.8, sx * at + 0.8, y - 0.5 * wide - 1.0, y + 0.5 * wide + 1.0)
        return self.carve("Card", cut, {page}, m["label"]) is not None

    def _woven(self, m):
        """86: a strip woven through two slits, under the page, up, along the
        top for Showing, down and out past the edge. A head wider than the slits
        and a side tab stop it both ways."""
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        sx = -1.0 if left else 1.0
        x, y = float(m["x"]), float(m["y"])
        show = max(10.0, float(m.get("slide_w", 30.0)))
        w = max(8.0, float(m.get("slide_h", 30.0)))
        T = float(m.get("slide_travel", 0.0) or 0.0) or show
        if T > show:
            self.warn(f"{lab}: it can't travel further than it shows ({show:.0f} mm)")
            T = show
        th = float(self.card.get("thickness", 0.0) or 0.0)
        under, over = -(th + 2 * TAB_LIFT), 2 * TAB_LIFT
        x1, x2 = x - 0.5 * show, x + 0.5 * show
        head, wing = 8.0, 6.0  # (the head's length; how far head and tab stick out)
        start = x1 - T - head
        end = W + float(m.get("pull_out", 30.0))
        if start < 2.0 or x2 + T + 8.0 > W:
            self.warn(f"{lab}: not enough page for it: move it, or show less (skipped)")
            return
        if not (0.5 * w + wing + 1.0 <= y <= H - 0.5 * w - wing - 1.0):
            self.warn(f"{lab}: its stops run off the page; move it in (skipped)")
            return
        for at in (x1, x2):
            if self.carve("Card", _rect(sx * at - 0.8, sx * at + 0.8, y - 0.5 * w - 1.0,
                                        y + 0.5 * w + 1.0), {page}, lab) is None:
                return
        if m.get("pivot_notch"):
            r = max(0.5 * float(m.get("pivot_notch_size", 24.0)), 0.5 * w + 2.0)
            deep = float(m.get("pivot_notch_depth", 0.0) or 0.0) or r
            self._slide_notch(page, Vector((sx * W, y, 0.0)), Vector((sx, 0.0, 0.0)),
                              Vector((0.0, 1.0, 0.0)), r, deep, lab)
        self.pull.setdefault(uid, 0.0)
        side = Vector((0.0, sx, 0.0))

        def height(at):  # (up through the first slit, down through the second)
            k = max(0.0, min(1.0, min(at - x1, x2 - at) / 3.0 + 0.5))
            return under + (over - under) * k

        def part(a, b, polys):
            mid = 0.5 * (a + b)

            def pose(q, mid=mid):
                at = mid + T * q
                e = Vector((sx * 3.0, 0.0, height(at + 1.5) - height(at - 1.5))).normalized()
                return frame(Vector((sx * at, y, height(at))) - e * mid, e, side)

            self._sheet(m, "Woven", "woven strip", polys, pose, planar=True, under=True)

        # banded where it passes a slit, long pieces elsewhere
        part(start, x1 - T, [_rect(start, x1 - T, -0.5 * w - wing, 0.5 * w + wing)])
        marks = sorted({x1 - T, x1 + 2.0, max(x1 + 2.0, x2 - T - 2.0), x2 + 2.0, end})
        for a, b in zip(marks, marks[1:]):
            if b - a < 1e-6:
                continue
            crosses = any(a < s + 2.0 and b + T > s - 2.0 for s in (x1, x2))
            for c, d in (_cuts(a, b) if crosses and b <= x2 + 2.0 + 1e-6 else [(a, b)]):
                part(c, d, [_rect(c, d, -0.5 * w, 0.5 * w)])
        tab = x2 + 1.0  # (the side tab, just past the second slit at rest)
        part(tab, tab + 6.0, [_rect(tab, tab + 6.0, 0.5 * w, 0.5 * w + wing)])
        self._joined(f"Auto{uid}Woven")
        for n_ in self.pieces[f"Auto{uid}Woven"].panels:
            self.soft.add(frozenset((n_, page)))
        # the two pictures: what shows at rest, and pulled right out
        self.marks[f"Auto{uid}Woven"] = [
            [(a, -0.5 * w), (a + show, -0.5 * w), (a + show, 0.5 * w), (a, 0.5 * w)]
            for a in (x1, x1 - T)]
        self.slides[uid] = dict(label=lab, travel=T)

    def _page_strip(self, m):
        """116 (and its flap) and 117."""
        uid, lab = m["uid"], m["label"]
        style = m["slide_style"]
        left = m.get("side", "R") == "L"
        sx = -1.0 if left else 1.0
        this, far = ("Page.L", "Page.R") if left else ("Page.R", "Page.L")
        x, y = float(m["x"]), float(m["y"])
        H = max(4.0, float(m.get("auto_reach", 8.0)))
        w = max(STRIP + 12.0, float(m.get("slide_w", 30.0)))
        h = max(12.0, float(m.get("slide_h", 30.0)))
        th = float(self.card.get("thickness", 0.0) or 0.0)
        under, over = -(th + 2 * TAB_LIFT), 2 * TAB_LIFT
        if not (H + TAB <= self.W and x <= self.W and 0.0 <= y <= self.H):
            self.warn(f"{lab}: off the page; skipped")
            return
        # where the strip goes down and comes up again, from the spine
        if style == "BOW":
            s, s2 = x - GAP, x + GAP
        else:
            s = H + 8.0
            s2 = s + 10.0
        if s < H + 4.0:
            self.warn(f"{lab}: too near the spine for its strip; move it out, or glue the "
                      f"strip nearer the spine (skipped)")
            return
        pa, pf = self.panels[this].asm, self.panels[far].asm

        def drawn(t):  # (strip drawn out from under the page)
            return math.sqrt(s * s + H * H - 2 * s * H * math.cos(math.radians(t))) - (s - H)

        flap = bow = None
        if style == "AUTOFLAP":
            turn = math.radians(max(20.0, min(180.0, float(m.get("slide_turn", 170.0)))))
            F, c = x - s2, math.cos(turn)
            down = F * (1.0 - c) - 2.0 * H
            G = 2.0 * H * (F - H) / down if down > 1e-6 else -1.0
            if not 0.0 < G <= F:
                self.warn(f"{lab}: the flap can't turn that far from here; move it away "
                          f"from the spine, or turn it further (skipped)")
                return
            if G + 6.0 > h:
                self.warn(f"{lab}: its strip is glued {G:.0f} mm up the flap; make the flap "
                          f"at least {G + 6.0:.0f} mm high (skipped)")
                return
            run = F + G + 6.0  # (top side: slit to the glued end)

            def flap(t):
                r = F + G - drawn(t)
                k = (r * r - F * F - G * G) / (2 * F * G)
                return math.acos(max(-1.0, min(1.0, k)))
        elif style == "BOW":
            if h - 2 * H < GAP + 6.0:
                self.warn(f"{lab}: the bowing piece is too short for its strip to pull; "
                          f"make it at least {2 * H + GAP + 6.0:.0f} mm long (skipped)")
                return
            run = x + h - s2

            def bow(t):  # (the turn between one band and the next)
                n = len(_cuts(0.0, h))
                want = (h - drawn(t)) / h
                lo, hi = 0.0, 2 * math.pi / n
                for _ in range(50):
                    d = 0.5 * (lo + hi)
                    got = math.sin(0.5 * n * d) / (n * math.sin(0.5 * d))
                    lo, hi = (d, hi) if got > want else (lo, d)
                return lo
        else:
            run = max(2.0 * H + 14.0, x - s2)
        if s2 + run > self.W + 0.5:
            self.warn(f"{lab}: it runs off the page; move it towards the spine or make it "
                      f"smaller")
        for at in (s, s2):
            if not self._slit(m, at, y, STRIP):
                return

        total_far = TAB + (s - H)  # (+ drawn(t): the stretch over the spine)

        def strip_at(sig, t):
            """The strip's point and heading, sig along it from its glued end."""
            inv = pa(t).inverted()
            P = inv @ (pf(t) @ Vector((-sx * H, y, over)))
            S = Vector((sx * s, y, over))
            chord = total_far - TAB + drawn(t)
            if sig <= TAB:
                e = (inv.to_3x3() @ (pf(t).to_3x3() @ Vector((sx, 0.0, 0.0)))).normalized()
                return P + e * (sig - TAB), e
            sig -= TAB
            if sig <= chord:
                e = (S - P)
                e = e.normalized() if e.length > 1e-6 else Vector((sx, 0.0, 0.0))
                return P + e * sig, e
            sig -= chord
            e = Vector((sx, 0.0, 0.0))
            if sig <= s2 - s:
                return Vector((sx * (s + sig), y, under)), e
            sig -= s2 - s
            Q = Vector((sx * s2, y, over))
            if flap is None:
                return Q + e * sig, e
            a = flap(t)  # (straight to its place up the flap, then glued along it)
            up = Vector((sx * math.cos(a), 0.0, math.sin(a)))
            end = Vector((sx * x, y, over)) + up * G
            reach = end - Q
            if sig <= reach.length:
                e = reach.normalized() if reach.length > 1e-6 else e
                return Q + e * sig, e
            return end + up * (sig - reach.length), up

        length = TAB + (s - H) + (s2 - s) + run
        side = Vector((0.0, sx, 0.0))
        for a, b in [(0.0, TAB)] + _cuts(TAB, length):
            mid = 0.5 * (a + b)

            def pose(t, mid=mid):
                at, e = strip_at(mid, t)
                return frame(at - e * mid, e, side)

            self._sheet(m, "Strip", "automatic strip", [_rect(a, b, -STRIP / 2, STRIP / 2)],
                        pose, under=True)  # (it runs through the page)
        names = list(self.pieces[f"Auto{uid}Strip"].panels)
        self.fold_kind[frozenset(names[:2])] = "valley"  # (the glued end's crease)
        self._joined(f"Auto{uid}Strip")
        for n_ in names:
            self.soft.add(frozenset((n_, this)))
            self.soft.add(frozenset((n_, far)))

        half = 0.5 * STRIP + 0.5
        if flap is not None:
            def swing(t):
                a = flap(t)
                e = Vector((sx * math.cos(a), 0.0, math.sin(a)))
                return frame(Vector((sx * x, y, over)), e, side)

            self._sheet(m, "Flap", "flap", [_rect(0.0, h, -w / 2, w / 2)], swing)
            for y0, y1 in ((-w / 2, -half), (half, w / 2)):
                self._sheet(m, "Flap", "flap", [_rect(-8.0, 0.0, y0, y1)],
                            lambda t: frame(Vector((sx * x, y, TAB_LIFT)),
                                            Vector((sx, 0.0, 0.0)), side))
            names = list(self.pieces[f"Auto{uid}Flap"].panels)
            for n_ in names[1:]:
                self.fold_kind[frozenset((names[0], n_))] = "valley"
            # the space between the flap and the page beyond its hinge opens as
            # the card does: pop-ups stand in it (see Flaps._flap_gully)
            U = Vector((sx, 0.0, 0.0))
            Hd = Vector((0.0, sx, 0.0))  # (so the little card's face is up)
            self._gully[uid] = dict(
                page=this, H3=Vector((sx * x, y, 2 * TAB_LIFT)), U=U, Hd=Hd,
                amax=math.degrees(flap(self.tmax)), a0=0.0, Lf=h, Wf=w, flap=names[0],
                label=lab, angle=lambda t: math.degrees(flap(t)))
        if bow is not None:
            cells = _cuts(0.0, h)
            n = len(cells)

            def band(t, i):
                d = bow(t)
                at = Vector((sx * x, y, 3 * TAB_LIFT))
                for j, (a, b) in enumerate(cells[:i + 1]):
                    ang = d * (n - 1) / 2.0 - d * j
                    e = Vector((sx * math.cos(ang), 0.0, math.sin(ang)))
                    if j < i:
                        at = at + e * (b - a)
                return frame(at - e * cells[i][0], e, side)

            for i, (a, b) in enumerate(cells):
                self._sheet(m, "Bow", "bowing piece", [_rect(a, b, -w / 2, w / 2)],
                            lambda t, i=i: band(t, i))
            self._joined(f"Auto{uid}Bow")
            foot = self._sheet(m, "Foot", "bowing piece", [_rect(-8.0, 0.0, -w / 2, w / 2)],
                               lambda t: frame(Vector((sx * x, y, 3 * TAB_LIFT)),
                                               Vector((sx, 0.0, 0.0)), side))
            first = self.pieces[f"Auto{uid}Bow"].panels[0]
            self.fold_kind[frozenset((first, foot.name))] = "valley"

    def _shutters(self, m):
        """119: a strip folded into a box behind a window. Its two ends are
        shutters; pulled apart they draw the walls upright and the back away,
        with picture bars hung through slots in the walls."""
        uid, lab = m["uid"], m["label"]
        left = m.get("side", "R") == "L"
        sx = -1.0 if left else 1.0
        page = "Page.L" if left else "Page.R"
        X = sx * float(m["x"])
        y = float(m["y"])
        A = max(16.0, float(m.get("slide_w", 30.0)))  # (the window's width)
        h = max(16.0, float(m.get("slide_h", 30.0)))
        B = 0.5 * A  # (a wall)
        K = A + 8.0  # (the slits the pull tabs come up through, from the middle)
        C = K - B - 1.0  # (a shutter: it never reaches its slit)
        tail = B + 13.0  # (its pull tab beyond it)
        layers = max(1, min(3, int(m.get("link_arms", 2))))
        th = float(self.card.get("thickness", 0.0) or 0.0)
        z0 = -(th + 2 * TAB_LIFT)
        self.pull.setdefault(uid, 0.0)
        reach = B + C + tail  # (from the middle to a tab's end, pulled)
        if not (reach <= float(m["x"]) + 0.5 and float(m["x"]) + reach <= self.W + 0.5
                and 0.5 * h <= y <= self.H - 0.5 * h):
            self.warn(f"{lab}: its pull tabs don't fit; it needs {reach:.0f} mm each side "
                      f"of the window's middle")
        win = _rect(X - B, X + B, y - h / 2, y + h / 2)
        if self.carve("Card", win, {page}, lab) is None:
            return
        side = Vector((0.0, 1.0, 0.0))

        def shape(q):  # (the walls' front crease from the middle, their depth)
            u = B * max(0.0005, min(1.0, q))
            return u, math.sqrt(B * B - (B - u) ** 2)

        def along(p0, x0, p1, x1):
            """The frame putting pattern x0 at p0 and x1 at p1 (xz points)."""
            e = Vector((p1[0] - p0[0], 0.0, p1[1] - p0[1])).normalized()
            return frame(Vector((X + p0[0], y, p0[1])) - e * x0, e, side)

        lift = TAB_LIFT

        def part(k, q):
            u, d = shape(q)
            if k == 0:  # left shutter
                return along((-u - C, z0), -2 * B - C, (-u, z0), -2 * B)
            if k == 1:  # left wall
                return along((-u, z0 - lift), -2 * B, (-B, z0 - d - lift), -B)
            if k == 2:  # back
                return along((-B, z0 - d - 2 * lift), -B, (B, z0 - d - 2 * lift), B)
            if k == 3:
                return along((B, z0 - d - lift), B, (u, z0 - lift), 2 * B)
            return along((u, z0), 2 * B, (u + C, z0), 2 * B + C)

        xs = (-2 * B - C, -2 * B, -B, B, 2 * B, 2 * B + C)
        for k in range(5):
            self._sheet(m, "Main", "shutters and scene",
                        [_rect(xs[k], xs[k + 1], -h / 2 - 3.0, h / 2 + 3.0)],
                        lambda q, k=k: part(k, q), planar=True, under=True)
        names = list(self.pieces[f"Auto{uid}Main"].panels)
        for i, kind in enumerate(("mountain", "valley", "valley", "mountain")):
            self.fold_kind[frozenset(names[i:i + 2])] = kind
        self.slides[uid] = dict(label=lab, travel=B)  # (it gets its Pull slider)
        # picture bars, hung through slots s from the walls' front creases
        for i in range(layers):
            s = B * (i + 1) / (layers + 1.0)
            ym = -h / 2 + 7.0 + 0.3 * h * i / max(1, layers)
            slot = [_rect(px - 0.8, px + 0.8, ym - 4.5, ym + 4.5)
                    for px in (-2 * B + s, 2 * B - s)]
            self.slots.setdefault(f"Auto{uid}Main", []).extend(slot)

            def hung(q, s=s, i=i):
                _, d = shape(q)
                return frame(Vector((X, y, z0 - s / B * d - (1.2 + 0.1 * i) * lift)),
                             (1, 0, 0), side)

            half = max(3.0, s - 1.0)  # (between the slots when shut)
            cells = [_rect(-B - 5.0, B + 5.0, ym - 4.0, ym + 4.0),
                     _rect(-half, half, ym + 4.0, min(ym + 4.0 + 0.45 * h, h / 2))]
            self._sheet(m, f"Bar{i + 1}", f"picture bar {i + 1}", cells, hung, planar=True,
                        under=True)
        # the pull tabs: under the page to their slits, then on top
        th_ = max(10.0, 0.5 * h)
        for sgn, name in ((-1.0, "Main"), (1.0, "Main")):
            cut = _rect(X + sgn * K - 0.8, X + sgn * K + 0.8, y - th_ / 2 - 1.0,
                        y + th_ / 2 + 1.0)
            if self.carve("Card", cut, {page}, lab) is None:
                return
        for sgn in (-1.0, 1.0):
            for a, b in _cuts(C, C + tail):
                mid = 0.5 * (a + b)

                def tab_pose(q, sgn=sgn, mid=mid):
                    u, _ = shape(q)
                    z = 2 * TAB_LIFT if u + mid > K else z0
                    # (pattern x runs on from the shutter's end)
                    return Matrix.Translation(Vector((X + sgn * (u - 2 * B), y, z)))

                pa_, pb_ = sorted((sgn * (2 * B + a), sgn * (2 * B + b)))
                self._sheet(m, "Main", "shutters and scene",
                            [_rect(pa_, pb_, -th_ / 2, th_ / 2)], tab_pose, planar=True,
                            under=True)
        names = list(self.pieces[f"Auto{uid}Main"].panels)
        half_ = (len(names) - 5) // 2
        for run, end in ((names[5:5 + half_], names[0]), (names[5 + half_:], names[4])):
            for a_, b_ in zip([end] + run, run):
                self.fold_kind[frozenset((a_, b_))] = "skip"
                self.soft.add(frozenset((a_, b_)))
        # sleeves beside the window, holding the shutters to the page
        mid_ = 0.5 * (B + 4.0 + K - 3.0)
        for i, c in enumerate((-mid_, mid_)):
            self._sheet(m, f"Sleeve{i + 1}", f"sleeve {i + 1}",
                        [_rect(-(K - B - 7.0) / 2, (K - B - 7.0) / 2, -h / 2 - 12.0,
                               h / 2 + 12.0)],
                        lambda q, c=c: Matrix.Translation(Vector((X + c, y, z0 - 3 * lift))),
                        planar=True, under=True)
