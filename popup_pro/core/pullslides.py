"""Pull-strip slides (Birmingham 84): a picture on a strip behind the page,
slid past a window cut in it. Mixed into Model (model.py)."""
import math

from mathutils import Matrix, Vector

from .base import Hinge, Panel, Piece, TAB_LIFT, poly_area
from .geom import Z, ccw, frame
from .pivots import _circle, _window

STRAP, EAR_LONG, EAR_REACH, GLUE_END = 6.0, 4.0, 3.0, 8.0  # (the sleeve and stops)


class PullSlides:
    """A window in a page with a strip under it carrying two pictures side by
    side: pulled out past the page's edge, the second takes the first's place.
    A guide strap (the book's sleeve) holds the strip up to the page near the
    edge, and ears on the strip meet it at either end of the travel. It works
    like a flap, with the spread open, on its Pull slider."""

    def _pull_slide(self, m):
        uid, lab = m["uid"], m["label"]
        W, H = self.W, self.H
        left = m.get("side", "R") == "L"
        page = "Page.L" if left else "Page.R"
        cx = -float(m["x"]) if left else float(m["x"])
        cy = float(m["y"])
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
        # the strap's near side: far enough in that the ears ahead of it stay
        # under the page at full pull, if there's room for that
        # (of the windows; a wide sheet can't pass the strap, nor carry its stops)
        clear = front + travel + EAR_LONG if many and wide > half else front
        nearest = E - max(1.0, notch + 1.0) - STRAP - EAR_LONG  # (by the edge)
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
        Ms = Matrix.Translation(-(th + TAB_LIFT) * Z) @ M0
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

        # ---- the thumb notch, where the strip leaves
        if notch:
            mid = C + E * pdir
            pts = [mid + notch * (-pdir * _sin(k) + side * _cos(k)) for k in range(17)]
            self.carve("Card", [(p.x, p.y) for p in pts], {page}, lab)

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


def _sin(k):
    return math.sin(math.pi * k / 16)


def _cos(k):
    return math.cos(math.pi * k / 16)
