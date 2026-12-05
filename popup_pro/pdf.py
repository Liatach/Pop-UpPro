"""PDF out: the export's own SVG sheets drawn into one PDF, a page per sheet
at true size (millimetres), so it prints at 100% with no importing or
scaling. Covers what the exporter writes: paths (lines and curves), rects,
circles, text, PNG images, clip paths, groups and transforms, fill and
stroke colours, widths, dashes, caps, joins and opacity."""
import base64
import hashlib
import os
import re
import tempfile
import xml.etree.ElementTree as ET
import zlib

PT = 72.0 / 25.4  # points per mm
SVGNS = "{http://www.w3.org/2000/svg}"
NAMED = {"black": (0, 0, 0), "white": (1, 1, 1), "red": (1, 0, 0), "green": (0, 0.5, 0),
         "blue": (0, 0, 1), "grey": (0.5, 0.5, 0.5), "gray": (0.5, 0.5, 0.5),
         "yellow": (1, 1, 0), "orange": (1, 0.65, 0)}
_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _color(v):
    if v is None:
        return None
    v = v.strip().lower()
    if v in ("none", "transparent", ""):
        return None
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        try:
            return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
        except ValueError:
            return (0, 0, 0)
    if v.startswith("rgb("):
        n = [float(x) for x in _NUM.findall(v)][:3]
        return tuple(x / 255.0 for x in n) if len(n) == 3 else (0, 0, 0)
    return NAMED.get(v, (0, 0, 0))


def _mul(a, b):
    """Affine a then b? No: a @ b, as SVG nests (a outer)."""
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1],
            a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def _transform(s):
    import math
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in _NUM.findall(args)]
        if name == "matrix" and len(v) == 6:
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            a = math.radians(v[0])
            c_, s_ = math.cos(a), math.sin(a)
            t = (c_, s_, -s_, c_, 0, 0)
            if len(v) == 3:
                t = _mul(_mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        else:
            continue
        m = _mul(m, t)
    return m


def _f(x):
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def _path_ops(d):
    """SVG path data as PDF path operators (absolute coords)."""
    toks = re.findall(r"[MmLlHhVvCcSsQqTtZzAa]|" + _NUM.pattern, d or "")
    out, i, cmd = [], 0, None
    x = y = sx = sy = 0.0
    lc = None  # (last cubic control, for S)

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                out.append("h")
                x, y = sx, sy
                lc = None
                continue
        if cmd is None:
            i += 1
            continue
        rel = cmd.islower()
        c = cmd.upper()
        try:
            if c == "M":
                nx, ny = num(), num()
                if rel:
                    nx, ny = x + nx, y + ny
                x, y, sx, sy = nx, ny, nx, ny
                out.append(f"{_f(x)} {_f(y)} m")
                cmd = "l" if rel else "L"
                lc = None
            elif c == "L":
                nx, ny = num(), num()
                x, y = (x + nx, y + ny) if rel else (nx, ny)
                out.append(f"{_f(x)} {_f(y)} l")
                lc = None
            elif c == "H":
                nx = num()
                x = x + nx if rel else nx
                out.append(f"{_f(x)} {_f(y)} l")
                lc = None
            elif c == "V":
                ny = num()
                y = y + ny if rel else ny
                out.append(f"{_f(x)} {_f(y)} l")
                lc = None
            elif c in "CS":
                if c == "C":
                    p = [num() for _ in range(6)]
                    if rel:
                        p = [p[k] + (x if k % 2 == 0 else y) for k in range(6)]
                else:
                    q = [num() for _ in range(4)]
                    if rel:
                        q = [q[k] + (x if k % 2 == 0 else y) for k in range(4)]
                    c1 = (2 * x - lc[0], 2 * y - lc[1]) if lc else (x, y)
                    p = [c1[0], c1[1]] + q
                out.append(" ".join(_f(v) for v in p) + " c")
                lc = (p[2], p[3])
                x, y = p[4], p[5]
            elif c == "Q":
                p = [num() for _ in range(4)]
                if rel:
                    p = [p[k] + (x if k % 2 == 0 else y) for k in range(4)]
                c1 = (x + 2 / 3 * (p[0] - x), y + 2 / 3 * (p[1] - y))
                c2 = (p[2] + 2 / 3 * (p[0] - p[2]), p[3] + 2 / 3 * (p[1] - p[3]))
                out.append(" ".join(_f(v) for v in (*c1, *c2, p[2], p[3])) + " c")
                x, y = p[2], p[3]
                lc = None
            elif c == "A":  # (not written by the exporter: a straight line will do)
                p = [num() for _ in range(7)]
                x, y = (x + p[5], y + p[6]) if rel else (p[5], p[6])
                out.append(f"{_f(x)} {_f(y)} l")
                lc = None
            else:
                i += 1
        except (IndexError, ValueError):
            break
    return out


# Helvetica's widths (per 1000 em) for printable ASCII, for centring labels
_HW = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
       556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
       1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
       667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
       333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
       556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]


