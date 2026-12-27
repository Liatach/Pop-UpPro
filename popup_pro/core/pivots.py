"""Pivot hinges: a disc of card turning on a face, held by a paper hub
through a hole in it. Mixed into Model (model.py)."""
import itertools
import math

from mathutils import Matrix, Vector

from .base import Hinge, Panel, Piece, TAB_LIFT, halfplanes, poly_area
from .geom import ccw, clip_halfplane


def _circle(r, n=40, c=(0.0, 0.0)):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def _clip(poly, *planes):
    for n_, c_ in planes:
        poly = clip_halfplane(poly, n_, c_)
        if len(poly) < 3:
            return []
    return poly


WAVE, WAVE_LONG = 2.5, 8.0  # a wavy edge: how deep, and how long each scallop


def _window(shape, w, h, r, a):
    """A window's outline as convex cells: centred r from the axle, at angle a
    round from up (anticlockwise). RECT: w across, h out. ARC: its top and
    bottom arcs about the axle, w long half way. CIRCLE: w across."""
    up, across = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))
    c = (r * up[0], r * up[1])
    if shape == "CIRCLE":
        return [_circle(0.5 * w, 32, c)]
    if shape == "ARC":
        half = 0.5 * w / r
        n = max(2, int(math.ceil(half / math.radians(5.0))))

        def pt(rr, k):
            b = a - half + 2.0 * half * k / n + 0.5 * math.pi
            return (rr * math.cos(b), rr * math.sin(b))
        r0, r1 = max(0.5, r - 0.5 * h), r + 0.5 * h
        return [ccw([pt(r0, k), pt(r1, k), pt(r1, k + 1), pt(r0, k + 1)]) for k in range(n)]
    return [ccw([(c[0] + u * across[0] + v * up[0], c[1] + u * across[1] + v * up[1])
                 for u, v in ((-0.5 * w, -0.5 * h), (0.5 * w, -0.5 * h), (0.5 * w, 0.5 * h),
                              (-0.5 * w, 0.5 * h))])]


def _edge_distance(p, poly):
    """How far point p is from a polygon's outline."""
    best = 1e30
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        s = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
        best = min(best, math.hypot(p[0] - ax - s * dx, p[1] - ay - s * dy))
    return best


def _crowded(a, b):
    """Two shapes (lists of convex cells) overlapping, or under 2 mm apart."""
    gap = min(_edge_distance(p, d) for x, y in ((a, b), (b, a))
              for c in x for p in c for d in y)
    for c in a:
        for d in b:
            cut = c
            for n_, c_ in halfplanes(ccw(d)):
                cut = clip_halfplane(cut, n_, c_) if len(cut) >= 3 else cut
            if len(cut) >= 3 and abs(poly_area(cut)) > 0.1:
                return True
    return gap < 2.0


