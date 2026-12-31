# Builds fusion_addin/MeshMixS2C/resources/*.png: python tools/logo/make_fusion_icons.py fusion_addin/MeshMixS2C/resources
"""Fusion toolbar icons for the Mesh Mix-S2C add-in: the app logo's idea (a sphere, left half a triangle mesh,
right half a smooth surface with its curves, a bright seam) drawn flat on a transparent background, as Fusion's own
toolbar icons are. Drawn large and scaled down; the smallest sizes use fewer lines so they stay crisp."""
import math
import sys
from PIL import Image, ImageDraw, ImageFilter

MESH_FILL = (185, 194, 208, 255)   # light grey, the logo's mesh shade
MESH_LINE = (60, 66, 78, 255)
TEAL_FILL = (24, 150, 172, 255)    # the logo's teal
TEAL_LINE = (170, 240, 250, 255)
SEAM = (70, 230, 255, 255)
OUTLINE = (40, 44, 54, 255)
S = 1024                           # drawing size before scaling


def draw(detail):
    """detail: 'small' (16 px buttons) or 'full' (32 px and up)."""
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, r = S / 2, S * 0.43
    box = [c - r, c - r, c + r, c + r]
    w = int(S * (0.075 if detail == "small" else 0.035))   # line width (thicker at 16 px, so a line is a whole pixel)
    # right half: smooth surface
    d.pieslice(box, -90, 90, fill=TEAL_FILL)
    # left half: mesh
    d.pieslice(box, 90, 270, fill=MESH_FILL)
    # mesh triangles on the left half: points on a few rings, joined
    rings = 2 if detail == "small" else 5
    pts = []
    for i in range(rings + 1):
        lat = -math.pi / 2 + math.pi * i / rings
        y = c + r * math.sin(lat)
        half = r * math.cos(lat)
        n = 1 if detail == "small" else 2
        row = [(c - half * (k / n), y) for k in range(n + 1)]
        pts.append(row)
    for i in range(rings):
        a, b = pts[i], pts[i + 1]
        for k in range(len(a)):
            d.line([a[k], b[k]], fill=MESH_LINE, width=w)
            if k + 1 < len(b):
                d.line([a[k], b[k + 1]], fill=MESH_LINE, width=w)
        for k in range(len(b) - 1):
            d.line([b[k], b[k + 1]], fill=MESH_LINE, width=w)
    # smooth curves on the right half: meridians as half-ellipses, latitudes as arcs
    merid = (0.55,) if detail == "small" else (0.35, 0.7)
    for f in merid:
        e = [c - r * f, c - r, c + r * f, c + r]
        d.arc(e, -90, 90, fill=TEAL_LINE, width=w)
    lats = (0.0,) if detail == "small" else (-0.5, 0.0, 0.5)
    for s in lats:
        y = c + r * s
        half = r * math.sqrt(1 - s * s)
        e = [c - half, y - half * 0.18, c + half, y + half * 0.18]
        d.arc(e, -90, 90, fill=TEAL_LINE, width=w)
    # outline and seam
    d.ellipse(box, outline=OUTLINE, width=int(w * 1.1))
    d.line([(c, c - r * 1.08), (c, c + r * 1.08)], fill=SEAM, width=int(w * 1.4))
    return im


def save(out_dir):
    for name, px, detail in (("16x16.png", 16, "small"), ("16x16@2x.png", 32, "small"),
                             ("32x32.png", 32, "full"), ("32x32@2x.png", 64, "full")):
        im = draw(detail).resize((px, px), Image.LANCZOS)
        if px <= 32:
            im = im.filter(ImageFilter.UnsharpMask(radius=0.6, percent=80, threshold=1))
        im.save(f"{out_dir}/{name}")


if __name__ == "__main__":
    save(sys.argv[1])