def _text_width(s, size, bold):
    w = sum(_HW[ord(ch) - 32] if 32 <= ord(ch) < 127 else 556 for ch in s)
    return w / 1000.0 * size * (1.06 if bold else 1.0)


def _pdf_text(s):
    b = s.encode("cp1252", "replace")
    return "(" + b.decode("latin-1").replace("\\", "\\\\").replace("(", "\\(") \
        .replace(")", "\\)") + ")"


class _Doc:
    def __init__(self):
        self.objs = []  # bytes, in order (object n is objs[n - 1])
        self.images = {}  # digest -> object number
        self.alphas = {}  # (ca, CA) -> name

    def add(self, data):
        self.objs.append(data)
        return len(self.objs)

    def reserve(self):
        self.objs.append(None)
        return len(self.objs)

    def stream(self, dict_, data, compress=True):
        if compress:
            data = zlib.compress(data, 6)
            dict_ = dict_ + " /Filter /FlateDecode"
        return self.add(f"<< {dict_} /Length {len(data)} >>\nstream\n".encode("latin-1")
                        + data + b"\nendstream")

    def image(self, png_bytes):
        key = hashlib.sha1(png_bytes).hexdigest()
        if key in self.images:
            return self.images[key]
        n = _png_to_pdf(self, png_bytes)
        self.images[key] = n
        return n

    def save(self, pages, path, fonts):
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offs = []
        for k, o in enumerate(self.objs):
            offs.append(len(out))
            out += f"{k + 1} 0 obj\n".encode("latin-1") + o + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(self.objs) + 1}\n0000000000 65535 f \n".encode("latin-1")
        for o in offs:
            out += f"{o:010d} 00000 n \n".encode("latin-1")
        root = pages["catalog"]
        out += (f"trailer\n<< /Size {len(self.objs) + 1} /Root {root} 0 R >>\nstartxref\n"
                f"{xref}\n%%EOF\n").encode("latin-1")
        with open(path, "wb") as fh:
            fh.write(out)


def _png_to_pdf(doc, png_bytes):
    """A PNG as a PDF image XObject (its alpha as a soft mask)."""
    import numpy as np
    w, h, rgba = _decode_png(png_bytes)
    rgb = np.ascontiguousarray(rgba[..., :3]).astype(np.uint8).tobytes()
    a = rgba[..., 3].astype(np.uint8)
    smask = ""
    if (a < 255).any():
        sm = doc.stream(f"/Type /XObject /Subtype /Image /Width {w} /Height {h} "
                        f"/ColorSpace /DeviceGray /BitsPerComponent 8", a.tobytes())
        smask = f" /SMask {sm} 0 R"
    return doc.stream(f"/Type /XObject /Subtype /Image /Width {w} /Height {h} "
                      f"/ColorSpace /DeviceRGB /BitsPerComponent 8{smask}", rgb)


