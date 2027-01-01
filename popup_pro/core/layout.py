"""Print layout: the card fills sheet 1, loose pieces are nested by their own
shapes onto further sheets. Each piece gets a rigid 2D placement (a 4x4 matrix that maps
its pattern space onto the layout plane, in millimetres).

Sheets sit in a row in front of the assembled card (towards -Y), so the
layout and the folded card can be seen side by side."""

import math

import numpy as np
from mathutils import Matrix

from .geom import bbox2, rot2

SHEET_GAP = 20.0
LAYOUT_DROP = 40.0
CELL = 2.0  # (the packing grid, mm)
PACK_GAP = 4.0  # between one piece's paper and the next's


class Sheet:
    def __init__(self, index, size, origin):
        self.index = index
        self.size = size
        self.origin = origin  # lower-left corner in layout mm


def place(rot, dx, dy):
    m = Matrix.Rotation(rot, 4, "Z")
    m[0][3], m[1][3] = dx, dy
    return m


def _raster(polys):
    """Grid cells the polygons (mm, from 0, 0) cover or touch."""
    pts = [q for p in polys for q in p]
    w = max(q[0] for q in pts)
    h = max(q[1] for q in pts)
    nx, ny = max(1, int(math.ceil(w / CELL - 1e-6))), max(1, int(math.ceil(h / CELL - 1e-6)))
    out = np.zeros((ny, nx), bool)
    for poly in polys:
        a = np.array(poly, float)
        b = np.roll(a, -1, axis=0)
        lo, hi = a.min(0), a.max(0)
        i0, j0 = int(lo[1] // CELL), int(lo[0] // CELL)
        i1 = min(ny, int(hi[1] // CELL) + 1)
        j1 = min(nx, int(hi[0] // CELL) + 1)
        if i1 > i0 and j1 > j0:  # (cells whose middle is inside)
            X = (np.arange(j0, j1) + 0.5)[None, :, None] * CELL
            Y = (np.arange(i0, i1) + 0.5)[:, None, None] * CELL
            cross = (a[:, 1] > Y) != (b[:, 1] > Y)
            dy = np.where(b[:, 1] == a[:, 1], 1.0, b[:, 1] - a[:, 1])
            at = a[:, 0] + (Y - a[:, 1]) * (b[:, 0] - a[:, 0]) / dy
            out[i0:i1, j0:j1] |= (np.sum(cross & (X < at), axis=2) % 2).astype(bool)
        # and every cell the outline runs through
        for p, q in zip(a, b):
            n = int(np.hypot(*(q - p)) / (0.5 * CELL)) + 2
            s = p + (q - p) * np.linspace(0.0, 1.0, n)[:, None]
            out[np.clip((s[:, 1] / CELL).astype(int), 0, ny - 1),
                np.clip((s[:, 0] / CELL).astype(int), 0, nx - 1)] = True
    return out


def _spread(mask, r):
    """mask grown by r cells all round (into a bigger array)."""
    ny, nx = mask.shape
    out = np.zeros((ny + 2 * r, nx + 2 * r), bool)
    for di in range(-r, r + 1):
        for dj in range(-r, r + 1):
            if di * di + dj * dj <= r * r + 1:
                out[r + di:r + di + ny, r + dj:r + dj + nx] |= mask
    return out


class _Grid:
    """What's taken on one sheet, and where a new shape would go."""

    def __init__(self, size, margin, r):
        self.ny = max(1, int((size[1] - 2 * margin) // CELL))
        self.nx = max(1, int((size[0] - 2 * margin) // CELL))
        self.r = r
        self.occ = np.zeros((self.ny + 2 * r, self.nx + 2 * r))
        self.free = self.ny * self.nx
        self.shape = tuple(n + (n & 1) for n in self.occ.shape)
        self.f = None

    def find(self, mask, grown):
        """Lowest, then leftmost, clear place for mask: (top, j, i) or None."""
        my, mx = mask.shape
        if my > self.ny or mx > self.nx or mask.sum() > self.free:
            return None
        if self.f is None:
            self.f = np.fft.rfft2(self.occ, self.shape)
        hits = np.fft.irfft2(self.f * np.conj(np.fft.rfft2(grown, self.shape)), self.shape)
        ok = hits[:self.ny - my + 1, :self.nx - mx + 1] < 0.5
        rows = np.nonzero(ok.any(axis=1))[0]
        if not len(rows):
            return None
        i = int(rows[0])
        j = int(np.argmax(ok[i]))
        return (i + my, j, i)

    def take(self, mask, i, j):
        r = self.r
        cells = self.occ[r + i:r + i + mask.shape[0], r + j:r + j + mask.shape[1]]
        cells[mask] = 1.0
        self.free -= int(mask.sum())
        self.f = None


def build_layout(model, margin=8.0, gap=PACK_GAP):
    card_sheet = tuple(model.card.get("sheet", (2 * model.W, model.H)))
    piece_sheet = tuple(model.card.get("piece_sheet", card_sheet))
    sheets = []
    prints = {}
    on_sheet = {}

    def new_sheet(size):
        if sheets:
            last = sheets[-1]
            x = last.origin[0] + last.size[0] + SHEET_GAP
        else:
            x = -size[0] / 2.0
        s = Sheet(len(sheets), size, (x, -size[1] - LAYOUT_DROP))
        sheets.append(s)
        return s

    # sheet 1: the card, centred
    s0 = new_sheet(card_sheet)
    H = model.H
    prints["Card"] = place(0.0, s0.origin[0] + card_sheet[0] / 2.0,
                           s0.origin[1] + (card_sheet[1] - H) / 2.0)
    on_sheet["Card"] = 0

    loose = [p for p in model.pieces.values() if not p.is_card and p.panels]

    def outline(piece):
        return [poly for n in piece.panels for poly in model.panels[n].polys if len(poly) > 2]

    def area(piece):  # (the biggest go down first, the small ones fill in)
        pts = [q for poly in outline(piece) for q in poly]
        if not pts:
            return 0.0
        x0, y0, x1, y1 = bbox2(pts)
        return (x1 - x0) * (y1 - y0)

    loose.sort(key=lambda p: (-round(area(p)), p.slot))
    # sheets a piece may go on, smallest first: the piece paper either way
    # round, then the card's sheet either way round
    sizes = []
    for sz in (piece_sheet, piece_sheet[::-1], card_sheet, card_sheet[::-1]):
        if tuple(sz) not in sizes:
            sizes.append(tuple(sz))

    def fits(o, sz):
        return o[3] <= sz[0] - 2 * margin + 1e-6 and o[4] <= sz[1] - 2 * margin + 1e-6

    r = max(1, int(math.ceil(gap / CELL)))
    grids = []  # (sheet, what's taken on it)
    for piece in loose:
        polys = outline(piece)
        pts = [q for poly in polys for q in poly]
        if not pts:
            continue
        opts = {}
        up = getattr(piece, "upright", False)
        # upright: True for the pattern's y up as it stands, or the pattern
        # direction that is up (a rising sheet's height runs along its x)
        k_up = 0
        if isinstance(up, tuple):
            k_up = round((0.5 * math.pi - math.atan2(up[1], up[0])) / (0.5 * math.pi)) % 4
        for k in range(4):
            x0, y0, x1, y1 = bbox2([rot2(q, k * math.pi / 2) for q in pts])
            opts[k] = (k, x0, y0, x1 - x0, y1 - y0)
        best, size = None, None
        for sz in sizes:
            ok = [o for o in opts.values() if fits(o, sz)]
            if not ok:
                continue
            if up and any(o[0] == k_up for o in ok):
                ok = [opts[k_up]]  # the way up it stands (frames, stage sets, rising sheets)
            best, size = ok, sz
            break
        if best is None:
            size = max(sizes, key=lambda z: z[0] * z[1])
            k, x0, y0, w, h = min(opts.values(),
                                  key=lambda o: max(o[3] - size[0], o[4] - size[1]))
            hint = ""
            if piece.name.startswith("Tube") and not piece.name.endswith("b"):
                hint = " (Strips: 2 cuts its walls in two)"
            model.warn(f"{piece.label}: bigger than the print sheet{hint}")
        elif size != tuple(piece_sheet):
            model.warn(f"{piece.label}: too big for the piece paper, so it has a "
                       f"{size[0]:.0f} x {size[1]:.0f} mm sheet of its own")
        shapes = []
        for k, x0, y0, w, h in (best or []):
            mask = _raster([[(a - x0, b - y0) for a, b in
                             (rot2(q, k * math.pi / 2) for q in poly)] for poly in polys])
            shapes.append((k, x0, y0, mask, _spread(mask, r).astype(float)))
        put = None
        for sheet, grid in grids:
            if tuple(sheet.size) != size:
                continue
            for k, x0, y0, mask, grown in shapes:
                at = grid.find(mask, grown)
                if at is not None and (put is None or at < put[0]):
                    put = (at, k, x0, y0, mask, sheet, grid)
            if put is not None:
                break
        if put is None:
            sheet = new_sheet(size)
            grid = _Grid(size, margin, r)
            grids.append((sheet, grid))
            for k_, x0_, y0_, mask_, grown in shapes:
                at = grid.find(mask_, grown)
                if at is not None and (put is None or at < put[0]):
                    put = (at, k_, x0_, y0_, mask_, sheet, grid)
        if put is None:  # (it only just fits, or doesn't: a sheet to itself)
            if best:
                k, x0, y0 = best[0][:3]
            grid.free = 0
            i = j = 0
        else:
            (_, j, i), k, x0, y0, mask, sheet, grid = put
            grid.take(mask, i, j)
        ox = sheet.origin[0] + margin + j * CELL - x0
        oy = sheet.origin[1] + margin + i * CELL - y0
        prints[piece.name] = place(k * math.pi / 2, ox, oy)
        on_sheet[piece.name] = sheet.index
    return dict(sheets=sheets, prints=prints, on_sheet=on_sheet)
