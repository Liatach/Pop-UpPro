"""v0.99.5: Export PDF, the sheets as one PDF, a page each at true size."""
# families: export
import os
import re
import sys
import tempfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import popup_pro as addon  # noqa: E402
from popup_pro import export_svg, pdf  # noqa: E402

addon.register()
sc = bpy.context.scene
st = sc.popup
st.live = False
assert bpy.ops.popup.add(kind="VFOLD") == {"FINISHED"}
assert bpy.ops.popup.add(kind="BOX") == {"FINISHED"}
assert bpy.ops.popup.build() == {"FINISHED"}
assert bpy.ops.popup.add_art() == {"FINISHED"}
img = bpy.data.images["Pop-up Art"]
w, h = img.size
px = np.zeros((h, w, 4), np.float32)
px[..., 0] = np.linspace(0, 1, w)[None, :]
px[..., 3] = 1
img.pixels.foreach_set(px.ravel())
img.update()

tmp = tempfile.mkdtemp()
svgs = export_svg.export(sc, os.path.join(tmp, "s.svg"), **export_svg.settings_from(st))
svgs = [f for f in svgs if f.endswith(".svg")]
p = os.path.join(tmp, "card.pdf")
assert bpy.ops.popup.export_pdf(filepath=p) == {"FINISHED"}
data = open(p, "rb").read()
assert data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF")
boxes = re.findall(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", data)
assert len(boxes) == len(svgs), (len(boxes), len(svgs))
# each page is its sheet's size in mm, in points
W, H, _ = pdf._size_mm(__import__("xml.etree.ElementTree").etree.ElementTree.parse(svgs[0]).getroot())
assert abs(float(boxes[0][0]) - W * 72 / 25.4) < 0.01 and abs(float(boxes[0][1]) - H * 72 / 25.4) < 0.01
# the art came through as an image, the labels as text
assert b"/Subtype /Image" in data
streams = [zlib.decompress(m) for m in re.findall(rb"/FlateDecode /Length \d+ >>\nstream\n(.*?)\nendstream",
                                                   data, re.S) if True]
txt = b"".join(s for s in streams if b" cm" in s and (b" l\n" in s or b"Tj" in s))
assert b"Tj" in txt and b" l\n" in txt
# xref offsets point at objects
xref = int(re.search(rb"startxref\n(\d+)", data).group(1))
assert data[xref:xref + 4] == b"xref"
for k, off in enumerate(re.findall(rb"^(\d{10}) 00000 n ", data, re.M)):
    assert data[int(off):].startswith(f"{k + 1} 0 obj".encode()), k
# outside Blender's image loader, the plain PNG reader agrees
import base64  # noqa: E402
svg = open(svgs[0]).read()
b64 = re.search(r'base64,([A-Za-z0-9+/=]+)', svg).group(1)
png = base64.b64decode(b64)
w1, h1, a1 = pdf._decode_png(png)
try:
    w2, h2, a2 = pdf._decode_png_py(png)
    assert (w1, h1) == (w2, h2) and np.abs(a1.astype(int) - a2.astype(int)).max() <= 1
except ValueError:
    pass  # (16 bit: Blender's path only)

# ---- a carousel: every stage's sheets in the one PDF
addon.unregister()
bpy.ops.wm.read_factory_settings(use_empty=True)
addon.register()
sc = bpy.context.scene
assert bpy.ops.popup.make_carousel(count=3) == {"FINISHED"}
from popup_pro import carousel  # noqa: E402
n = len([f for f in carousel.export(sc, os.path.join(tmp, "c.svg"),
                                    **export_svg.settings_from(sc.popup))
         if f.endswith(".svg")])
p = os.path.join(tmp, "carousel.pdf")
assert bpy.ops.popup.export_pdf(filepath=p) == {"FINISHED"}
assert len(re.findall(rb"/Type /Page /Parent", open(p, "rb").read())) == n, n
print("ok", n)