def _decode_png(data):
    """PNG bytes -> (width, height, uint8 array h x w x 4, top row first)."""
    import numpy as np
    try:  # Blender reads any PNG (palettes, 16 bit, interlaced) quickly
        import bpy
        fd, p = tempfile.mkstemp(suffix=".png")
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        try:
            img = bpy.data.images.load(p, check_existing=False)
            try:
                w, h = img.size
                px = np.empty(w * h * 4, np.float32)
                img.pixels.foreach_get(px)
            finally:
                bpy.data.images.remove(img)
        finally:
            os.remove(p)
        arr = (np.clip(px.reshape(h, w, 4)[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
        return w, h, arr
    except ImportError:
        return _decode_png_py(data)


def _decode_png_py(data):
    """A plain 8 bit PNG decoder (outside Blender: tests and tools)."""
    import struct

    import numpy as np
    pos, chunks = 8, {}
    idat = bytearray()
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"IDAT":
            idat += body
        else:
            chunks[typ] = body
        pos += 12 + n
    w, h, depth, ctype = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    if depth != 8:
        raise ValueError("only 8 bit PNGs")
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    out = np.zeros((h, stride), np.int32)
    prev = np.zeros(stride, np.int32)
    for r in range(h):
        f = raw[r * (stride + 1)]
        line = np.frombuffer(raw, np.uint8, stride, r * (stride + 1) + 1).astype(np.int32)
        if f == 0:
            cur = line
        elif f == 2:
            cur = (line + prev) & 255
        else:
            cur = np.zeros(stride, np.int32)
            for i in range(stride):
                a = cur[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                if f == 1:
                    p = a
                elif f == 3:
                    p = (a + b) >> 1
                else:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                cur[i] = (line[i] + p) & 255
        out[r] = cur
        prev = cur
    px = out.reshape(h, w, ch).astype(np.uint8)
    if ch == 1:
        px = np.dstack([px[..., 0]] * 3 + [np.full((h, w), 255, np.uint8)])
    elif ch == 2:
        px = np.dstack([px[..., 0]] * 3 + [px[..., 1]])
    elif ch == 3:
        px = np.dstack([px, np.full((h, w), 255, np.uint8)])
    return w, h, px


class _Page:
    """One SVG drawn as one page's content stream."""

    def __init__(self, doc, root):
        self.doc = doc
        self.ops = []
        self.xobjs = {}
        self.gs = {}
        self.fonts = set()
        self.clips = {}
        for el in root.iter():
            if el.tag == SVGNS + "clipPath" and el.get("id"):
                self.clips[el.get("id")] = el

    # ---- state
    def _style(self, el, inh):
        st = dict(inh)
        for k in ("fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linecap",
                  "stroke-linejoin", "fill-opacity", "stroke-opacity", "font-size",
                  "font-weight", "text-anchor", "display"):
            if el.get(k) is not None:
                st[k] = el.get(k)
        for part in (el.get("style") or "").split(";"):
            if ":" in part:
                k, v = part.split(":", 1)
                st[k.strip()] = v.strip()
        op = float(el.get("opacity", 1.0) or 1.0)
        st["opacity"] = inh.get("opacity", 1.0) * op
        return st

    def _alpha(self, ca, CA):
        key = (round(ca, 3), round(CA, 3))
        if key == (1.0, 1.0):
            return
        name = self.doc.alphas.get(key)
        if name is None:
            name = f"GA{len(self.doc.alphas) + 1}"
            self.doc.alphas[key] = name
            self.doc.alphas[name] = self.doc.add(
                f"<< /Type /ExtGState /ca {key[0]} /CA {key[1]} >>".encode("latin-1"))
        self.gs[name] = self.doc.alphas[name]
        self.ops.append(f"/{name} gs")

    def _clip(self, ref):
        m = re.match(r"url\(#([^)]+)\)", ref or "")
        cp = self.clips.get(m.group(1)) if m else None
        if cp is None:
            return False
        ops = []
        for ch in cp:
            if ch.tag == SVGNS + "path":
                ops += _path_ops(ch.get("d"))
            elif ch.tag == SVGNS + "rect":
                ops += self._rect_ops(ch)
        if not ops:
            return False
        self.ops += ops + ["W n"]
        return True

    @staticmethod
    def _rect_ops(el):
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        w, h = float(el.get("width", 0)), float(el.get("height", 0))
        return [f"{_f(x)} {_f(y)} {_f(w)} {_f(h)} re"]

    @staticmethod
    def _circle_ops(el):
        cx, cy, r = float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("r", 0))
        k = 0.5523 * r
        return [f"{_f(cx + r)} {_f(cy)} m",
                f"{_f(cx + r)} {_f(cy + k)} {_f(cx + k)} {_f(cy + r)} {_f(cx)} {_f(cy + r)} c",
                f"{_f(cx - k)} {_f(cy + r)} {_f(cx - r)} {_f(cy + k)} {_f(cx - r)} {_f(cy)} c",
                f"{_f(cx - r)} {_f(cy - k)} {_f(cx - k)} {_f(cy - r)} {_f(cx)} {_f(cy - r)} c",
                f"{_f(cx + k)} {_f(cy - r)} {_f(cx + r)} {_f(cy - k)} {_f(cx + r)} {_f(cy)} c",
                "h"]

    def _paint(self, ops, st):
        fill = _color(st.get("fill", "#000000"))
        stroke = _color(st.get("stroke"))
        if fill is None and stroke is None:
            return
        op = st.get("opacity", 1.0)
        fo = op * float(st.get("fill-opacity", 1.0))
        so = op * float(st.get("stroke-opacity", 1.0))
        self.ops.append("q")
        self._alpha(fo if fill else 1.0, so if stroke else 1.0)
        if fill:
            self.ops.append(f"{_f(fill[0])} {_f(fill[1])} {_f(fill[2])} rg")
        if stroke:
            self.ops.append(f"{_f(stroke[0])} {_f(stroke[1])} {_f(stroke[2])} RG")
            self.ops.append(f"{_f(float(st.get('stroke-width', 1.0)))} w")
            cap = {"round": 1, "square": 2}.get(st.get("stroke-linecap"), 0)
            join = {"round": 1, "bevel": 2}.get(st.get("stroke-linejoin"), 0)
            self.ops.append(f"{cap} J {join} j")
            da = st.get("stroke-dasharray")
            if da and da != "none":
                v = [float(x) for x in _NUM.findall(da)]
                if v and sum(v) > 0:
                    self.ops.append("[" + " ".join(_f(x) for x in v) + "] 0 d")
        self.ops += ops
        self.ops.append("B" if fill and stroke else ("f" if fill else "S"))
        self.ops.append("Q")

    # ---- drawing
    def draw(self, el, inh):
        tag = el.tag.replace(SVGNS, "")
        if tag in ("defs", "clipPath", "title", "desc", "metadata", "style"):
            return
        st = self._style(el, inh)
        if st.get("display") == "none":
            return
        tr = el.get("transform")
        cp = el.get("clip-path")
        wrap = bool(tr or cp)
        if wrap:
            self.ops.append("q")
            if tr:
                m = _transform(tr)
                self.ops.append(" ".join(_f(v) for v in m) + " cm")
            if cp:
                self._clip(cp)
        if tag in ("svg", "g", "a"):
            for ch in el:
                self.draw(ch, st)
        elif tag == "path":
            self._paint(_path_ops(el.get("d")), st)
        elif tag == "rect":
            self._paint(self._rect_ops(el), st)
        elif tag == "circle":
            self._paint(self._circle_ops(el), st)
        elif tag in ("line", "polyline", "polygon"):
            if tag == "line":
                pts = [(el.get("x1"), el.get("y1")), (el.get("x2"), el.get("y2"))]
                pts = [(float(a or 0), float(b or 0)) for a, b in pts]
            else:
                v = [float(x) for x in _NUM.findall(el.get("points", ""))]
                pts = list(zip(v[::2], v[1::2]))
            if pts:
                ops = [f"{_f(pts[0][0])} {_f(pts[0][1])} m"] + \
                      [f"{_f(x)} {_f(y)} l" for x, y in pts[1:]]
                if tag == "polygon":
                    ops.append("h")
                self._paint(ops, st)
        elif tag == "image":
            self._image(el, st)
        elif tag == "text":
            self._text(el, st)
        if wrap:
            self.ops.append("Q")

    def _image(self, el, st):
        href = el.get("href") or el.get("{http://www.w3.org/1999/xlink}href") or ""
        data = None
        if href.startswith("data:image/png;base64,"):
            data = base64.b64decode(href.split(",", 1)[1])
        elif href and not href.startswith("data:") and os.path.isfile(href):
            with open(href, "rb") as fh:
                data = fh.read()
        if not data:
            return
        try:
            n = self.doc.image(data)
        except Exception:  # (an unreadable picture: leave it out, keep the page)
            return
        name = f"Im{n}"
        self.xobjs[name] = n
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        w, h = float(el.get("width", 0)), float(el.get("height", 0))
        self.ops.append("q")
        self._alpha(st.get("opacity", 1.0), 1.0)
        self.ops.append(f"{_f(w)} 0 0 {_f(-h)} {_f(x)} {_f(y + h)} cm /{name} Do Q")

    def _text(self, el, st):
        s = "".join(el.itertext()).strip()
        if not s:
            return
        size = float(re.sub(r"[a-z]+", "", st.get("font-size", "4")) or 4)
        bold = st.get("font-weight") in ("bold", "700", "800", "900")
        font = "F2" if bold else "F1"
        self.fonts.add(font)
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        anchor = st.get("text-anchor")
        if anchor in ("middle", "end"):
            w = _text_width(s, size, bold)
            x -= w / 2 if anchor == "middle" else w
        fill = _color(st.get("fill", "#000000")) or (0, 0, 0)
        self.ops.append("q")
        self._alpha(st.get("opacity", 1.0), 1.0)
        self.ops.append(f"{_f(fill[0])} {_f(fill[1])} {_f(fill[2])} rg")
        self.ops.append(f"BT /{font} {_f(size)} Tf 1 0 0 -1 {_f(x)} {_f(y)} Tm "
                        f"{_pdf_text(s)} Tj ET Q")


def _size_mm(root):
    vb = [float(v) for v in _NUM.findall(root.get("viewBox", ""))]

    def mm(v, fallback):
        if not v:
            return fallback
        n = float(_NUM.findall(v)[0])
        unit = re.sub(_NUM.pattern, "", v).strip()
        return {"mm": n, "cm": 10 * n, "in": 25.4 * n, "pt": n / PT, "px": n * 25.4 / 96}.get(
            unit, n)
    W = mm(root.get("width"), vb[2] if len(vb) == 4 else 210)
    H = mm(root.get("height"), vb[3] if len(vb) == 4 else 297)
    return W, H, vb if len(vb) == 4 else [0, 0, W, H]


def svgs_to_pdf(svg_paths, pdf_path):
    """Write the SVG sheets as one PDF, a page each at their true size."""
    doc = _Doc()
    f1 = doc.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                 b"/Encoding /WinAnsiEncoding >>")
    f2 = doc.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
                 b"/Encoding /WinAnsiEncoding >>")
    pages_n = doc.reserve()
    kids = []
    for p in svg_paths:
        root = ET.parse(p).getroot()
        W, H, vb = _size_mm(root)
        page = _Page(doc, root)
        # user units (viewBox) to points, y down
        sx, sy = W / vb[2] * PT, H / vb[3] * PT
        page.ops.append(f"{_f(sx)} 0 0 {_f(-sy)} {_f(-vb[0] * sx)} {_f(H * PT + vb[1] * sy)} cm")
        page.draw(root, {"opacity": 1.0})
        content = doc.stream("", "\n".join(page.ops).encode("latin-1"))
        res = ["/Font << /F1 %d 0 R /F2 %d 0 R >>" % (f1, f2)]
        if page.xobjs:
            res.append("/XObject << " + " ".join(f"/{k} {v} 0 R" for k, v in page.xobjs.items())
                       + " >>")
        if page.gs:
            res.append("/ExtGState << " + " ".join(f"/{k} {v} 0 R" for k, v in page.gs.items())
                       + " >>")
        kids.append(doc.add((f"<< /Type /Page /Parent {pages_n} 0 R /MediaBox [0 0 "
                             f"{_f(W * PT)} {_f(H * PT)}] /Resources << {' '.join(res)} >> "
                             f"/Contents {content} 0 R >>").encode("latin-1")))
    doc.objs[pages_n - 1] = (f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] "
                             f"/Count {len(kids)} >>").encode("latin-1")
    catalog = doc.add(f"<< /Type /Catalog /Pages {pages_n} 0 R >>".encode("latin-1"))
    doc.save({"catalog": catalog}, pdf_path, (f1, f2))
    return len(kids)


def export_pdf(scene, filepath, export_fn, **settings):
    """Export through the SVG exporter into a scratch folder, then gather its
    sheets into one PDF at filepath. Returns the PDF's path."""
    import shutil
    tmp = tempfile.mkdtemp(prefix="popup_pdf_")
    try:
        base = os.path.splitext(os.path.basename(filepath))[0] or "popup"
        files = export_fn(scene, os.path.join(tmp, base + ".svg"), **settings)
        svgs = [f for f in files if f.lower().endswith(".svg")]
        if not svgs:
            raise RuntimeError("nothing to export")
        svgs_to_pdf(svgs, filepath)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return filepath
