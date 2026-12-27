"""Pull-strip slides (Birmingham 84): a picture on a strip behind the page,
slid past a window cut in it. Mixed into Model (model.py)."""
import math

from mathutils import Matrix, Vector

from .base import Hinge, Panel, Piece, TAB_LIFT, poly_area
from .geom import Z, ccw, frame, hinge_frame_2d
from .pivots import _circle, _window

STRAP, EAR_LONG, EAR_REACH, GLUE_END = 9.0, 5.0, 4.5, 8.0  # (the sleeve and stops)
FOOT, FOOT_DEEP, CUT_GAP = 6.0, 7.0, 0.4  # (the feet through a slot)


class PullSlides:
    """Three kinds. The window: A window in a page with a strip under it carrying two pictures side by
    side: pulled out past the page's edge, the second takes the first's place.
    A guide strap (the book's sleeve) holds the strip up to the page near the
    edge, and ears on the strip meet it at either end of the travel. It works
    like a flap, with the spread open, on its Pull slider."""

    def _straps(self, uid, straps, page, under, lo, Ms):
        """Guide straps over the pull strip: (piece, label, where along it,
        half the width inside)."""
        pa = self.panels[page].asm
        lab = self.panels[under.name].label.split(":")[0]
        for k, (piece, label, at_s, inner) in enumerate(straps):
            self.add_piece(Piece(piece, label, 1100 + 2 * uid + k,
                                 (at_s - lo + 0.5 * STRAP, 0.0)))
            a, b = at_s - lo, at_s - lo + STRAP
            for nm, kind, ya, yb, txt in (
                    ("GlueA", "tab", -inner - GLUE_END, -inner, "glued under the page"),
                    ("Bridge", "panel", -inner, inner, "over the pull strip"),
                    ("GlueB", "tab", inner, inner + GLUE_END, "glued under the page")):
                p = self.add(Panel(f"{piece}.{nm}", piece, kind,
                                   [[(a, ya), (b, ya), (b, yb), (a, yb)]],
                                   lambda t, Ms=Ms: pa(t) @ Ms, page, None,
                                   f"{lab}: strap {txt}"))
                p.outside = True  # (under the page)
                self.soft.add(frozenset((under.name, p.name)))
            for a_, b_ in (("GlueA", "Bridge"), ("Bridge", "GlueB")):
                self.fold_kind[frozenset((f"{piece}.{a_}", f"{piece}.{b_}"))] = "skip"

    def _slide_notch(self, page, mid, pdir, side, r, deep, lab):
        """A bite in the page edge where the strip leaves: r each side of the
        strip, deep into the page."""
        pts = [mid - pdir * (deep * _sin(k)) + side * (r * _cos(k)) for k in range(17)]
        self.carve("Card", [(p.x, p.y) for p in pts], {page}, lab)

    def _pull_slide(self, m):
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        cx = -float(m["x"]) if left else float(m["x"])
        cy = float(m["y"])
        if m.get("slide_style", "WINDOW") in ("AUTOSTRIP", "AUTOFLAP", "BOW"):
            self._page_strip(m)
            return
        if m.get("slide_style", "WINDOW") == "WOVEN":
            self._woven(m)
            return
        if m.get("slide_style", "WINDOW") == "SHUTTERS":
            self._shutters(m)
            return
        if m.get("slide_style", "WINDOW") in ("PIVOT", "ROCK", "BAR", "RETRACT", "ARMS",
                                             "SWOOP", "DANCERS"):
            self._links(m)
            return
        if m.get("slide_style", "WINDOW") in ("EXTEND", "BLINDS"):
            self._slit_slide(m)
            return
        if m.get("slide_style", "WINDOW") == "FLIP":
            self._flip(m)
            return
        if m.get("slide_style", "WINDOW") == "WAVE":
            self._wave(m)
            return
        if m.get("slide_style", "WINDOW") != "WINDOW":
            self._slot_slide(m)
            return
        shape = m.get("slide_shape", "RECT")
        ww = max(4.0, float(m.get("slide_w", 30.0)))  # across the page
        wh = ww if shape == "CIRCLE" else max(4.0, float(m.get("slide_h", 30.0)))
        way = m.get("slide_dir", "SIDE")
        sx = -1.0 if left else 1.0
        pdir = {"SIDE": Vector((sx, 0.0, 0.0)), "TOP": Vector((0.0, 1.0, 0.0)),
                "BOTTOM": Vector((0.0, -1.0, 0.0))}[way]
        side = Z.cross(pdir)  # across the strip
        along, cross = (ww, wh) if way == "SIDE" else (wh, ww)  # (the window's, on the strip)
        travel = float(m.get("slide_travel", 0.0) or 0.0) or along + 4.0
        cols = max(1, min(4, int(m.get("slide_cols", 1))))
        rows = max(1, min(4, int(m.get("slide_rows", 1))))
        n_al, n_cr = (cols, rows) if way == "SIDE" else (rows, cols)
        gap = float(m.get("slide_gap", 0.0) or 0.0)
        # windows side by side need the second pictures' room between them
        pitch_al = along + gap if gap else travel + along + 2.0
        pitch_cr = cross + (gap or 8.0)
        if n_al > 1 and pitch_al < travel + along - 1e-6:
            self.warn(f"{lab}: a window's second picture runs into the next one's first "
                      f"(Gap at least {travel:.0f} mm, or 0)")
        ext_al = along + (n_al - 1) * pitch_al  # (all the windows together)
        ext_cr = cross + (n_cr - 1) * pitch_cr
        if travel < along - 1e-6:
            self.warn(f"{lab}: it travels {travel:.0f} mm, less than the window "
                      f"({along:.0f} mm), so the first picture never quite leaves it")
        C = Vector((cx, cy, 0.0))
        # from the window's middle to the edge the strip leaves by, and back
        # to the spine or the far edge
        E, back = {"SIDE": (W - abs(cx), abs(cx)), "TOP": (H - cy, cy),
                   "BOTTOM": (cy, H - cy)}[way]
        x0, x1 = (-W, 0.0) if left else (0.0, W)
        aw, ah = (ext_al, ext_cr) if way == "SIDE" else (ext_cr, ext_al)
        if not (x0 + 0.5 * aw <= cx <= x1 - 0.5 * aw and
                0.5 * ah <= cy <= H - 0.5 * ah):
            self.warn(f"{lab}: its window{'s run' if cols * rows > 1 else ' runs'} off its "
                      f"page; skipped")
            return
        many = cols * rows > 1
        wide = 0.5 * ext_cr + 5.0  # behind the windows: wider than all of them
        half = min(wide, 14.0) if many else wide  # the strip that pulls it
        front = 0.5 * ext_al + 3.0  # where a sheet narrows to the strip
        lo = -(travel + 0.5 * ext_al + 4.0)  # its tail at rest, past the second pictures
        if -lo > back + 1e-6:
            what = "the spine" if way == "SIDE" else "the page's edge"
            self.warn(f"{lab}: the strip's tail reaches past {what} ({-lo:.0f} mm needed, "
                      f"{back:.0f} there); less Travel, or move the window towards its exit")
        out = float(m.get("pull_out", 30.0))
        hi = E + out
        notch = 0.5 * float(m.get("pivot_notch_size", 24.0)) if m.get("pivot_notch") else 0.0
        if notch and notch < half + 2.0:
            notch = half + 2.0  # (room to get hold of the strip)
        deep = (float(m.get("pivot_notch_depth", 0.0) or 0.0) or notch) if notch else 0.0
        # the strap's near side: far enough in that the ears ahead of it stay
        # under the page at full pull, if there's room for that
        # (of the windows; a wide sheet can't pass the strap, nor carry its stops)
        clear = front + travel + EAR_LONG if many and wide > half else front
        nearest = E - max(1.0, deep + 1.0) - STRAP - EAR_LONG  # (by the edge)
        s0 = min(nearest, max(clear, nearest - travel))
        if s0 < clear:
            self.warn(f"{lab}: no room for its guide strap between the window and the "
                      f"edge ({clear - s0:.0f} mm more needed)")
        reach = half + max(EAR_REACH, 0.5 + GLUE_END)  # ears and the strap's glue ends
        lows, highs = (C + s0 * pdir - reach * side), (C + s0 * pdir + reach * side)
        if not all(x0 - 1e-6 <= p.x <= x1 + 1e-6 and -1e-6 <= p.y <= H + 1e-6
                   for p in (lows, highs)):
            self.warn(f"{lab}: its guide strap runs off the page; move the window in")

        # ---- the window, cut in the page
        one = _circle(0.5 * ww, 40) if shape == "CIRCLE" else \
            _window("RECT", ww, wh, 0.0, 0.0)[0]
        px, py = (pitch_al, pitch_cr) if way == "SIDE" else (pitch_cr, pitch_al)
        cells = [[(u + (i - 0.5 * (cols - 1)) * px, v + (j - 0.5 * (rows - 1)) * py)
                  for u, v in one] for j in range(rows) for i in range(cols)]
        for c in cells:
            if self.carve("Card", [(cx + u, cy + v) for u, v in c], {page}, lab) is None:
                return

        # ---- the strip, under the page, printed side up
        ps = f"Slide{uid}"
        self.pull.setdefault(uid, 0.0)
        pa = self.panels[page].asm
        th = float(self.card.get("thickness", 0.0) or 0.0)
        low = 2 * TAB_LIFT + 2 * th
        M0 = frame(C + lo * pdir - low * Z, pdir, side)  # (strip x = s - lo)
        L_ = hi - lo

        def at(q):
            return travel * q

        def asm(t):
            return pa(t) @ Matrix.Translation(at(self.pull_q(uid, t)) * pdir) @ M0

        ears = []
        for s in (s0 - travel - EAR_LONG, s0 + STRAP):  # meets the strap pulled, at rest
            for y0, y1 in ((-half - EAR_REACH, -half), (half, half + EAR_REACH)):
                ears.append(ccw([(s - lo, y0), (s - lo + EAR_LONG, y0),
                                 (s - lo + EAR_LONG, y1), (s - lo, y1)]))
        cut = front - lo if many and wide > half else 0.0  # (the sheet's front edge)
        strip = [(cut, -half), (L_, -half), (L_, half), (cut, half)]
        sheet = [[(0.0, -wide), (cut, -wide), (cut, wide), (0.0, wide)]] if cut else []
        Fc = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))
        self.add_piece(Piece(ps, f"{lab} strip", 1 + uid, (-lo, 0.0)))
        under = self.add(Panel(f"{ps}.Strip", ps, "panel", sheet + [strip] + ears, asm, page,
                               Hinge(M0 @ Fc, Fc, "SLIDE",
                                     dict(var="p", uid=uid, fn=at, expr=f"{travel:.9g}*p")),
                               f"{lab}: pull strip"))
        under.outside = True

        # ---- the guide strap, glued under the page either side of the strip
        straps = [(f"Strap{uid}", f"{lab} guide strap", s0, half + 0.5)]
        if cut:  # and one across the sheet's far end, which it never leaves
            back_ = lo + travel + 2.0
            straps.append((f"Strap{uid}b", f"{lab} back strap", back_, wide + 0.5))
            if not all(-1e-6 <= (C + back_ * pdir + k * (wide + 0.5 + GLUE_END) * side).y <= H
                       and x0 <= (C + back_ * pdir + k * (wide + 0.5 + GLUE_END) * side).x <= x1
                       for k in (-1.0, 1.0)):
                self.warn(f"{lab}: its back strap runs off the page; move the windows in")
        self._straps(uid, straps, page, under, lo, Matrix.Translation(-(th + TAB_LIFT) * Z) @ M0)

        if notch:
            self._slide_notch(page, C + E * pdir, pdir, side, notch, deep, lab)

        # where each picture goes on the strip: what the window shows at rest
        # and pulled right out (printed as guides to draw inside)
        marks = []
        for s in (0.0, -travel):
            for c in cells:
                pts = [C + u * Vector((1, 0, 0)) + v * Vector((0, 1, 0)) for u, v in c]
                marks.append([((p - C).dot(pdir) + s - lo, (p - C).dot(side)) for p in pts])
        self.marks[ps] = marks
        self.slides[uid] = dict(label=lab, travel=travel,
                                area=sum(abs(poly_area(c)) for c in cells))


    def _slot_slide(self, m):
        """Birmingham 89 and 90: a slot in the page along the travel, two
        tongues cut in the strip folded up through it and out flat, and on
        them a picture that rides on the page (89), or the end of a knee
        whose other end is glued down, so it rises as it's pulled (90)."""
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        knee = m.get("slide_style") == "KNEE"
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        cx, cy = (-float(m["x"]) if left else float(m["x"])), float(m["y"])
        way = m.get("slide_dir", "SIDE")
        pdir = {"SIDE": Vector((-1.0 if left else 1.0, 0.0, 0.0)),
                "TOP": Vector((0.0, 1.0, 0.0)), "BOTTOM": Vector((0.0, -1.0, 0.0))}[way]
        side = Z.cross(pdir)
        ww = max(4.0, float(m.get("slide_w", 30.0)))
        wh = max(4.0, float(m.get("slide_h", 30.0)))
        if knee:  # (width: the knee's length along the pull; height: across it)
            along, cross = ww, wh
        else:
            along, cross = (ww, wh) if way == "SIDE" else (wh, ww)
        travel = float(m.get("slide_travel", 0.0) or 0.0) or (0.5 * along if knee else 30.0)
        if knee and travel > along - 3.0:
            travel = max(1.0, along - 3.0)
            self.warn(f"{lab}: a knee {along:.0f} mm long can only be pulled "
                      f"{travel:.0f} mm; lengthen it for more")
        C = Vector((cx, cy, 0.0))
        E, back = {"SIDE": (W - abs(cx), abs(cx)), "TOP": (H - cy, cy),
                   "BOTTOM": (cy, H - cy)}[way]
        x0, x1 = (-W, 0.0) if left else (0.0, W)

        def on_page(s, y):
            p = C + s * pdir + y * side
            return x0 - 1e-6 <= p.x <= x1 + 1e-6 and -1e-6 <= p.y <= H + 1e-6

        # the tongues along the strip (s from the picture's middle, or from
        # the knee's moving end, behind it)
        shift = -(FOOT + 1.0) if knee else 0.0
        feet = [(-FOOT - 0.5 + shift, 1.0), (0.5 + shift, -1.0)]
        first, last = feet[0][0], feet[1][0] + FOOT
        half = FOOT_DEEP + 3.0
        lo = first - 3.0
        if -lo > back + 1e-6 or not all(on_page(lo, k * half) for k in (-1.0, 1.0)):
            self.warn(f"{lab}: the strip's tail doesn't fit; move it towards its exit")
        ends = (first - CUT_GAP - 1.0, last + travel + 0.5)  # (the slot)
        base = (along, along + 8.0)  # (the knee's glued end)
        reach_to = base[1] if knee else 0.5 * along + travel
        if reach_to > E + 1e-6:
            self.warn(f"{lab}: {'the knee' if knee else 'the picture'} runs past the "
                      f"page's edge; move it from its exit")
        if not (on_page(-0.5 * along if not knee else first, 0.5 * cross) and
                on_page(-0.5 * along if not knee else first, -0.5 * cross)):
            self.warn(f"{lab}: it runs off its page")
        if not knee and (along < last - first or cross < 2 * FOOT_DEEP):
            self.warn(f"{lab}: the picture is too small to cover its two tongues (at least "
                      f"{last - first:.0f} along the pull by {2 * FOOT_DEEP:.0f} mm)")
        if knee and cross < 2 * FOOT_DEEP:
            self.warn(f"{lab}: make the knee at least {2 * FOOT_DEEP:.0f} mm wide to "
                      f"cover its tongues")
        out = float(m.get("pull_out", 30.0))
        hi = E + out
        notch = 0.5 * float(m.get("pivot_notch_size", 24.0)) if m.get("pivot_notch") else 0.0
        if notch and notch < half + 2.0:
            notch = half + 2.0
        deep = (float(m.get("pivot_notch_depth", 0.0) or 0.0) or notch) if notch else 0.0
        nearest = E - max(1.0, deep + 1.0) - STRAP - EAR_LONG
        clear = max(ends[1] + 1.0, last + travel + EAR_LONG + 1.0)
        s0 = min(nearest, max(clear, nearest - travel))
        if s0 < clear:
            self.warn(f"{lab}: no room for its guide strap between the slot and the edge "
                      f"({clear - s0:.0f} mm more needed)")
        if not all(on_page(s0, k * (half + 0.5 + GLUE_END)) for k in (-1.0, 1.0)):
            self.warn(f"{lab}: its guide strap runs off the page; move it in")
        if self.carve("Card", [tuple((C + s * pdir + y * side)[:2]) for s, y in
                               ((ends[0], -1.0), (ends[1], -1.0), (ends[1], 1.0),
                                (ends[0], 1.0))], {page}, lab) is None:
            return

        ps = f"Slide{uid}"
        self.pull.setdefault(uid, 0.0)
        pa = self.panels[page].asm
        th = float(self.card.get("thickness", 0.0) or 0.0)
        low = 2 * TAB_LIFT + 2 * th

        def at(q):
            return travel * q

        def moving(M):
            return lambda t: pa(t) @ Matrix.Translation(at(self.pull_q(uid, t)) * pdir) @ M

        def rect(a, b, ya, yb):
            return [(a - lo, ya), (b - lo, ya), (b - lo, yb), (a - lo, yb)]

        M0 = frame(C + lo * pdir - low * Z, pdir, side)
        slide = dict(var="p", uid=uid, fn=at, expr=f"{travel:.9g}*p")
        Fs = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))
        # the strip, less the two tongues cut from it
        holes = [(s - CUT_GAP, s + FOOT + CUT_GAP, sign) for s, sign in feet]
        strip, at_s = [], lo
        for a, b, sign in holes:
            strip.append(rect(at_s, a, -half, half))
            deep = FOOT_DEEP + CUT_GAP
            strip.append(rect(a, b, -half, 0.0) if sign > 0 else rect(a, b, -half, -deep))
            strip.append(rect(a, b, deep, half) if sign > 0 else rect(a, b, 0.0, half))
            at_s = b
        strip.append(rect(at_s, hi, -half, half))
        for s in (s0 - travel - EAR_LONG, s0 + STRAP):  # the stops
            strip.append(rect(s, s + EAR_LONG, -half - EAR_REACH, -half))
            strip.append(rect(s, s + EAR_LONG, half, half + EAR_REACH))
        self.add_piece(Piece(ps, f"{lab} strip", 1 + uid, (-lo, 0.0)))
        under = self.add(Panel(f"{ps}.Strip", ps, "panel", strip, moving(M0), page,
                               Hinge(M0 @ Fs, Fs, "SLIDE", slide), f"{lab}: pull strip"))
        under.outside = True

        # ---- what rides on the page
        rider = f"Rider{uid}"
        Mt = frame(C + 2 * TAB_LIFT * Z, pdir, side)  # (x along the pull)
        if not knee:
            self.add_piece(Piece(rider, f"{lab} picture", 700 + uid, (0.0, 0.0)))
            u, v = 0.5 * along, 0.5 * cross
            top = self.add(Panel(f"{rider}.Art", rider, "panel",
                                 [[(-u, -v), (u, -v), (u, v), (-u, v)]], moving(Mt), page,
                                 Hinge(Mt @ Fs, Fs, "SLIDE", slide),
                                 f"{lab}: sliding picture"))
        else:
            top = self._knee(m, rider, page, C, pdir, side, along, cross, travel, moving)
        # the tongues, up through the slot and flat again, glued under it
        Mf = frame(C + lo * pdir + TAB_LIFT * Z, pdir, side)
        for k, (s, sign) in enumerate(feet):
            ya, yb = (0.0, FOOT_DEEP) if sign > 0 else (-FOOT_DEEP, 0.0)
            foot = self.add(Panel(f"{ps}.Foot{k + 1}", ps, "tab", [rect(s, s + FOOT, ya, yb)],
                                  moving(Mf), top.name, None,
                                  f"{lab}: tongue through the slot"))
            self.fold_kind[frozenset((under.name, foot.name))] = "mountain"
            self.soft.add(frozenset((under.name, foot.name)))
        self._straps(uid, [(f"Strap{uid}", f"{lab} guide strap", s0, half + 0.5)], page, under,
                     lo, Matrix.Translation(-(th + TAB_LIFT) * Z) @ M0)
        if notch:
            self._slide_notch(page, C + E * pdir, pdir, side, notch, deep, lab)
        self.slides[uid] = dict(label=lab, travel=travel)

    def _slit_slide(self, m):
        """Birmingham 87, 88 and 93: card that comes out on to the page
        through slits as the strip is pulled. Each such piece lies in a plane
        tilted very slightly, crossing the page at its slit, and slides along
        that plane, so what's past the slit shows and the rest is under.

        EXTEND: one long piece from a slit, so the picture grows (87); set to
        start short of the slit, it appears out of nowhere (88).
        BLINDS: a slat for each band of a picture, each coming out of its own
        slit to cover its band with the next picture (93)."""
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        blinds = m.get("slide_style") == "BLINDS"
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        cx, cy = (-float(m["x"]) if left else float(m["x"])), float(m["y"])
        way = m.get("slide_dir", "SIDE")
        pdir = {"SIDE": Vector((-1.0 if left else 1.0, 0.0, 0.0)),
                "TOP": Vector((0.0, 1.0, 0.0)), "BOTTOM": Vector((0.0, -1.0, 0.0))}[way]
        side = Z.cross(pdir)
        ww = max(4.0, float(m.get("slide_w", 30.0)))
        wh = max(4.0, float(m.get("slide_h", 30.0)))
        C = Vector((cx, cy, 0.0))
        E, back = {"SIDE": (W - abs(cx), abs(cx)), "TOP": (H - cy, cy),
                   "BOTTOM": (cy, H - cy)}[way]
        x0, x1 = (-W, 0.0) if left else (0.0, W)

        def on_page(s, y):
            p = C + s * pdir + y * side
            return x0 - 1e-6 <= p.x <= x1 + 1e-6 and -1e-6 <= p.y <= H + 1e-6

        th = float(self.card.get("thickness", 0.0) or 0.0)
        low = 2 * TAB_LIFT + 2 * th
        g = 8.0  # (glued on the strip)
        if blinds:
            along, cross = (ww, wh) if way == "SIDE" else (wh, ww)
            n = max(2, min(8, int(m.get("slide_bands", 4))))
            band = along / n
            travel = band
            slits = [-0.5 * along + k * band for k in range(n)]
            # each slat: under the band before its own, out through its slit
            slats = [(s - band - 1.0, s) for s in slits]
            tail = slats[0][0] - g
            half = max(4.0, min(8.0, 0.5 * cross - 2.0))
            if band < 6.0:
                self.warn(f"{lab}: its bands are only {band:.1f} mm; use fewer")
            if not all(on_page(s, k * 0.5 * cross) for s in (-0.5 * along, 0.5 * along)
                       for k in (-1.0, 1.0)):
                self.warn(f"{lab}: its picture runs off the page; skipped")
                return
        else:
            cross = wh if way == "SIDE" else ww
            travel = float(m.get("slide_travel", 0.0) or 0.0) or 40.0
            show = float(m.get("slide_show", 10.0))  # (out of the slit at rest)
            slits = [0.0]
            # from where it's glued on the strip, always under, to its tip
            slats = [(min(show, 0.0) - travel - 4.0, show)]
            tail = slats[0][0] - g
            half = max(5.0, 0.5 * cross)
            if show + travel <= 0.0:
                self.warn(f"{lab}: it starts too far back to come out of its slit (Travel "
                          f"more than {-show:.0f} mm)")
            if show + travel > E + 1e-6:
                self.warn(f"{lab}: pulled out it runs past the page's edge; less Travel, "
                          f"or move the slit from its exit")
            if not all(on_page(0.0, k * (0.5 * cross + 1.0)) for k in (-1.0, 1.0)):
                self.warn(f"{lab}: its slit runs off the page; skipped")
                return
        if -tail > back + 1e-6:
            self.warn(f"{lab}: the strip's tail doesn't fit ({-tail:.0f} mm needed behind, "
                      f"{back:.0f} there); move it towards its exit or pull less")
        out = float(m.get("pull_out", 30.0))
        hi = E + out
        notch = 0.5 * float(m.get("pivot_notch_size", 24.0)) if m.get("pivot_notch") else 0.0
        if notch and notch < half + 2.0:
            notch = half + 2.0
        deep = (float(m.get("pivot_notch_depth", 0.0) or 0.0) or notch) if notch else 0.0
        nearest = E - max(1.0, deep + 1.0) - STRAP - EAR_LONG
        clear = max(tail + travel + EAR_LONG + 1.0, max(slits) + 2.0)
        s0 = min(nearest, max(clear, nearest - travel))
        if s0 < clear:
            self.warn(f"{lab}: no room for its guide strap near the edge "
                      f"({clear - s0:.0f} mm more needed)")
        if not all(on_page(s0, k * (half + 0.5 + GLUE_END)) for k in (-1.0, 1.0)):
            self.warn(f"{lab}: its guide strap runs off the page; move it in")
        v = 0.5 * cross
        for s in slits:
            if self.carve("Card", [tuple((C + a * pdir + b * side)[:2]) for a, b in
                                   ((s - 0.5, -v - 0.5), (s + 0.5, -v - 0.5),
                                    (s + 0.5, v + 0.5), (s - 0.5, v + 0.5))],
                          {page}, lab) is None:
                return

        ps = f"Slide{uid}"
        lo = tail
        self.pull.setdefault(uid, 0.0)
        pa = self.panels[page].asm

        def at(q):
            return travel * q

        def moving(M, d, k=1.0):
            return lambda t: pa(t) @ Matrix.Translation(k * at(self.pull_q(uid, t)) * d) @ M

        def rect(a, b, y, base):
            return [(a - base, -y), (b - base, -y), (b - base, y), (a - base, y)]

        def slide(k=1.0):
            return dict(var="p", uid=uid, fn=lambda q: k * travel * q,
                        expr=f"{k * travel:.9g}*p")

        Fs = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))
        M0 = frame(C + lo * pdir - low * Z, pdir, side)
        strip = [rect(lo, hi, half, lo)]
        for s in (s0 - travel - EAR_LONG, s0 + STRAP):  # the stops
            for y0, y1 in ((-half - EAR_REACH, -half), (half, half + EAR_REACH)):
                strip.append([(s - lo, y0), (s - lo + EAR_LONG, y0),
                              (s - lo + EAR_LONG, y1), (s - lo, y1)])
        self.add_piece(Piece(ps, f"{lab} strip", 1 + uid, (-lo, 0.0)))
        under = self.add(Panel(f"{ps}.Strip", ps, "panel", strip, moving(M0, pdir), page,
                               Hinge(M0 @ Fs, Fs, "SLIDE", slide()), f"{lab}: pull strip"))
        under.outside = True
        # the slats, each tilted a little through its slit
        deepest = max(s - a for (a, _b), s in zip(slats, slits)) + g
        slope = 0.7 * low / max(deepest, 1.0)
        tilt = math.hypot(1.0, slope)
        d = (pdir + slope * Z) / tilt
        for k, ((a, b), s) in enumerate(zip(slats, slits)):
            piece = f"Slat{uid}_{k + 1}" if blinds else f"Grow{uid}"
            name = f"{lab} slat {k + 1}" if blinds else f"{lab} growing piece"
            self.add_piece(Piece(piece, name, 700 + 8 * uid + k, (0.0, 0.0)))
            origin = C + s * pdir
            Ms = frame(origin, d, side)  # (pattern x: along the slope from the slit)
            u0, u1 = (a - s) * tilt, (b - s) * tilt
            slat = self.add(Panel(f"{piece}.Art", piece, "panel",
                                  [[(u0, -v), (u1, -v), (u1, v), (u0, v)]],
                                  moving(Ms, d, tilt), page,
                                  Hinge(Ms @ Fs, Fs, "SLIDE", slide(tilt)),
                                  f"{name}"))
            slat.outside = True  # (mostly under the page)
            Mg = frame(origin - (low - TAB_LIFT) * Z, pdir, side)
            glue = self.add(Panel(f"{piece}.Glue", piece, "tab",
                                  [[(u0 - g, -half), (u0, -half), (u0, half), (u0 - g, half)]],
                                  moving(Mg, pdir), under.name, None,
                                  f"{name}: glued on the strip"))
            glue.outside = True
            self.soft.add(frozenset((slat.name, under.name)))
            self.soft.add(frozenset((slat.name, glue.name)))
            self.fold_kind[frozenset((slat.name, glue.name))] = "skip"
        self._straps(uid, [(f"Strap{uid}", f"{lab} guide strap", s0, half + 0.5)], page, under,
                     lo, Matrix.Translation(-(th + TAB_LIFT) * Z) @ M0)
        if notch:
            self._slide_notch(page, C + E * pdir, pdir, side, notch, deep, lab)
        self.slides[uid] = dict(label=lab, travel=travel)

    def _flip(self, m):
        """Birmingham 94: a flap that pulls over, away from the exit. It goes
        on through a slot as a short lever, and a link joins the lever's end
        to the strip, so drawing the strip out swings the flap right over."""
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        cx, cy = (-float(m["x"]) if left else float(m["x"])), float(m["y"])
        way = m.get("slide_dir", "SIDE")
        pdir = {"SIDE": Vector((-1.0 if left else 1.0, 0.0, 0.0)),
                "TOP": Vector((0.0, 1.0, 0.0)), "BOTTOM": Vector((0.0, -1.0, 0.0))}[way]
        side = Z.cross(pdir)
        ww = max(8.0, float(m.get("slide_w", 30.0)))
        wh = max(8.0, float(m.get("slide_h", 30.0)))
        F, cross = (ww, wh) if way == "SIDE" else (wh, ww)  # (the flap: long, wide)
        C = Vector((cx, cy, 0.0))  # (the slot, the flap's hinge)
        E, back = {"SIDE": (W - abs(cx), abs(cx)), "TOP": (H - cy, cy),
                   "BOTTOM": (cy, H - cy)}[way]
        x0, x1 = (-W, 0.0) if left else (0.0, W)

        def on_page(s, y):
            p = C + s * pdir + y * side
            return x0 - 1e-6 <= p.x <= x1 + 1e-6 and -1e-6 <= p.y <= H + 1e-6

        v = 0.5 * cross
        if not all(on_page(0.0, k * (v + 1.0)) for k in (-1.0, 1.0)):
            self.warn(f"{lab}: its slot runs off the page; skipped")
            return
        if F > E or F > back:
            self.warn(f"{lab}: the flap overhangs the page ({F:.0f} mm long, {E:.0f} to "
                      f"the exit and {back:.0f} behind)")
        amax = math.radians(max(20.0, min(175.0, float(m.get("slide_turn", 170.0)))))
        r, L = 7.0, 11.0  # (the lever under the page, and the link)
        th = float(self.card.get("thickness", 0.0) or 0.0)
        low = 2 * TAB_LIFT + 2 * th
        top = TAB_LIFT  # (the flap's hinge, on the page)

        def joint(a):
            """Where the link meets the strip, along the pull."""
            ez = top - r * math.sin(a)
            return -r * math.cos(a) + math.sqrt(max(0.0, L * L - (ez + low) ** 2))

        A = f"radians({math.degrees(amax):.9g}*p)"
        J = f"(-{r:.9g}*cos({A})+sqrt({L * L:.9g}-({top + low:.9g}-{r:.9g}*sin({A}))**2))"
        j0 = joint(0.0)
        travel = joint(amax) - j0

        def th_of(q):
            return amax * q

        def lever_end(a):
            return C + (-r * math.cos(a)) * pdir + (top - r * math.sin(a)) * Z

        def link_angle(a):
            e = lever_end(a)
            d = C + joint(a) * pdir - low * Z - e
            return math.atan2(d.z, d.dot(pdir))

        half = max(5.0, min(9.0, v - 1.0))
        out = float(m.get("pull_out", 30.0))
        hi = E + out
        lo = j0  # (the strip starts at the link)
        notch = 0.5 * float(m.get("pivot_notch_size", 24.0)) if m.get("pivot_notch") else 0.0
        if notch and notch < half + 2.0:
            notch = half + 2.0
        deep = (float(m.get("pivot_notch_depth", 0.0) or 0.0) or notch) if notch else 0.0
        nearest = E - max(1.0, deep + 1.0) - STRAP - EAR_LONG
        clear = j0 + travel + EAR_LONG + 2.0
        s0 = min(nearest, max(clear, nearest - travel))
        if s0 < clear:
            self.warn(f"{lab}: no room for its guide strap near the edge "
                      f"({clear - s0:.0f} mm more needed)")
        if not all(on_page(s0, k * (half + 0.5 + GLUE_END)) for k in (-1.0, 1.0)):
            self.warn(f"{lab}: its guide strap runs off the page; move it in")
        if self.carve("Card", [tuple((C + a * pdir + b * side)[:2]) for a, b in
                               ((-1.0, -v - 0.5), (1.0, -v - 0.5), (1.0, v + 0.5),
                                (-1.0, v + 0.5))], {page}, lab) is None:
            return

        ps, pf = f"Slide{uid}", f"Flip{uid}"
        self.pull.setdefault(uid, 0.0)
        pa = self.panels[page].asm

        def moving(M):
            return lambda t: pa(t) @ Matrix.Translation(
                (joint(th_of(self.pull_q(uid, t))) - j0) * pdir) @ M

        Fs = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))
        M0 = frame(C + lo * pdir - low * Z, pdir, side)
        ex = f"{J}-{j0:.9g}"
        slide = dict(var="p", uid=uid, fn=lambda q: joint(th_of(q)) - j0, expr=ex)

        def rect(a, b, y):
            return [(a, -y), (b, -y), (b, y), (a, y)]

        # the flap, hinged at the slot, going on below as its lever
        self.add_piece(Piece(pf, f"{lab} flap", 700 + uid, (0.5 * F, 0.0)))

        def asm_flap(t):
            a = th_of(self.pull_q(uid, t))
            return pa(t) @ frame(C + top * Z, pdir * math.cos(a) + Z * math.sin(a), side)

        h0 = hinge_frame_2d((0.0, 0.0), (0.0, -1.0))
        flap = self.add(Panel(f"{pf}.Flap", pf, "panel", [rect(0.0, F, v)], asm_flap, page,
                              Hinge(frame(C + top * Z, pdir, side) @ h0, h0, "PULL",
                                    dict(var="p", uid=uid, fn=th_of, expr=A)),
                              f"{lab}: flap"))

        lever = self.add(Panel(f"{pf}.Lever", pf, "panel", [rect(-r, 0.0, half)], asm_flap,
                               flap.name, None, f"{lab}: lever under the page"))
        lever.outside = True
        self.fold_kind[frozenset((flap.name, lever.name))] = "skip"
        self.soft.add(frozenset((flap.name, lever.name)))

        def asm_link(t):
            a = th_of(self.pull_q(uid, t))
            b = link_angle(a)
            return pa(t) @ frame(lever_end(a), pdir * math.cos(b) + Z * math.sin(b), side)

        h1 = hinge_frame_2d((0.0, 0.0), (0.0, -1.0))
        h_at = frame(Vector((-r, 0.0, 0.0)), (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0))
        link = self.add(Panel(
            f"{pf}.Link", pf, "panel", [rect(0.0, L, half)], asm_link, lever.name,
            Hinge(h_at, h1, "PULL", dict(
                var="p", uid=uid, fn=lambda q: link_angle(th_of(q)) - th_of(q),
                expr=f"atan2({-low - top:.9g}+{r:.9g}*sin({A}),"
                     f"{J}+{r:.9g}*cos({A}))-{A}")),
            f"{lab}: link"))
        link.outside = True
        # the strip
        strip = [[(a - lo, y) for a, y in rect(lo, hi, half)]]
        for s in (s0 - travel - EAR_LONG, s0 + STRAP):  # the stops
            for y0, y1 in ((-half - EAR_REACH, -half), (half, half + EAR_REACH)):
                strip.append([(s - lo, y0), (s - lo + EAR_LONG, y0),
                              (s - lo + EAR_LONG, y1), (s - lo, y1)])
        self.add_piece(Piece(ps, f"{lab} strip", 1 + uid, (-lo, 0.0)))
        under = self.add(Panel(f"{ps}.Strip", ps, "panel", strip, moving(M0), page,
                               Hinge(M0 @ Fs, Fs, "SLIDE", slide), f"{lab}: pull strip"))
        under.outside = True
        self.soft.add(frozenset((link.name, under.name)))
        self._straps(uid, [(f"Strap{uid}", f"{lab} guide strap", s0, half + 0.5)], page, under,
                     lo, Matrix.Translation(-(th + TAB_LIFT) * Z) @ M0)
        if notch:
            self._slide_notch(page, C + E * pdir, pdir, side, notch, deep, lab)
        self.slides[uid] = dict(label=lab, travel=travel)

    def _wave(self, m):
        """Birmingham 108: an arm that pivots where it comes through a slit,
        its tail under the page caught on the strip, so it waves as the strip
        is pulled: upright half way, and the other way to the pull."""
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        cx, cy = (-float(m["x"]) if left else float(m["x"])), float(m["y"])
        way = m.get("slide_dir", "SIDE")
        pdir = {"SIDE": Vector((-1.0 if left else 1.0, 0.0, 0.0)),
                "TOP": Vector((0.0, 1.0, 0.0)), "BOTTOM": Vector((0.0, -1.0, 0.0))}[way]
        side = Z.cross(pdir)
        # the arm points up the page, or for a strip going up or down, out
        u = Vector((0.0, 1.0, 0.0)) if way == "SIDE" else \
            Vector((-1.0 if left else 1.0, 0.0, 0.0))
        sign = 1.0 if u.dot(side) > 0.0 else -1.0
        across = u.cross(Z)
        w = max(6.0, float(m.get("slide_w", 30.0)))
        length = max(10.0, float(m.get("slide_h", 30.0)))
        d = max(8.0, float(m.get("slide_reach", 20.0)))  # (pivot to strip)
        travel = float(m.get("slide_travel", 0.0) or 0.0) or d
        C = Vector((cx, cy, 0.0))  # (the slit)
        E, back = {"SIDE": (W - abs(cx), abs(cx)), "TOP": (H - cy, cy),
                   "BOTTOM": (cy, H - cy)}[way]
        x0, x1 = (-W, 0.0) if left else (0.0, W)

        def on_page(p):
            return x0 - 1e-6 <= p.x <= x1 + 1e-6 and -1e-6 <= p.y <= H + 1e-6

        c = travel / d
        th0 = math.atan(-0.5 * c)
        thm = -th0

        def angle(q):
            return sign * math.atan(c * (q - 0.5))

        half = max(5.0, min(8.0, d - 4.0))  # (the strip)
        tail_w = min(w, 10.0)
        reach = d / math.cos(thm) + 4.0  # (the tail, long enough to stay on the strip)
        slot = 0.5 * w / math.cos(thm) + 1.0
        if d < half + 3.0:
            self.warn(f"{lab}: its strip is too near the slit")
        tips = [C + length * (u * math.cos(a) + Z.cross(u) * math.sin(a)) + k * 0.5 * w * across
                for a in (angle(0.0), angle(1.0)) for k in (-1.0, 1.0)]
        if not all(on_page(p) for p in tips):
            self.warn(f"{lab}: waving, the arm reaches off its page")
        ends = [C - reach * u, C - (d + half + GLUE_END) * u]
        if not all(on_page(p) for p in ends):
            self.warn(f"{lab}: its works below the slit run off the page; move it in")
        if not on_page(C + slot * across) or not on_page(C - slot * across):
            self.warn(f"{lab}: its slit runs off the page; skipped")
            return
        S = C - d * u  # (the strip's middle, under the slit)
        out = float(m.get("pull_out", 30.0))
        lo = -0.5 * travel - 8.0
        hi = E + out
        if -lo > back + 1e-6:
            self.warn(f"{lab}: the strip's tail doesn't fit; move it towards its exit")
        notch = 0.5 * float(m.get("pivot_notch_size", 24.0)) if m.get("pivot_notch") else 0.0
        if notch and notch < half + 2.0:
            notch = half + 2.0
        deep = (float(m.get("pivot_notch_depth", 0.0) or 0.0) or notch) if notch else 0.0
        nearest = E - max(1.0, deep + 1.0) - STRAP - EAR_LONG
        clear = max(0.5 * travel + 0.5 * tail_w + 4.0, lo + travel + EAR_LONG + 1.0)
        s0 = min(nearest, max(clear, nearest - travel))
        if s0 < clear:
            self.warn(f"{lab}: no room for its guide strap near the edge "
                      f"({clear - s0:.0f} mm more needed)")
        if self.carve("Card", [tuple((C + a * across + b * u)[:2]) for a, b in
                               ((-slot, -0.8), (slot, -0.8), (slot, 0.8), (-slot, 0.8))],
                      {page}, lab) is None:
            return

        ps, arm = f"Slide{uid}", f"Arm{uid}"
        self.pull.setdefault(uid, 0.0)
        pa = self.panels[page].asm
        th = float(self.card.get("thickness", 0.0) or 0.0)
        low = 2 * TAB_LIFT + 2 * th

        def at(q):
            return travel * q

        def arm_at(a, z):
            return Matrix.Translation(C + z * Z) @ Matrix.Rotation(a, 4, "Z") @ \
                frame(Vector((0.0, 0.0, 0.0)), across, u)

        def turning(z):
            return lambda t: pa(t) @ arm_at(angle(self.pull_q(uid, t)), z)

        def rect(x, ya, yb):
            return [(-x, ya), (x, ya), (x, yb), (-x, yb)]

        K = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        self.add_piece(Piece(arm, f"{lab} arm", 700 + uid, (0.0, 0.0)))
        sgn = "" if sign > 0 else "-"
        top = self.add(Panel(
            f"{arm}.Up", arm, "panel", [rect(0.5 * w, 0.0, length)], turning(TAB_LIFT), page,
            Hinge(arm_at(angle(0.0), TAB_LIFT) @ K, K.copy(), "PULL", dict(
                var="p", uid=uid, fn=lambda q: angle(q) - angle(0.0),
                expr=f"{sgn}(atan({c:.9g}*(p-0.5))-({th0:.9g}))")),
            f"{lab}: waving arm"))
        tail = self.add(Panel(f"{arm}.Tail", arm, "panel",
                              [rect(0.5 * tail_w, -reach, 0.0)], turning(-(th + TAB_LIFT)),
                              top.name, None, f"{lab}: the arm's tail, under the page"))
        tail.outside = True
        self.fold_kind[frozenset((top.name, tail.name))] = "skip"
        self.soft.add(frozenset((top.name, tail.name)))
        # the strip, below the slit
        M0 = frame(S + lo * pdir - low * Z, pdir, side)
        Fs = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))

        def moving(t):
            return pa(t) @ Matrix.Translation(at(self.pull_q(uid, t)) * pdir) @ M0

        strip = [[(0.0, -half), (hi - lo, -half), (hi - lo, half), (0.0, half)]]
        for s in (s0 - travel - EAR_LONG, s0 + STRAP):  # the stops
            for y0, y1 in ((-half - EAR_REACH, -half), (half, half + EAR_REACH)):
                strip.append([(s - lo, y0), (s - lo + EAR_LONG, y0),
                              (s - lo + EAR_LONG, y1), (s - lo, y1)])
        self.add_piece(Piece(ps, f"{lab} strip", 1 + uid, (-lo, 0.0)))
        under = self.add(Panel(f"{ps}.Strip", ps, "panel", strip, moving, page,
                               Hinge(M0 @ Fs, Fs, "SLIDE", dict(var="p", uid=uid, fn=at,
                                                                expr=f"{travel:.9g}*p")),
                               f"{lab}: pull strip, the arm's tail pinned to it"))
        under.outside = True
        self.soft.add(frozenset((tail.name, under.name)))
        Ms = Matrix.Translation(-(th + TAB_LIFT) * Z) @ M0
        self._straps(uid, [(f"Strap{uid}", f"{lab} guide strap", s0, half + 0.5)], page, under,
                     lo, Ms)
        if notch:
            self._slide_notch(page, S + E * pdir, pdir, side, notch, deep, lab)
        self.slides[uid] = dict(label=lab, travel=travel)

    def _knee(self, m, rider, page, C, pdir, side, F, cross, travel, moving):
        """Two panels, each half of F, between an end glued on the page at F
        and an end on the strip's tongues: flat at rest, and a ridge as the
        ends are pulled together. Returns the moving end."""
        uid, lab = m["uid"], m["label"]
        pa = self.panels[page].asm
        v, L = 0.5 * cross, 0.5 * F
        lift = 2 * TAB_LIFT * Z
        B = C + F * pdir + lift

        def phi(q):
            return math.acos(max(-1.0, min(1.0, 1.0 - travel * q / F)))

        P = f"acos(1-{travel / F:.9g}*p)"

        def up(f):
            """From the glued end towards the ridge."""
            return -pdir * math.cos(f) + Z * math.sin(f)

        def down(f):
            return -pdir * math.cos(f) - Z * math.sin(f)

        def asm1(t):
            d = up(phi(self.pull_q(uid, t)))
            return pa(t) @ frame(B, -d, side) @ Matrix.Translation((-F, 0.0, 0.0))

        def asm2(t):
            f = phi(self.pull_q(uid, t))
            A = B + L * up(f)
            return pa(t) @ frame(A, -down(f), side) @ Matrix.Translation((-L, 0.0, 0.0))

        def rect(a, b):
            return [[(a, -v), (b, -v), (b, v), (a, v)]]

        self.add_piece(Piece(rider, f"{lab} knee", 700 + uid, (L, 0.0)))
        base = self.add(Panel(f"{rider}.Base", rider, "tab", rect(F, F + 8.0),
                              lambda t: pa(t) @ frame(C + lift, pdir, side), page, None,
                              f"{lab}: knee's fixed end"))
        h1 = hinge_frame_2d((F, 0.0), (0.0, -1.0))
        p1 = self.add(Panel(f"{rider}.K1", rider, "panel", rect(L, F), asm1, base.name,
                            Hinge(h1, h1, "PULL", dict(var="p", uid=uid, fn=phi, expr=P)),
                            f"{lab}: knee"))
        h2 = hinge_frame_2d((L, 0.0), (0.0, -1.0))
        self.add(Panel(f"{rider}.K2", rider, "panel", rect(0.0, L), asm2, p1.name,
                       Hinge(h2, h2, "PULL", dict(var="p", uid=uid,
                                                  fn=lambda q: -2.0 * phi(q),
                                                  expr=f"-2*{P}")),
                       f"{lab}: knee"))
        Me = frame(C + lift, pdir, side)
        Fs = frame(Vector((0.0, 0.0, 0.0)), (0, -1, 0), (1, 0, 0))
        end = self.add(Panel(f"{rider}.End", rider, "panel", rect(-2 * FOOT - 2.0, 0.0),
                             moving(Me), page,
                             Hinge(Me @ Fs, Fs, "SLIDE",
                                   dict(var="p", uid=uid, fn=lambda q: travel * q,
                                        expr=f"{travel:.9g}*p")),
                             f"{lab}: knee's moving end"))
        self.soft.add(frozenset((f"{rider}.K2", end.name)))
        self.fold_kind[frozenset((f"{rider}.K2", end.name))] = "valley"
        self.fold_kind[frozenset((f"{rider}.K1", f"{rider}.K2"))] = "mountain"
        self.fold_kind[frozenset((base.name, p1.name))] = "valley"
        return end


def _sin(k):
    return math.sin(math.pi * k / 16)


def _cos(k):
    return math.cos(math.pi * k / 16)