class Pivots:
    """A pivot hinge. The turning disc (Size across, with a handle and a
    window if wanted) sits on a face, held by a hub through a hole at its
    centre. Two hubs:

    * Hub: a small disc glued on the face, two arms cut and scored in it
      folded up through the hole and flat again on top, a cap disc glued over
      them.
    * Paper fastener (four pac-men): two pac-men interlocked under the disc,
      glued on the face, their tabs up through the hole; two more
      interlocked on top, the tabs folded down and glued on them.

    It turns by its Turn slider (the flaps' Pull), with the spread open only,
    as far as Turn (degrees); the movement test turns it and back. Things
    can be glued on the disc (they turn with it) or on the hub's top (they
    don't).

    Behind (a disc on one of the card's pages only): the same, under the
    page, with a window cut in the page to see the disc through."""

    def _pivot_notch(self, m, face, B, R, hub, wins):
        """A half-round bite out of the page's nearest open edge, to get a
        thumb to the rim of the disc behind it."""
        lab = m["label"]
        rn = 0.5 * max(8.0, float(m.get("pivot_notch_size", 24.0)))
        deep = float(m.get("pivot_notch_depth", 0.0) or 0.0) or rn
        x, y = B.col[3][0], B.col[3][1]  # (the axle, on the page)
        side = -1.0 if face == "Page.L" else 1.0
        # (how far, the notch's middle, the way into the page)
        d, c, inward = min((self.W - side * x, (side * self.W, y), (-side, 0.0)),
                           (y, (x, 0.0), (0.0, 1.0)),
                           (self.H - y, (x, self.H), (0.0, -1.0)))
        along = (-inward[1], inward[0])
        half = [(c[0] + rn * math.cos(a) * along[0] + deep * math.sin(a) * inward[0],
                 c[1] + rn * math.cos(a) * along[1] + deep * math.sin(a) * inward[1])
                for a in (math.pi * k / 16 for k in range(17))]
        if R - (d - deep) < 3.0:
            self.warn(f"{lab}: its disc doesn't reach the thumb notch (make it at least "
                      f"{2.0 * (d - deep + 3.0):.0f} mm across, or move it nearer the edge)")
        if d - deep < hub + 1.0:
            self.warn(f"{lab}: the thumb notch uncovers the hub (make the notch smaller "
                      f"or move the disc in from the edge)")
        # (the notch as the windows see it: about the axle, in the disc's frame)
        Bi = B.inverted()
        local = [(Bi @ Vector((u, v, 0.0))).to_2d()[:] for u, v in half]
        if any(_crowded([ccw(local)], w) for w in wins):
            self.warn(f"{lab}: a window runs into the thumb notch (turn the windows round "
                      f"the axle, or move them in)")
        self.carve("Card", half, {face}, lab)

    def _pivot_windows(self, m, face, B, R, Ri, hub):
        """The windows cut in the page over a disc behind it: one to five,
        evenly round the axle."""
        lab = m["label"]
        n = max(1, min(5, int(m.get("pivot_windows", 1))))
        shape = m.get("pivot_win_shape", "RECT")
        w = max(2.0, float(m.get("pivot_win_w", 12.0)))
        h = w if shape == "CIRCLE" else max(2.0, float(m.get("pivot_win_h", 10.0)))
        r = float(m.get("pivot_win_r", 0.0)) or 0.62 * R
        place = m.get("pivot_win_place", "EVEN")
        if place == "STEP":  # each window a step further out than the one before
            step = float(m.get("pivot_win_step", 3.0))
            if not float(m.get("pivot_win_r", 0.0)):
                r -= 0.5 * step * (n - 1)  # (spread about the usual distance)
            radii = [max(1.0, r + step * k) for k in range(n)]
        elif place == "EACH":
            radii = [float(m.get(f"pivot_win_r{k + 1}", 0.0)) or r for k in range(n)]
        else:
            radii = [r] * n
        first = math.radians(float(m.get("pivot_win_at", 0.0)))
        wins = []
        for k, rk in enumerate(radii):
            wk = w
            if shape == "ARC" and w / rk > 2.0 * math.pi / n - 0.1:
                wk = (2.0 * math.pi / n - 0.1) * rk
                self.warn(f"{lab}: {n} windows that long don't fit round the axle; made "
                          f"{wk:.0f} mm long")
            wins.append(_window(shape, wk, h, rk, first + 2.0 * math.pi * k / n))
        pts = [q for cells in wins for c in cells for q in c]
        if max(math.hypot(*q) for q in pts) > Ri - 1.0:
            self.warn(f"{lab}: a window reaches past the disc's edge (make the windows "
                      f"smaller or nearer the axle, or the disc bigger)")
        if min(_edge_distance((0.0, 0.0), c) for cells in wins for c in cells) < hub + 1.0:
            self.warn(f"{lab}: a window uncovers the hub (move the windows further out "
                      f"or make them smaller)")
        for a, b in itertools.combinations(wins, 2):  # (card left between them)
            if _crowded(a, b):
                self.warn(f"{lab}: its windows run into each other (fewer or smaller, "
                          f"or further out)")
                break
        if m.get("pivot_notch"):
            self._pivot_notch(m, face, B, R, hub, wins)
        for cells in wins:
            for c in cells:
                page = [(B @ Vector((u, v, 0.0))).to_2d()[:] for u, v in c]
                if self.carve("Card", page, {face}, lab) is None:
                    return

    def _pivot(self, m):
        from .openings import face_frame
        uid, lab = m["uid"], m["label"]
        face = m.get("face") or "Page.R"
        if face not in self.panels:
            self.warn(f"{lab}: pick the face it turns on; skipped")
            return
        fr = face_frame(self, face)
        if fr is None:
            self.warn(f"{lab}: its face has no paper; skipped")
            return
        origin, across, up, _ = fr
        R = 0.5 * float(m.get("img_w", 60.0))
        hub = float(m.get("pivot_hub", 9.0))
        if R < hub + 4.0:
            R = hub + 4.0
            self.warn(f"{lab}: disc made {2 * R:.0f} mm across to clear its hub")
        x0, y0 = float(m.get("x", 0.0)), float(m.get("y", 30.0))
        c = (origin[0] + x0 * across[0] + y0 * up[0], origin[1] + x0 * across[1] + y0 * up[1])
        B = Matrix(((across[0], up[0], 0.0, c[0]), (across[1], up[1], 0.0, c[1]),
                    (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
        deg = float(m.get("pivot_turn", 90.0))
        A = math.radians(deg)
        self.pull.setdefault(uid, 0.0)
        fa = self.panels[face].asm
        L = TAB_LIFT

        # behind the page: everything mirrored under it, and the window in the
        # page itself
        behind = bool(m.get("pivot_behind"))
        if behind and face not in ("Page.L", "Page.R"):
            self.warn(f"{lab}: only a disc on one of the card's pages can go behind it; "
                      f"put on the face")
            behind = False
        sg = -1.0 if behind else 1.0
        low = float(self.card.get("thickness", 0.0) or 0.0) if behind else 0.0

        def at(z):
            M = B @ Matrix.Translation((0.0, 0.0, sg * z * L - low))
            return lambda t, M=M: fa(t) @ M

        style = m.get("pivot_style", "HUB")
        rh = 0.55 * hub if style == "HUB" else 0.6 * hub  # (the hole in the disc)
        # ---- the disc, turning about the face's normal
        n0 = len(self.order)
        pd = f"Pivot{uid}"
        self.add_piece(Piece(pd, lab, 1 + uid, (0.0, 0.0)))
        hl = float(m.get("pivot_handle", 0.0))
        wavy = bool(m.get("pivot_wavy"))
        Ri = R  # (the edge, or a wavy edge's troughs)
        if wavy:
            Ri = R - min(WAVE, max(0.0, R - hub - 4.0))
        nw = max(12, int(round(2.0 * math.pi * R / WAVE_LONG))) if wavy else 48
        disc = _circle(Ri, nw)
        polys = [disc]
        if wavy and R - Ri > 0.3:
            # a scallop on each side of the inner outline, none under the handle
            step = 2.0 * math.pi / nw
            a_h = math.radians(float(m.get("turn", 0.0))) + 0.5 * math.pi
            clear = math.asin(min(0.9, min(0.25 * R, 8.0) / Ri)) if hl > 0.1 else -1.0
            for k in range(nw):
                off = math.remainder((k + 0.5) * step - a_h, 2.0 * math.pi)
                if abs(off) < clear + 0.5 * step:
                    continue
                lobe = []
                for j in range(7):
                    r_ = Ri + (R - Ri) * math.sin(math.pi * j / 6.0)
                    a_ = (k + j / 6.0) * step
                    lobe.append((r_ * math.cos(a_), r_ * math.sin(a_)))
                polys.append(ccw(lobe))
        if hl > 0.1:
            a = math.radians(float(m.get("turn", 0.0)))
            d_ = (-math.sin(a), math.cos(a))  # (up the face, turned)
            n_ = (d_[1], -d_[0])
            hw = min(0.25 * R, 8.0)
            # built out from the disc's own edges, so the two meet exactly (an
            # overlap would leave a cut line across the handle's foot)
            out = []
            for i in range(len(disc)):
                # this edge in the handle's frame: (across it, out along it)
                e = [(p_[0] * n_[0] + p_[1] * n_[1], p_[0] * d_[0] + p_[1] * d_[1])
                     for p_ in (disc[i], disc[(i + 1) % len(disc)])]
                (u0, v0), (u1, v1) = sorted(e)
                lo, hi = max(u0, -hw), min(u1, hw)
                if v0 + v1 <= 0.0 or hi - lo < 1e-6 or u1 - u0 < 1e-9:
                    continue
                at_u = lambda u: v0 + (v1 - v0) * (u - u0) / (u1 - u0)  # noqa: E731
                out.append([(u * n_[0] + v * d_[0], u * n_[1] + v * d_[1]) for u, v in
                            ((lo, at_u(lo)), (hi, at_u(hi)), (hi, R + hl), (lo, R + hl))])
            polys += [ccw(q) for q in out]
        Kx = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        Hp = B @ Matrix.Translation((0.0, 0.0, sg * 2 * L - low)) @ Kx
        Fc = Kx.copy()
        Fci = Fc.inverted()

        def asm_disc(t):
            return fa(t) @ Hp @ Matrix.Rotation(A * self.pull_q(uid, t), 4, "Y") @ Fci

        p = self.add(Panel(f"{pd}.Disc", pd, "panel", [ccw(q) for q in polys], asm_disc, face,
                           Hinge(Hp, Fc, "PULL", dict(var="p", uid=uid, fn=lambda q: A * q,
                                                      expr=f"radians({deg:.6g}*p)")),
                           f"{lab}: disc"))
        self.carve(pd, _circle(rh, 24), {p.name}, lab)
        if m.get("pivot_window") and not behind:
            # a window part way out, up the disc: what's under it shows through
            wy, ww, wh = 0.62 * R, 0.4 * R, 0.3 * R
            if wy - 0.5 * wh > rh + 2.0:
                self.carve(pd, [(-0.5 * ww, wy - 0.5 * wh), (0.5 * ww, wy - 0.5 * wh),
                                (0.5 * ww, wy + 0.5 * wh), (-0.5 * ww, wy + 0.5 * wh)],
                           {p.name}, lab)
        if behind:
            self._pivot_windows(m, face, B, R, Ri, hub)
            xs = [(B @ Vector((u, v, 0.0))).x for u, v in _circle(R, 48)]
            if (face == "Page.L" and max(xs) > -0.5) or (face == "Page.R" and min(xs) < 0.5):
                self.warn(f"{lab}: the disc behind the page crosses the spine, so the card "
                          f"can't close; move it out or make it smaller")
        # ---- the hub: fixed on the face, under and over the disc
        if style == "HUB":
            ph = f"Hub{uid}"
            self.add_piece(Piece(ph, f"{lab} hub", 700 + uid, (0.0, 0.0)))
            ra, s_, aw = hub, 0.5 * rh * 1.6, 0.42 * hub  # (stem half-width, arm half-width)
            s_ = min(s_, rh - 0.5)
            base = _circle(ra, 32)
            parts = [_clip(base, ((1, 0), -s_), ((-1, 0), -s_))]
            for sx in (1, -1):
                for sy in (1, -1):
                    parts.append(_clip(base, ((sx, 0), s_), ((0, sy), aw)))
            self.add(Panel(f"{ph}.Base", ph, "tab", [ccw(q) for q in parts if q], at(1.0), face,
                           None, f"{lab}: hub, glued on the face"))
            arms = []
            for sx in (1, -1):
                arms.append(_clip(base, ((sx, 0), s_), ((0, 1), -aw), ((0, -1), -aw)))
            self.add(Panel(f"{ph}.Arms", ph, "tab", [ccw(q) for q in arms if q], at(3.0), face,
                           None, f"{lab}: hub arms, up through the hole and out flat"))
            pc = f"HubCap{uid}"
            self.add_piece(Piece(pc, f"{lab} cap", 960 - uid % 40, (0.0, 0.0)))
            self.add(Panel(f"{pc}.Cap", pc, "tab", [_circle(0.85 * hub, 32)], at(4.0), face,
                           None, f"{lab}: cap, glued on the arms"))
            top = f"{pc}.Cap"
        else:
            # four pac-men: each a disc with a quarter mouth; the lower two
            # have a tab hinged on the mouth's edge at the centre, up through
            # the hole and folded down on the upper pair
            tw = 0.5 * rh * 1.4
            tl = 0.9 * hub
            top = None
            for k, (z, turn, tab) in enumerate(((1.0, 0.0, True), (1.5, 180.0, True),
                                                (3.0, 90.0, False), (3.5, 270.0, False))):
                pk = f"Pac{uid}_{k + 1}"
                self.add_piece(Piece(pk, f"{lab} pac-man {k + 1}", 860 + 4 * (uid % 25) + k,
                                     (0.0, 0.0)))
                body = _clip(_circle(hub, 36), ((-1, 0), 0.0))  # (left half)
                q1 = _clip(_circle(hub, 36), ((1, 0), 0.0), ((0, -1), 0.0))  # (lower right)
                polys = [ccw(body), ccw(q1)]
                rot = Matrix.Rotation(math.radians(turn), 4, "Z")
                pan = self.add(Panel(f"{pk}.Body", pk, "tab", polys,
                                     (lambda t, f=at(z), rot=rot: f(t) @ rot), face, None,
                                     f"{lab}: pac-man {'under' if k < 2 else 'over'} the disc"))
                if tab:
                    tb = ccw([(0.0, 0.0), (tw, 0.0), (tw, tl), (0.0, tl)])
                    self.add(Panel(f"{pk}.Tab", pk, "tab", [tb],
                                   (lambda t, f=at(4.0 + 0.5 * k), rot=rot: f(t) @ rot), face,
                                   None, f"{lab}: tab up through the hole, glued down on top"))
                top = pan.name
        if behind:
            for name in self.order[n0:]:
                self.panels[name].outside = True  # (under the page)
            top = None  # (nothing to stand on under there)
        self.pivots[uid] = dict(label=lab, disc=f"{pd}.Disc", top=top, turn=deg)
        self.stack_ok.add(frozenset((lab, self.panels[face].label.split(":")[0])))
