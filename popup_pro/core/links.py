"""Pull-strip linkages on paper hubs (Birmingham 105-107, 109-111, 113).

A strip under the page drives flat card parts that turn on hubs: a pivot
whose tail is caught on the strip, bars linking it to other parts, and
pictures coming out through slits. Every part lies flat against the page, so
each is a pose in the page's plane worked out from the pull.

model.py has the module's overview and the Model class."""
import math

from mathutils import Matrix, Vector

from .base import Hinge, Panel, Piece, TAB_LIFT
from .geom import Z, ccw, clip_halfplane, frame
from .pivots import _circle
from .pullslides import EAR_LONG, EAR_REACH, GLUE_END, STRAP

LINK_STYLES = ("PIVOT", "ROCK", "BAR", "RETRACT", "ARMS", "SWOOP", "DANCERS")


def _dir(a):
    return Vector((math.cos(a), math.sin(a), 0.0))


def _ang(v):
    return math.atan2(v.y, v.x)


def _rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _meet(a, ra, b, rb, near):
    """Where circles about a and b cross, the one nearer `near`; None if
    they don't."""
    d = b - a
    L = d.length
    if L < 1e-9 or L > ra + rb + 1e-9 or L < abs(ra - rb) - 1e-9:
        return None
    x = (ra * ra - rb * rb + L * L) / (2.0 * L)
    h = math.sqrt(max(ra * ra - x * x, 0.0))
    e = d / L
    p = a + e * x
    n = Z.cross(e) * h
    return min((p + n, p - n), key=lambda q: (q - near).length)


