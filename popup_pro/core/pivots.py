"""Pivot hinges: a disc of card turning on a face, held by a paper hub
through a hole in it. Mixed into Model (model.py)."""
import math

from mathutils import Matrix

from .base import Hinge, Panel, Piece, TAB_LIFT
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
    don't)."""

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

        def at(z):
            M = B @ Matrix.Translation((0.0, 0.0, z * L))
            return lambda t, M=M: fa(t) @ M

        style = m.get("pivot_style", "HUB")
        rh = 0.55 * hub if style == "HUB" else 0.6 * hub  # (the hole in the disc)
        # ---- the disc, turning about the face's normal
        pd = f"Pivot{uid}"
        self.add_piece(Piece(pd, lab, 1 + uid, (0.0, 0.0)))
        disc = _circle(R, 48)
        polys = [disc]
        hl = float(m.get("pivot_handle", 0.0))
        if hl > 0.1:
            a = math.radians(float(m.get("turn", 0.0)))
            d_ = (-math.sin(a), math.cos(a))  # (up the face, turned)
            n_ = (d_[1], -d_[0])
            hw = min(0.25 * R, 8.0)
            r0 = math.sqrt(max(0.0, R * R - hw * hw))  # (from the chord: no overlap)
            polys.append(ccw([(r0 * d_[0] + s * hw * n_[0], r0 * d_[1] + s * hw * n_[1])
                              for s in (-1, 1)] +
                             [((R + hl) * d_[0] + s * hw * n_[0],
                               (R + hl) * d_[1] + s * hw * n_[1]) for s in (1, -1)]))
        Kx = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        Hp = B @ Matrix.Translation((0.0, 0.0, 2 * L)) @ Kx
        Fc = Kx.copy()
        Fci = Fc.inverted()

        def asm_disc(t):
            return fa(t) @ Hp @ Matrix.Rotation(A * self.pull_q(uid, t), 4, "Y") @ Fci

        p = self.add(Panel(f"{pd}.Disc", pd, "panel", [ccw(q) for q in polys], asm_disc, face,
                           Hinge(Hp, Fc, "PULL", dict(var="p", uid=uid, fn=lambda q: A * q,
                                                      expr=f"radians({deg:.6g}*p)")),
                           f"{lab}: disc"))
        self.carve(pd, _circle(rh, 24), {p.name}, lab)
        if m.get("pivot_window"):
            # a window part way out, up the disc: what's under it shows through
            wy, ww, wh = 0.62 * R, 0.4 * R, 0.3 * R
            if wy - 0.5 * wh > rh + 2.0:
                self.carve(pd, [(-0.5 * ww, wy - 0.5 * wh), (0.5 * ww, wy - 0.5 * wh),
                                (0.5 * ww, wy + 0.5 * wh), (-0.5 * ww, wy + 0.5 * wh)],
                           {p.name}, lab)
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
        self.pivots[uid] = dict(label=lab, disc=f"{pd}.Disc", top=top, turn=deg)
        self.stack_ok.add(frozenset((lab, self.panels[face].label.split(":")[0])))