class Links:
    """Pull-strip linkage builders. Mixed into Model (model.py)."""

    def _links(self, m):
        uid, lab = m["uid"], m["label"]
        W = self.W
        style = m["slide_style"]
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        O = Vector((-float(m["x"]) if left else float(m["x"]), float(m["y"]), 0.0))
        way = m.get("slide_dir", "SIDE")
        pdir = {"SIDE": Vector((-1.0 if left else 1.0, 0.0, 0.0)),
                "TOP": Vector((0.0, 1.0, 0.0)), "BOTTOM": Vector((0.0, -1.0, 0.0))}[way]
        u = Vector((0.0, 1.0, 0.0)) if way == "SIDE" else \
            Vector((-1.0 if left else 1.0, 0.0, 0.0))
        d = max(14.0, float(m.get("slide_reach", 30.0)))  # (pivot to strip)
        travel = float(m.get("slide_travel", 0.0) or 0.0) or 0.7 * d
        w = max(8.0, float(m.get("slide_w", 30.0)))
        h = max(12.0, float(m.get("slide_h", 30.0)))
        th = float(self.card.get("thickness", 0.0) or 0.0)
        self.pull.setdefault(uid, 0.0)
        if not (0.0 <= abs(O.x) <= W and 0.0 <= O.y <= self.H):
            self.warn(f"{lab}: its pivot is off the page; skipped")
            return
        k = dict(uid=uid, lab=lab, page=page, O=O, pdir=pdir, u=u, d=d, travel=travel, w=w,
                 h=h, th=th, m=m, ang=_ang(u), bodies=0, left=left)
        c = travel / d
        sign = 1.0 if u.dot(Z.cross(pdir)) > 0.0 else -1.0
        k["turn"] = lambda q: sign * math.atan(c * (q - 0.5))  # (of a pivot's tail)
        k["swing"] = math.atan(0.5 * c)
        k["sign"] = sign
        n0 = len(self.order)
        getattr(self, f"_link_{style.lower()}")(k)
        if len(self.order) > n0:  # (built: it gets its Pull slider)
            self._clear_strap(k)
            self.slides[uid] = dict(label=lab, travel=travel)

    # ------------------------------------------------------- shared parts
    def _link_strip(self, k, S):
        """The pull strip under the page, its middle passing through S when
        half pulled, with stops, a guide strap and (if asked) a thumb notch."""
        uid, lab, page, pdir, travel = (k["uid"], k["lab"], k["page"], k["pdir"],
                                        k["travel"])
        W, H = self.W, self.H
        side = Z.cross(pdir)
        way = k["m"].get("slide_dir", "SIDE")
        E, back = {"SIDE": (W - abs(S.x), abs(S.x)), "TOP": (H - S.y, S.y),
                   "BOTTOM": (S.y, H - S.y)}[way]
        half = 6.0
        lo, hi = -0.5 * travel - 8.0, E + float(k["m"].get("pull_out", 30.0))
        if -lo > back + 1e-6:
            self.warn(f"{lab}: the strip's tail doesn't fit; move it towards its exit")
        across = S.y if way == "SIDE" else abs(S.x)
        room = H - S.y if way == "SIDE" else W - abs(S.x)
        if min(across, room) < half + EAR_REACH:
            self.warn(f"{lab}: its pull strip runs off the page; move it in")
        notch = 0.5 * float(k["m"].get("pivot_notch_size", 24.0)) \
            if k["m"].get("pivot_notch") else 0.0
        if notch and notch < half + 2.0:
            notch = half + 2.0
        deep = (float(k["m"].get("pivot_notch_depth", 0.0) or 0.0) or notch) if notch else 0.0
        nearest = E - max(1.0, deep + 1.0) - STRAP - EAR_LONG
        clear = max(0.5 * travel + 8.0, lo + travel + EAR_LONG + 1.0)
        s0 = min(nearest, max(clear, nearest - travel))
        if s0 < clear:
            self.warn(f"{lab}: no room for its guide strap near the edge "
                      f"({clear - s0:.0f} mm more needed)")
        ps = f"Slide{uid}"
        pa = self.panels[page].asm
        M0 = frame(S + lo * pdir - (3 * TAB_LIFT + 2 * k["th"]) * Z, pdir, side)
        Fs = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))

        def at(q):
            return travel * q

        def moving(t):
            return pa(t) @ Matrix.Translation(at(self.pull_q(uid, t) - 0.5) * pdir) @ M0

        strip = [_rect(0.0, hi - lo, -half, half), _rect(-lo - 5.0, -lo + 5.0, half, half + 5.0)]
        for s in (s0 - travel - EAR_LONG, s0 + STRAP):  # the stops
            for y0, y1 in ((-half - EAR_REACH, -half), (half, half + EAR_REACH)):
                strip.append(_rect(s - lo, s - lo + EAR_LONG, y0, y1))
        self.add_piece(Piece(ps, f"{lab} strip", 1 + uid, (-lo, 0.0)))
        base = Matrix.Translation(-0.5 * travel * pdir) @ M0
        under = self.add(Panel(f"{ps}.Strip", ps, "panel", strip, moving, page,
                               Hinge(base @ Fs, Fs, "SLIDE", dict(
                                   var="p", uid=uid, fn=at, expr=f"{travel:.9g}*p")),
                               f"{lab}: pull strip"))
        under.outside = True
        self.marks[ps] = [_circle(2.5, 16, (-lo, 0.0))]  # (the hole the arm goes through)
        self._straps(uid, [(f"Strap{uid}", f"{lab} guide strap", s0, half + 0.5)], page, under,
                     lo, base)
        if notch:
            self._slide_notch(page, S + E * pdir, pdir, side, notch, deep, lab)
        k["strap"] = (S, s0, lo, nearest, half, under)
        return under

    def _clear_strap(self, k):
        """The guide strap's glued ends mustn't lie in the way of anything
        turning behind the page: move it (and the strip's stops with it) towards
        the edge, past all that the moving parts sweep."""
        if "strap" not in k:
            return
        uid = k["uid"]
        S, s0, lo, nearest, half, under = k["strap"]
        pdir, side = k["pdir"], Z.cross(k["pdir"])
        band = half + 0.5 + GLUE_END + 0.5
        inv = self.panels[k["page"]].asm(self.tmax).inverted()
        keep = dict(self.pull)
        at = s0 - 0.5 * k["travel"]  # (the strap's near side, from S on the page)
        need = at
        for i in range(21):
            self.pull[uid] = i / 20.0
            for n in self.order:
                p = self.panels[n]
                if not (n.startswith(f"Link{uid}") and getattr(p, "outside", False)):
                    continue
                Mp = inv @ p.asm(self.tmax)
                for poly in p.polys:
                    pts = [Mp @ Vector((x, y, 0.0)) - S for x, y in poly]
                    cut = [(v.dot(pdir), v.dot(side)) for v in pts]
                    for s_ in (1.0, -1.0):  # (only what's level with the strap)
                        cut = clip_halfplane(cut, (0.0, s_), -band) if cut else cut
                    if cut:
                        need = max(need, max(x for x, _ in cut) + 1.0)
        self.pull.clear()
        self.pull.update(keep)
        move = min(need, nearest) - at
        if need > nearest + 1e-6:
            self.warn(f"{k['lab']}: a moving part fouls its guide strap; move it "
                      f"{need - nearest:.0f} mm further from the edge, or make it smaller")
        if move <= 1e-6:
            return

        def along(poly):
            return [(x + move, y) for x, y in poly]

        under.polys[2:6] = [along(q) for q in under.polys[2:6]]  # (the stops)
        for n in self.order:
            if n.startswith(f"Strap{uid}."):
                self.panels[n].polys = [along(q) for q in self.panels[n].polys]

    def _part(self, k, name, label, polys, pose, kind="panel"):
        """A flat part moving in the page's plane: pose(q) -> (origin, angle,
        height off the page). Below the page (height < 0) it isn't checked
        for fit."""
        uid, lab, page = k["uid"], k["lab"], k["page"]
        pc = f"Link{uid}{name}"
        if pc not in self.pieces:
            k["bodies"] += 1
            self.add_piece(Piece(pc, f"{lab} {label}", 700 + (uid * 7 + k["bodies"]) % 260,
                                 (0.0, 0.0)))
        pa = self.panels[page].asm
        n = len(self.pieces[pc].panels)

        def M(q):
            o, a, z = pose(q)
            return Matrix.Translation(o + z * Z) @ Matrix.Rotation(a, 4, "Z")

        def asm(t):
            return pa(t) @ M(self.pull_q(uid, t))

        p = self.add(Panel(f"{pc}.P{n}", pc, kind, [ccw(q) for q in polys], asm, page, None,
                           f"{lab}: {label}"))
        if p is None:
            return None
        p.planar = uid
        if all(pose(q)[2] < 0 for q in (0.0, 0.5, 1.0)):
            p.outside = True
        return p

    def _hub(self, k, name, at, z=1.0, r=5.0):
        """A small disc holding parts at a joint. at(q) -> the joint."""
        self._part(k, name, "hub", [_circle(r, 20)], lambda q: (at(q), 0.0, z))

    def _hole(self, k, c, r):
        return self.carve("Card", [(c.x + x, c.y + y) for x, y in _circle(r, 20)],
                          {k["page"]}, k["lab"]) is not None

    def _check_reach(self, k, names):
        """Warn when a part swings off its page or over the spine."""
        W, H = self.W, self.H
        keep = dict(self.pull)
        pa = self.panels[k["page"]].asm(self.tmax).inverted()
        off = False
        for q in (0.0, 0.25, 0.5, 0.75, 1.0):
            self.pull[k["uid"]] = q
            for n in names:
                p = self.panels.get(n)
                if p is None or getattr(p, "outside", False):
                    continue
                Mp = pa @ p.asm(self.tmax)
                for poly in p.polys:
                    for x, y in poly:
                        v = Mp @ Vector((x, y, 0.0))
                        ax = -v.x if k["left"] else v.x
                        off |= ax < -0.5 or ax > W + 0.5 or v.y < -0.5 or v.y > H + 0.5
        self.pull.clear()
        self.pull.update(keep)
        if off:
            self.warn(f"{k['lab']}: a moving part swings off its page; move it in or make "
                      f"it smaller")

    def _tail(self, k, part, z, wide=8.0):
        """A pivot's arm down to the strip, caught through its hole."""
        reach = k["d"] / math.cos(k["swing"]) + 4.0
        O, ang, turn = k["O"], k["ang"], k["turn"]
        self._part(k, part, "arm to the strip",
                   [_rect(-reach, 0.0, -0.5 * wide, 0.5 * wide)],
                   lambda q: (O, ang + turn(q), z))

    def _turner(self, k, name, label, R, z, wide=8.0, extra=()):
        """A disc on a hub with its arm down to the strip, cut in one: convex
        cells sharing their edges, so only the outline is printed."""
        reach = k["d"] / math.cos(k["swing"]) + 4.0
        O, ang, turn = k["O"], k["ang"], k["turn"]
        disc = ccw(_circle(R, 40))
        cells = [disc]
        hw = 0.5 * wide
        if reach > R + 2.0:
            xe = math.sqrt(R * R - hw * hw)
            cells = [clip_halfplane(disc, (1.0, 0.0), -xe),
                     _rect(-reach, -xe, -hw, hw)]
            cap = clip_halfplane(disc, (-1.0, 0.0), xe)
            cells += [clip_halfplane(cap, (0.0, s), hw) for s in (1.0, -1.0)]
        self._part(k, name, label, [c for c in cells if len(c) >= 3] + list(extra),
                   lambda q: (O, ang + turn(q), z))

    def _names(self, k):
        return [n for n in self.order if n.startswith(f"Link{k['uid']}")]

    def _under(self, k, n=1):
        return -(k["th"] + n * TAB_LIFT)

    # ------------------------------------------------------- the styles
    def _link_pivot(self, k):
        """105, the sliding pivot: a picture fan behind the page on a hub,
        turned by its arm in the strip, seen through a window."""
        O, u, h, w = k["O"], k["u"], k["h"], k["w"]
        R = max(18.0, h)
        side = Z.cross(u)
        ww, wh = min(w, 1.2 * R), 12.0  # (over the rim, so its turning shows)
        win = [O + side * sx * 0.5 * ww + u * (R - 3.0 + sy * 0.5 * wh)
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if self.carve("Card", ccw([(p.x, p.y) for p in win]), {k["page"]}, k["lab"]) is None:
            return
        self._link_strip(k, O - u * k["d"])
        z = self._under(k)
        # a round middle on the hub with the arm below, and a fan above it
        # for the pictures (clear of the strip)
        r = 8.0
        inner = _circle(r, 40)
        outer = [(a * (1.0 - (i % 2) * 7.0 / R), b * (1.0 - (i % 2) * 7.0 / R))
                 for i, (a, b) in enumerate(_circle(R, 40))]
        fan = [[inner[i % 40], outer[i % 40], outer[(i + 1) % 40], inner[(i + 1) % 40]]
               for i in range(-8, 8)]
        self._turner(k, "Disc", "picture fan", r, z, extra=fan)
        self._hub(k, "Hub", lambda q: O, self._under(k, 2))

    def _link_rock(self, k):
        """110, rocking: the picture on the front, on a hub through a hole,
        its arm behind in the strip."""
        O, h, w, ang, turn = k["O"], k["h"], k["w"], k["ang"], k["turn"]
        if not self._hole(k, O, 4.0):
            return
        self._link_strip(k, O - k["u"] * k["d"])
        self._tail(k, "Arm", self._under(k))
        self._part(k, "Image", "rocking picture", [_rect(-0.35 * h, 0.65 * h, -w / 2, w / 2)],
                   lambda q: (O, ang + turn(q) - turn(0.5), TAB_LIFT))
        self._hub(k, "Hub", lambda q: O, 2 * TAB_LIFT)
        self._check_reach(k, self._names(k))

    def _link_bar(self, k):
        """106, the pull-bar: the picture turns on a hub behind the page,
        linked to the strip by a bar, so it goes another way from the pull."""
        O, u, d, w, h, pdir = k["O"], k["u"], k["d"], k["w"], k["h"], k["pdir"]
        S = O - u * d
        rb = max(10.0, 0.5 * w)
        B0 = O - pdir * rb
        length = (S - B0).length

        def joint(q):
            B, near = None, B0
            steps = 24
            for i in range(steps + 1):  # (followed from half pulled)
                qq = 0.5 + (q - 0.5) * i / steps
                C = S + pdir * k["travel"] * (qq - 0.5)
                B = _meet(O, rb, C, length, near)
                if B is None:
                    return None
                near = B
            return B

        if any(joint(q) is None for q in (0.0, 1.0)):
            self.warn(f"{k['lab']}: the bar can't follow that far; less Travel, or a wider "
                      f"picture (skipped)")
            return
        a0 = _ang(B0 - O)
        swing = max(abs((_ang(joint(q) - O) - a0 + math.pi) % (2 * math.pi) - math.pi)
                    for q in (0.0, 1.0))
        half = h * math.sin(min(swing, 1.2)) + 6.0
        win = [O + Z.cross(u) * sx * half + u * (0.8 * h + sy * (0.2 * h + 4.0))
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if self.carve("Card", ccw([(p.x, p.y) for p in win]), {k["page"]}, k["lab"]) is None:
            return
        self._link_strip(k, S)
        z = self._under(k)
        self._part(k, "Image", "picture", [_rect(-w / 2, w / 2, -rb - 6.0, 0.6 * h),
                                           [(-w / 2, 0.6 * h), (w / 2, 0.6 * h), (0.0, h)]],
                   lambda q: (O, k["ang"] - math.pi / 2 + _ang(joint(q) - O) - a0, z))
        self._part(k, "Bar", "pull bar", [_rect(-4.0, length + 4.0, -4.0, 4.0)],
                   lambda q: (S + pdir * k["travel"] * (q - 0.5), _ang(
                       joint(q) - S - pdir * k["travel"] * (q - 0.5)), self._under(k, 2)))
        self._hub(k, "HubA", lambda q: O, self._under(k, 3))
        self._hub(k, "HubB", joint, self._under(k, 3))

    def _bands(self, k, name, label, w, length, origin, angle, split):
        """A long picture in short bands: each is in front of the page once
        it is past the slit, under it before. origin(q), angle: its pose;
        split(q, y) > 0 when the point y along it is out."""
        n = max(4, int(math.ceil(length / 4.0)))
        for i in range(n):
            y0, y1 = length * i / n, length * (i + 1) / n
            ym = 0.5 * (y0 + y1)
            self._part(k, name, label, [_rect(y0, y1, -w / 2, w / 2)],
                       lambda q, ym=ym: (origin(q), angle(q),
                                         TAB_LIFT if split(q, ym) > 0 else self._under(k)))
        names = list(self.pieces[f"Link{k['uid']}{name}"].panels)
        for a, b in zip(names, names[1:]):
            pair = frozenset((a, b))
            self.fold_kind[pair] = "skip"
            self.soft.add(pair)

    def _link_retract(self, k):
        """107, the retracting strip: a bar from the pull strip draws a
        picture in and out through a slit, square to the pull."""
        O, u, d, w, h, pdir, T = (k["O"], k["u"], k["d"], k["w"], k["h"], k["pdir"],
                                  k["travel"])
        lead = 0.6 * d  # (how far the strip's end of the bar trails the picture)
        length = math.hypot(lead, d)
        if lead + 0.5 * T > length - 2.0:
            self.warn(f"{k['lab']}: the bar locks; less Travel (skipped)")
            return

        def rise(q):
            x = lead - (q - 0.5) * T
            return math.sqrt(max(length * length - x * x, 0.0)) - d

        slit = rise(1.0) + 4.0
        ww = min(w, 30.0)
        side = Z.cross(u)
        cut = [O + u * (slit + sy * 0.8) + side * sx * (0.5 * ww + 0.6)
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if self.carve("Card", ccw([(p.x, p.y) for p in cut]), {k["page"]}, k["lab"]) is None:
            return
        S = O - u * d - pdir * lead
        self._link_strip(k, S)
        tip = slit + h - rise(1.0)  # (so fully out, it stands h past the slit)
        self._bands(k, "Image", "picture", ww, tip, lambda q: O + u * rise(q),
                    lambda q: k["ang"], lambda q, y: rise(q) + y - slit)

        def C(q):
            return S + pdir * T * (q - 0.5)

        self._part(k, "Bar", "pull bar", [_rect(-4.0, length + 4.0, -4.0, 4.0)],
                   lambda q: (C(q), _ang(O + u * rise(q) - C(q)), self._under(k, 2)))
        self._hub(k, "HubB", lambda q: O + u * rise(q), self._under(k, 3))
        self._check_reach(k, self._names(k))

    def _link_arms(self, k):
        """109, several arms: a disc on a hub behind, turned by the strip,
        each arm pinned to it and out through its own slit."""
        O, u, h, ang, turn = k["O"], k["u"], k["h"], k["ang"], k["turn"]
        n = max(1, min(3, int(k["m"].get("link_arms", 2))))
        R, rg = 18.0, 13.0
        out = 30.0  # (the slits, from the hub)
        spread = {1: (0.0,), 2: (-55.0, 55.0), 3: (-75.0, 0.0, 75.0)}[n]
        aw = min(k["w"], 12.0)
        slits = []
        for a in spread:
            e = _dir(ang + math.radians(a))
            F = O + e * out
            s_ = Z.cross(e) * (0.5 * aw + 2.0)
            cut = [F - s_ - e * 0.8, F + s_ - e * 0.8, F + s_ + e * 0.8, F - s_ + e * 0.8]
            if self.carve("Card", ccw([(p.x, p.y) for p in cut]), {k["page"]},
                          k["lab"]) is None:
                return
            slits.append((math.radians(a), F))
        self._link_strip(k, O - u * k["d"])
        z = self._under(k, 2)
        self._turner(k, "Disc", "turning disc", R, z)
        self._hub(k, "Hub", lambda q: O, self._under(k, 3))
        for i, (a, F) in enumerate(slits):
            def G(q, a=a):
                return O + _dir(ang + a + turn(q)) * rg

            def way(q, F=F, G=G):
                return _ang(F - G(q))

            self._part(k, f"Arm{i + 1}", f"arm {i + 1}", [_rect(0.0, h, -aw / 2, aw / 2)],
                       lambda q, F=F, way=way: (F, way(q), TAB_LIFT))
            self._part(k, f"Arm{i + 1}", f"arm {i + 1}",
                       [_rect(-(out - rg + 8.0), 0.0, -aw / 3, aw / 3)],
                       lambda q, F=F, way=way: (F, way(q), self._under(k)))
            names = self.pieces[f"Link{k['uid']}Arm{i + 1}"].panels
            pair = frozenset(names[-2:])
            self.fold_kind[pair] = "skip"
            self.soft.add(pair)
        self._check_reach(k, self._names(k))

    def _link_swoop(self, k):
        """113, the swoop: a curved picture on a turning disc comes round out
        of a slit that points at the hub."""
        O, u, h, ang, turn, sign = k["O"], k["u"], k["h"], k["ang"], k["turn"], k["sign"]
        r1 = max(22.0, h)
        r0 = r1 - min(k["w"], 0.5 * r1, 14.0)
        sweep = 2.0 * k["swing"]
        cut = [O + u * r + Z.cross(u) * s * 0.8 for r, s in
               ((r0 - 2.0, -1), (r1 + 2.0, -1), (r1 + 2.0, 1), (r0 - 2.0, 1))]
        if self.carve("Card", ccw([(p.x, p.y) for p in cut]), {k["page"]}, k["lab"]) is None:
            return
        self._link_strip(k, O - u * k["d"])
        z = self._under(k, 2)
        self._turner(k, "Disc", "disc", 12.0, z)
        self._hub(k, "Hub", lambda q: O, self._under(k, 3))
        n = max(4, int(math.ceil(math.degrees(sweep) / 7.0)))
        for i in range(n):
            a0, a1 = -sweep * (i + 1) / n * sign, -sweep * i / n * sign
            cell = [(r0 * math.cos(a0), r0 * math.sin(a0)), (r1 * math.cos(a0),
                    r1 * math.sin(a0)), (r1 * math.cos(a1), r1 * math.sin(a1)),
                    (r0 * math.cos(a1), r0 * math.sin(a1))]
            mid = 0.5 * (a0 + a1)

            def pose(q, mid=mid):
                rot = turn(q) - turn(0.0)
                return (O, ang + rot, TAB_LIFT if (mid + rot) * sign > 0 else self._under(k))

            self._part(k, "Image", "curved picture", [cell], pose)
        names = list(self.pieces[f"Link{k['uid']}Image"].panels)
        for a, b in zip(names, names[1:]):
            pair = frozenset((a, b))
            self.fold_kind[pair] = "skip"
            self.soft.add(pair)
        # its spoke, to the disc (under the page)
        self._part(k, "Spoke", "spoke, glued under the picture's end",
                   [_rect(0.0, r0 + 2.0, -3.0, 3.0)],
                   lambda q: (O, ang + turn(q) - turn(0.0) - sign * (sweep - 0.06), z))
        self._check_reach(k, self._names(k))

    def _link_dancers(self, k):
        """111, a jointed chain: three pictures hinged end to end on hubs,
        the two ends on hubs in the page, one end turned by the strip."""
        O, h, ang, turn = k["O"], k["h"], k["ang"], k["turn"]
        r = max(14.0, 0.7 * h)
        side = Vector((-1.0 if not k["left"] else 1.0, 0.0, 0.0))  # (to the spine)
        C = O + side * max(1.4 * r, k["w"])
        m = k["m"]
        x2, y2 = float(m.get("link_x2", 0.0) or 0.0), float(m.get("link_y2", 0.0) or 0.0)
        if x2 > 0:
            C.x = -x2 if k["left"] else x2
        if y2 > 0:
            C.y = y2
        if (C - O).length < 10.0:
            self.warn(f"{k['lab']}: its two page hubs are on top of each other; move the "
                      f"second (skipped)")
            return
        r1 = float(m.get("link_l1", 0.0) or 0.0) or r
        r3 = float(m.get("link_l3", 0.0) or 0.0) or r
        lean = math.radians(25.0) * (1.0 if side.cross(k["u"]).z > 0 else -1.0)

        def A(q):
            return O + _dir(ang + lean + turn(q)) * r1

        A0 = A(0.5)
        B0 = C + _dir(ang - lean) * r3
        coupler = (B0 - A0).length

        def B(q):
            near, got = B0, None
            for i in range(25):
                qq = 0.5 + (q - 0.5) * i / 24
                got = _meet(A(qq), coupler, C, r3, near)
                if got is None:
                    return None
                near = got
            return got

        if any(B(q) is None for q in (0.0, 1.0)):
            self.warn(f"{k['lab']}: the chain locks; less Travel (skipped)")
            return
        if not (self._hole(k, O, 3.0) and self._hole(k, C, 3.0)):
            return
        self._link_strip(k, O - k["u"] * k["d"])
        self._tail(k, "Tail", self._under(k))

        def limb(L, wide):
            e = 0.5 * wide
            return [(-e, -e * 0.5), (-e * 0.5, -e), (L + e * 0.5, -e), (L + e, -e * 0.5),
                    (L + e, e * 0.5), (L + e * 0.5, e), (-e * 0.5, e), (-e, e * 0.5)]

        for name, label, P, Q, z, L in (
                ("One", "first picture", lambda q: O, A, 1, r1),
                ("Three", "third picture", lambda q: C, B, 2, r3),
                ("Two", "middle picture", A, B, 3, coupler)):
            self._part(k, name, label, [limb(L, 12.0)],
                       lambda q, P=P, Q=Q, z=z: (P(q), _ang(Q(q) - P(q)), z * TAB_LIFT))
        for name, at in (("HubE", lambda q: O), ("HubA", A), ("HubB", B), ("HubC", lambda q: C)):
            self._hub(k, name, at, 4 * TAB_LIFT, 3.5)
        self._check_reach(k, self._names(k))
