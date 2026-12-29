# Modified 2026-12-27 (with DESIGN_HEADER_NAMES=1, standing on): the header of Autodesk's older kernel
# (STLB ASM) is named, and the headers of Blender, MeshLab and Meshmixer are read as who saved the file last, never as its exporter.
# Modified 2026-12-26 later (the case's record only): the text form of OCCT 7's writer is known
# (writer_evidence); a FreeCAD text export of a cylinder was left undecided.
# Modified 2026-12-26 (with DESIGN_PART_EXACT=1, standing on): read_stl reads a split part's exact copy (mmm/meshio.EXACT_HEAD) as the float32 copy it
# stands in for, so the shape readings stay as they were.
# Modified 2026-12-14: over GEOM_BUDGET triangles the arcs are read on one
# connected patch (257 s on 4.9 M before); mode 'header' reads the writer's traces alone, without the triangles.
# identify/exporter.py: a reader taken into the engine as a
# report-only reader on 2026-12-13. Changes from the probe: the shared-edge
# order cue (a mesher's fill), OCC's unpinned-angle reading kept under the decision line, no filled-mesher reading
# from triangle shape alone under FILLED_MIN triangles, OBJ text and 3MF objects read
# (read_mesh), the writer of an OBJ or 3MF from its own text. Nothing in the engine routes on it.
"""Fingerprint of an STL file: which exporter wrote it and with which settings, read from the one file alone.

The mesher study, 2026-12-05. Why: to run meshing backwards, a reader must first know
which mesher laid the triangles and with what settings, because each mesher's rules (the pages in this folder) say
where its vertices sit and how far its triangles may stand off the true surface. This reader takes one STL file and
nothing else (no label, no file name, no folder) and returns the exporter, its settings where the pages say they are
readable, a confidence and the evidence used.

Evidence, all measured;
 three header strings were first seen in this study's own files and are marked as such:
  W  the writer: binary header text; ASCII solid name, line ends and number format (6 significant digits, %.12e,
     %.16g, 10 digits, fixed 6 decimals, full doubles); float32 or not.
  G  OpenSCAD's 2^-20 grid after CGAL booleans (2021.01, or the 2026 snapshot's CGAL backend).
  A  arcs: chains of mesh edges whose vertices lie on one circle at equal steps (every mesher here puts its vertices
     on the true surface), and their step count against radius and span under each exporter's rule:
       OpenSCAD  n = $fn, or ceil(max(min(360/$fa, 2 pi r/$fs), 5)), full circles only;
       OCC       n = max(ceil(span / min(2 acos(1 - d/2R), A/2)), 3) (d and A halved on edges);
       FreeCAD   the OCC rule with A = min(0.1, 5 d + 0.005), d = 0.1 mm by default (126 steps under r ~ 160 mm);
       Fusion    n = ceil(span / (2 acos(1 - t/r))), t = c x the body's box diagonal, c fixed per preset;
       Onshape   n = ceil(span / 0.05 rad);
       Gmsh      n = max(min, int(L/h + 0.99)) with one size h for every curve (h = diag/10 by default);
       Netgen    n = floor(L/h + 0.5), h = R/curvaturesafety, steps not equal (graded).
  S  structure: vertices inside flat regions and near-equilateral triangles (Gmsh, Netgen place interior nodes; OCC,
     Fusion, OpenSCAD do not), zero-area pole facets (OCC), the unit (Onshape's metres: a part under one unit across).
Every tolerance is a multiple of the file's own rounding (float32's half step at the file's largest coordinate, or the
ASCII format's last printed digit), never a chosen length. The constants below are counts, angles and shares.

  python -I fp_reader.py FILE.stl            prints one JSON reading
  python -I fp_reader.py --jsonl OUT FILES   appends one line per file

Version 2 (2026-12-05, after the blind run of fp_reader_v1.py; every test file had been seen by then, so its scores
are not blind). Two faults the blind run showed, nothing tuned:
  - A binary file whose float32 values are all the images of short decimals was printed as text before (a neutral
    tool re-saved an ASCII file): its rounding is the printed digit, not float32's, so the tolerances follow that digit
    (hidden_print). Version 1 used float32's step and lost the arcs of re-saved 6-digit files.
  - OpenSCAD's ($fa, $fs) reading is now the whole set of settings that give every circle its count (scad_region):
    version 1 assumed $fa set the largest count and ignored the floor of 5, so it missed $fs-bound defaults.
"""
import io
import itertools
import json
import math
import os
import re
import struct
import sys

import numpy as np

# ------------------------------------------------------------------ constants (no lengths: counts, angles, shares)
TOL_PRED = 20.0        # roundings: a chain vertex may sit this far from the equal-step point predicted from the last three
TOL_FIT = 8.0          # roundings: a chain vertex may sit this far from the circle (or line) fitted to the whole chain
TOL_FLAT = 8.0         # roundings: a neighbour this close to a vertex's plane counts as in that plane
MIN_ARC_SEGMENTS = 4   # an arc chain with fewer steps is not used: too few to tell a rule from chance
MAX_STEP = math.radians(75.0)    # a turn per step above this is not a sampled arc (under 5 steps per turn, as a square)
OUTLIER_SHARE = 0.1    # share of arcs a rule may leave unexplained (measured: 2 of 41 arcs off the rule)
GMSH_OUTLIER_SHARE = 0.2  # Gmsh's curves: its node filter and point sizes move a few tiny curves off the one size
                          # (set after the development pass: 2 of 15 chains on a 0.02 chamfer's ends)
CREASE_DEG = 60.0      # degrees: an edge whose two triangles turn more than this is a sharp model edge
EQUI_MIN_ANGLE = 30.0  # degrees: a triangle whose smallest angle reaches this counts as near-equilateral

# ------------------------------------------------------------------ the exporters' rules (from the pages)
ONSHAPE_STEP = 0.05                       # rad, measured
FUSION_C = {"low": (3.965e-4, 4.02e-4), "medium": (1.578e-4, 1.597e-4), "high": (4.993e-5, 5.046e-5)}  # measured
FREECAD_DEFAULT_DEV = 0.1                 # mm, measured
OCC_DEFAULT_ANGLE = 0.5                   # rad, measured
GMSH_DEFAULT_H = 0.1                      # x the OCC box diagonal, measured
NETGEN_DEFAULT_CS = 2.0                   # curvaturesafety, measured
SCAD_DEFAULT = dict(fn=0.0, fa=12.0, fs=2.0)  # measured

GEOM_BUDGET = 1_000_000   # triangles: over this, the arcs, lines, crease circles and shapes are read on one connected patch
#                           of this many (a cost bound, as grid.TRI_BUDGET: the chain search took 257 s on 4.9 M triangles)
ORDER_MESHER = 0.15     # shared-edge order (share of consecutive triangles sharing an edge) under which a mesher that fills
                        # faces wrote the file: 258 of 357 Gmsh files under it, 0 of 520 from six other exporters;
                        # STL and OBJ only: a 3MF is often saved again by a slicer, which writes its own order
FILLED_MIN = 200       # triangles: under this, near-equilateral triangles alone don't say a mesher filled the faces (a
                       # 12-triangle cube's are all right isosceles and read Netgen; 2026-12-13, a choice: the layout's floor)
OCC_UNPINNED = 0.45     # confidence of OCC's rule when no arc pins its angle from above: under 0.5, so it reads undecided
                        # (it was 0.5: the reader's fallback, wrong on 33 blind files of other exporters)
LABELS = ["OpenSCAD 2021.01", "OpenSCAD 2026 snapshot", "OpenCascade StlAPI", "FreeCAD Mesh.export", "Gmsh",
          "Netgen", "Fusion", "Onshape"]


# ================================================================== reading the file
class Printed:
    """The numbers of a text file as their writer printed them, in order: kept as the bytes they are, handed out one by one as text. A list of them held 700 bytes a triangle for as long as the
    file was being converted, and the lines they were cut from took the reading of a million triangles to 3 GB."""
    PIECE = 1 << 20

    def __init__(self):
        self._bytes, self._n = bytearray(), 0

    def add(self, words):
        self._n += len(words)
        for w in words:
            self._bytes += w
            self._bytes += b" "

    def __len__(self):
        return self._n

    def __iter__(self):
        at = 0
        while at < len(self._bytes):
            end = self._bytes.find(b" ", at + self.PIECE)
            end = len(self._bytes) if end < 0 else end
            yield from self._bytes[at:end].decode("latin-1").split()
            at = end


def read_stl(path):
    """Parse an STL file, keeping what the writer left: header bytes, ASCII layout and the printed number strings."""
    with open(path, "rb") as fh:
        raw = fh.read()
    out = {"bytes": len(raw)}
    from mmm import meshio
    copy = meshio._exact(raw)
    if copy is not None:        # (a split part's exact copy: read as the float32 copy it stands in for, so the shape readings stay)
        t = copy.astype(np.float32)
        out.update(binary=True, header=raw[:80], tris=t.astype(np.float64), tris32=t, normals=np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]).astype(np.float64),
                   attr=np.zeros(len(t), "<u2"), tokens=None)
        return out
    if len(raw) >= 84:
        cnt = struct.unpack("<I", raw[80:84])[0]
        if 84 + 50 * cnt == len(raw):
            rec = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                                offset=84, count=cnt)
            out.update(binary=True, header=raw[:80], tris=rec["v"].astype(np.float64), tris32=rec["v"].copy(),
                       normals=rec["n"].astype(np.float64), attr=rec["a"].copy(), tokens=None)
            return out
    first = raw.split(b"\n", 1)[0].decode("latin-1").rstrip("\r")
    toks, ntoks = Printed(), Printed()
    indents = {}
    for ln in io.BytesIO(raw):
        s = ln.strip()
        if s.startswith(b"vertex"):
            toks.add(s.split()[1:4])
            indents.setdefault("vertex", len(ln) - len(ln.lstrip(b" ")))
        elif s.startswith(b"facet"):
            ntoks.add(s.split()[2:5])
            indents.setdefault("facet", len(ln) - len(ln.lstrip(b" ")))
    vals = np.fromiter(map(float, toks), np.float64, len(toks)).reshape(-1, 3, 3)
    out.update(binary=False, header=None, first_line=first, crlf=b"\r\n" in raw[:4000], tokens=toks,
               normal_tokens=ntoks, indents=indents, tris=vals, tris32=None, normals=None, attr=None)
    return out


# ================================================================== W: the writer
E12 = re.compile(r"^[-+]?\d\.\d{12}e[-+]\d{2,3}$")
E6 = re.compile(r"^[-+]?\d\.\d{6}e[-+]\d{2,3}$")
FIX6 = re.compile(r"^[-+]?\d+\.\d{6}$")


def _sig(tok):
    """Significant digits a %g-style writer printed (leading and trailing zeros do not count)."""
    t = tok.lstrip("+-").lower()
    mant = t.split("e")[0].replace(".", "").lstrip("0").rstrip("0")
    return len(mant)


def number_format(tokens):
    """Name the printf/stream format of the ASCII numbers, from the strings themselves.

    A writer with precision p prints almost every non-round value with exactly p digits, so the largest digit count seen
    many times is the precision. 17 digits only come from printing doubles in full; %.16g shows itself by 16-digit
    strings that are not the shortest round-trip form of their value.
    """
    if not tokens:
        return {"format": None}
    n = len(tokens)
    if all(E12.match(t) for t in tokens):
        return {"format": "%.12e", "tokens": n}
    if all(FIX6.match(t) for t in tokens):
        return {"format": "fixed 6 decimals", "tokens": n}
    sig = np.array([_sig(t) for t in tokens])
    mx = int(sig.max())
    at = int((sig == mx).sum())
    res = {"tokens": n, "max_digits": mx, "at_max": at}
    if at < 10:
        res["format"] = f"at least {mx} digits (values too round to show the precision)"
        return res
    if mx >= 17:
        rt = sum(1 for t in tokens if _sig(repr(float(t))) == _sig(t))
        res.update(format="full double (shortest round-trip)" if rt >= 0.99 * n else f"%.{mx}g", roundtrip=rt)
    elif mx == 16:
        not_short = sum(1 for t, s in zip(tokens, sig) if s == 16 and _sig(repr(float(t))) < 16)
        res.update(format="%.16g" if not_short else "16 digits, all shortest round-trip (%.16g or full doubles)",
                   not_shortest=not_short)
    else:
        res["format"] = f"%.{mx}g"
    return res


def print_rounding(fmt, mag):
    """Half the last printed digit at magnitude mag, for the format found."""
    f = fmt.get("format") or ""
    e10 = math.floor(math.log10(mag)) if mag > 0 else 0
    if f == "%.12e":
        return 0.5 * 10.0 ** (e10 - 12)
    if f == "fixed 6 decimals":
        return 5e-7
    if f.startswith("full double") or f.startswith("16 digits"):
        return mag * 2.0 ** -52
    m = re.match(r"%\.(\d+)g", f)
    if m:
        return 0.5 * 10.0 ** (e10 - int(m.group(1)) + 1)
    return 0.5 * 10.0 ** (e10 - int(fmt.get("max_digits", 6)) + 1)


def f32_half_step(mag):
    return 2.0 ** (math.floor(math.log2(mag)) - 24) if mag > 0 else 2.0 ** -149


HIDDEN_SAMPLE = 20000   # distinct values tested for a hidden printed format (a count; more only costs time)
HIDDEN_CHANCE = 1e-6    # a hidden format is taken when float32 values from doubles would all pass its test by chance
                        # less often than this (the same kind of chance limit as the 2^-20 grid test)


def hidden_print(tris):
    """Whether float32 values are the images of 6-digit decimals: a text file re-saved as binary keeps its printed
    rounding inside float32, and the arcs must then be read at that rounding, not at float32's.

    Six is printf's and iostream's default precision, which the ASCII writers on the pages use (%.6g: OpenSCAD 2021.01;
    6 fixed decimals). The test: every value comes back unchanged from printing at 6 significant digits (or 6 decimals)
    and reading as float32. A value that already passes at 5 digits says nothing; each value that needs the 6th digit
    would pass by chance with probability (float32's step there) / (the 6th digit's step there), and the format is
    taken when the product of those chances is under HIDDEN_CHANCE. A binary writer's float32 values from doubles fail
    the test except for round values. (Version 2 first asked for 20 values needing the 6th digit, a count with no
    reason behind it: small symmetric parts have fewer distinct values than that.)"""
    v = np.unique(np.asarray(tris, dtype=np.float32).reshape(-1))
    v = v[np.isfinite(v) & (v != 0)]
    if len(v) == 0:
        return None
    if len(v) > HIDDEN_SAMPLE:
        v = v[:: int(math.ceil(len(v) / HIDDEN_SAMPLE))]
    d = v.astype(np.float64)
    ulp = np.spacing(np.abs(v)).astype(np.float64)
    e10 = np.floor(np.log10(np.abs(d)))
    for kind in ("sig", "fixed"):
        if kind == "sig":
            ok6 = np.array([float(f"{x:.6g}") for x in d], dtype=np.float32) == v
            ok5 = np.array([float(f"{x:.5g}") for x in d], dtype=np.float32) == v
            step = 10.0 ** (e10 - 5)
        else:
            ok6 = np.round(d, 6).astype(np.float32) == v
            ok5 = np.round(d, 5).astype(np.float32) == v
            step = np.full(len(d), 1e-6)
        if not ok6.all():
            continue
        need = ~ok5
        chance = float(np.sum(np.log10(np.minimum(1.0, ulp[need] / step[need])))) if need.any() else 0.0
        if chance <= math.log10(HIDDEN_CHANCE):
            return {"kind": kind, "digits": 6, "values_needing_6th_digit": int(need.sum()),
                    "log10_chance": round(chance, 1)}
    return None


def prints_of_f32(tokens, digits):
    """(DESIGN_NAMES_SURER) Whether these printed numbers are 32-bit numbers in 7 to 9 digits, as slicers write a 3MF: each comes back when its nearest 32-bit number is
    printed again, at 9 digits or in the fewest that tell it. Then half of float32's step is the rounding, not half of the ninth digit: read at that, circles fell apart."""
    if not 7 <= digits <= 9:
        return False
    some = list(dict.fromkeys(itertools.islice(tokens, 0, None, max(1, len(tokens) // HIDDEN_SAMPLE))))
    v = np.array([float(t) for t in some])
    near = v.astype(np.float32)
    return all(float(f"{float(n):.{digits}g}") == x or float(str(n)) == x for n, x in zip(near, v.tolist()))


def hidden_rounding(hp, mag):
    """Half the last hidden printed digit at magnitude mag (never under float32's own half step)."""
    if hp["kind"] == "sig":
        e10 = math.floor(math.log10(mag)) if mag > 0 else 0
        u = 0.5 * 10.0 ** (e10 - hp["digits"] + 1)
    else:
        u = 0.5 * 10.0 ** (-hp["digits"])
    return max(u, f32_half_step(mag))


HEADER_NAMES = os.environ.get("DESIGN_HEADER_NAMES") == "1"
ASM = "Autodesk ASM (Fusion, Inventor or 123D)"     # the kernel signs, not the program: no one of the three may be named
# the headers of programs that edit meshes, as they stand in 10,000 public files; in small letters
SAVERS = ((b"exported from blender", "Blender"), (b"vcg", "MeshLab"), (b"meshmixer-stl", "Meshmixer"))
SURER = os.environ.get("DESIGN_NAMES_SURER") == "1"     # (standing on) a program is named only on signs that others don't leave too: see writer_evidence, grid20,
#                                                         _poles, _squares and geometry_verdict. A name under 0.5 is a guess, and the log says undecided
ODD_SHARE = 0.25        # of the different values on the 2^-20 grid, the least share of odd multiples: a snap leaves 0.43 to 0.62, a part moved from the printer's bed 0.00 to 0.01
SQUARE_SHARE = 0.5      # of the triangles, the share of halves of squares over which a mesh is cut from squares (blocks, a relief's back), not filled with free nodes
GUESS = 0.45            # confidence of a name that others' files bear out as well: under 0.5, so it reads undecided
LINES_MOST = 0.5        # of the corners, the share on lines of equal steps over which they are the lines of a grid laid over the surface, not the model's edges divided: Instant Meshes'
#                         quads have 0.99, real files of Gmsh and Netgen 0.00 to 0.40
CURVES_TELL = 3         # curves that share one of Gmsh's sizes, at least, before the order of the triangles may name Gmsh: a remesher writes in its own order too
POLE_FACETS = 3         # facets of no area at one point, at least, for a pole or an apex: a single one is a sliver that float32 collapsed


def saved_by(st):
    """(DESIGN_HEADER_NAMES) The mesh editor whose header the file carries, or None: it saved the file last, and says nothing of who made the mesh."""
    if not HEADER_NAMES or not (st.get("binary") or SURER) or st.get("container") in ("obj", "3mf"):
        return None
    # (a text file's solid name says it too: 'solid Exported from Blender-2.93.1', 'solid vcg')
    h = st["header"].lower() if st.get("binary") else st.get("first_line", "")[5:].strip().encode("latin-1", "replace").lower()
    return next((name for sign, name in SAVERS if h.startswith(sign)), None)


def writer_evidence(st):
    """What the writer left on the file: (exporter or None, text, strength)."""
    if st.get("container") == "obj":
        c = st.get("comments") or []
        return None, ("OBJ text, comment lines: " + " | ".join(c[:3])) if c else "OBJ text, no comment lines", 0.0
    if st.get("container") == "3mf":
        a = st.get("application")
        return None, f"3MF, application {a!r}" if a else "3MF, no application named", 0.0
    if st["binary"]:
        h = st["header"]
        if h.startswith(b"STL Exported by Open CASCADE Technology"):
            return "OpenCascade StlAPI", "binary header 'STL Exported by Open CASCADE Technology' (occ_brepmesh.md)", 0.99
        if h.startswith(b"MESH-MESH-"):
            return "FreeCAD Mesh.export", "binary header 'MESH-MESH-...' (freecad.md)", 0.99
        if h.startswith(b"Created by Gmsh"):
            return "Gmsh", "binary header 'Created by Gmsh' (gmsh.md)", 0.99
        if h.startswith(b"OpenSCAD Model"):
            return "OpenSCAD", "binary header 'OpenSCAD Model' (seen in this study's files, not on the page)", 0.97
        if h.startswith(b"STLB ATF"):
            return "Fusion", "binary header 'STLB ATF ...' (seen in all 42 Fusion exports of this study, not on the page)", 0.97
        if HEADER_NAMES and h.startswith(b"STLB ASM"):
            return ASM, "binary header 'STLB ASM ...': Autodesk's kernel, which several of its programs use", 0.97
        by = saved_by(st)
        if by:
            return None, f"binary header of {by}: it saved the file last, which doesn't say who made the mesh", 0.0
        if not any(h):
            return None, "binary header all zero bytes (the 44 Onshape exports have it; so do many other tools)", 0.0
        return None, "binary header text not known: " + h.split(b"\0")[0][:40].decode("latin-1", "replace"), 0.0
    fmt = st["fmt"]
    f = fmt.get("format") or ""
    first = st.get("first_line", "")
    name = first[5:] if first.startswith("solid") else None
    txt = f"ASCII, first line {first!r}, numbers {f}, {'CRLF' if st.get('crlf') else 'LF'} line ends"
    full = f.startswith("full double") or f.startswith("16 digits")
    if name == " OpenSCAD_Model":   # the solid name: seen in this study's files, not on the page
        if f == "%.6g":
            return "OpenSCAD 2021.01", txt + " (OpenSCAD's solid name; 6 significant digits: openscad.md)", 0.97
        if full or f == "%.17g":
            return "OpenSCAD 2026 snapshot", txt + " (OpenSCAD's solid name; doubles in full: openscad.md)", 0.97
        return "OpenSCAD", txt + " (OpenSCAD's solid name; number format unread)", 0.9
    if f == "%.12e":
        return "OpenCascade StlAPI", txt + " (%.12e: occ_brepmesh.md)", 0.98
    ind = st.get("indents") or {}
    if first == "solid " and (ind.get("facet"), ind.get("vertex")) == (1, 5) and all(E6.match(t) for t in st.get("tokens") or ("",)):
        # OCCT 7's RWStl::WriteAscii: "solid \n", then lines of its own spacing with numbers in "% 12e" (V7_6_3 to V7_9_3; 8.0
        # prints %.12e). FreeCAD's Part export and CadQuery write through it, so it names the writer and the kernel, not which
        # of these programs. MeshLab prints the same numbers with other spacing. Among 1,918 text files only the ten made so have it.
        return "OpenCascade StlAPI", txt + " (OCCT 7's own text form; FreeCAD's Part export and CadQuery write through it)", 0.9
    if SURER:
        by = saved_by(st)
        if by:
            return None, txt + f": {by} saved it last, which doesn't say who made the mesh", 0.0
    if f == "fixed 6 decimals" and (not SURER or name == " Mesh"):
        return "FreeCAD Mesh.export", txt + " (fixed 6 decimals: freecad.md)", 0.97
    if name == " Created by Gmsh":
        return "Gmsh", txt + " ('solid Created by Gmsh', %.16g: gmsh.md)", 0.98 if f == "%.16g" else 0.93
    if SURER:
        # (DESIGN_NAMES_SURER) How the numbers are printed names nobody by itself. Of 4,512 text files in Thingi10K 376 have six fixed decimals and none is FreeCAD's by its name (238 say
        # OpenSCAD, most others are Autodesk 123D's); the 46 with 17 digits were written years before the OpenSCAD that prints so; and 9 of 12 with 10 digits aren't Netgen's.
        # Then the triangles are asked.
        boundary = (name or "").startswith(" Boundary_")
        if boundary or f == "%.10g" and name == "" and st.get("crlf"):
            return "Netgen", txt + " (unnamed solid or 'Boundary_n', 10 digits, CRLF: netgen.md)", 0.97 if f == "%.10g" else 0.8
        return None, txt + " (no name of a program, and numbers printed so say nothing by themselves)", 0.0
    if f == "%.16g":
        return "Gmsh", txt + " (%.16g: gmsh.md)", 0.9
    if (name or "").startswith(" Boundary_") or (name == "" and st.get("crlf")) or f == "%.10g":
        p = 0.97 if f == "%.10g" else 0.8
        return "Netgen", txt + " (unnamed solid or 'Boundary_n', 10 digits, CRLF: netgen.md)", p
    if full:
        return "OpenSCAD 2026 snapshot", txt + " (doubles in full: openscad.md, 2026 snapshot)", 0.8
    if f == "%.6g":
        return "OpenSCAD 2021.01", txt + " (6 significant digits: openscad.md; many other writers print 6 too)", 0.7
    return None, txt + " (format not one of the pages')", 0.0


# ================================================================== the mesh
def weld(tris):
    """Merge equal corner points (a written STL keeps no indices; equal coordinates are one vertex)."""
    P = tris.reshape(-1, 3) + 0.0          # +0.0 turns -0 into 0
    # (np.unique(P, axis=0, return_inverse=True), the same rows in the same order: each column's values are numbered, and the three numbers make one key. Sorting whole rows took three times
    # as long)
    n, r = zip(*((len(u), i.reshape(-1)) for u, i in (np.unique(P[:, k], return_inverse=True) for k in range(3))))
    if float(n[0]) * n[1] * n[2] >= 2.0 ** 62:
        V, inv = np.unique(P, axis=0, return_inverse=True)
        return V, inv.reshape(-1, 3)
    _, first, inv = np.unique((r[0].astype(np.int64) * n[1] + r[1]) * n[2] + r[2], return_index=True, return_inverse=True)
    return P[first], inv.reshape(-1, 3)


def edge_table(F, nv):
    """Directed neighbour lists (CSR) and, per undirected edge, the vertices opposite it."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    opp = np.concatenate([F[:, 2], F[:, 0], F[:, 1]])
    lo, hi = np.minimum(E[:, 0], E[:, 1]), np.maximum(E[:, 0], E[:, 1])
    key = lo.astype(np.int64) * nv + hi
    order = np.argsort(key, kind="stable")
    key_s, opp_s = key[order], opp[order]
    # (each edge both ways, once, in order of its two corners: the undirected ones are sorted already)
    u = key_s[np.r_[True, key_s[1:] != key_s[:-1]]] if len(key_s) else key_s
    a, b = np.divmod(u, max(nv, 1))
    D = np.unique(np.concatenate([u, b * nv + a]))
    D = np.column_stack(np.divmod(D, max(nv, 1)))
    start = np.searchsorted(D[:, 0], np.arange(nv + 1))
    return D, start, key_s, opp_s


# ------------------------------------------------------------------ small vector helpers (plain floats: fast in loops)
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    return math.sqrt(_dot(a, a))


def _predict(p0, p1, p2, line_tol):
    """The next point of an equal-step chain: the last step turned as the step before it turned (a circle's chords
    turn by one fixed angle about one axis); straight on when the three points are collinear to rounding."""
    w1, w2 = _sub(p1, p0), _sub(p2, p1)
    cr = _cross(w1, w2)
    s = _norm(cr)
    base = _norm(_add(w1, w2))
    if base == 0 or s / base <= line_tol:
        return _add(p2, w2), True
    k = (cr[0] / s, cr[1] / s, cr[2] / s)
    c = _dot(w1, w2)
    ang = math.atan2(s, c)
    kc = _cross(k, w2)
    ca, sa = math.cos(ang), math.sin(ang)
    return (p2[0] + w2[0] * ca + kc[0] * sa, p2[1] + w2[1] * ca + kc[1] * sa, p2[2] + w2[2] * ca + kc[2] * sa), False


def fit_circle(P):
    """Plane by SVD, then the circle in that plane (algebraic fit refined by Gauss-Newton). Returns centre, normal, R,
    and the worst distance of a point from the circle (in plane and out of it)."""
    c0 = P.mean(axis=0)
    Q = P - c0
    _, _, vt = np.linalg.svd(Q, full_matrices=False)
    n = vt[2]
    ex, ey = vt[0], vt[1]
    x, y = Q @ ex, Q @ ey
    A = np.column_stack([x, y, np.ones_like(x)])
    b = x * x + y * y
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = sol[0] / 2, sol[1] / 2
    R = math.sqrt(max(sol[2] + cx * cx + cy * cy, 0.0))
    for _ in range(3):
        dx, dy = x - cx, y - cy
        rr = np.sqrt(dx * dx + dy * dy)
        rr[rr == 0] = 1e-300
        J = np.column_stack([-dx / rr, -dy / rr, -np.ones_like(rr)])
        r = rr - R
        step, *_ = np.linalg.lstsq(J, -r, rcond=None)
        cx, cy, R = cx + step[0], cy + step[1], R + step[2]
    rr = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    off = np.abs(Q @ n)
    worst = float(np.max(np.sqrt((rr - R) ** 2 + off ** 2)))
    centre = c0 + cx * ex + cy * ey
    return centre, n, float(R), worst


def equal_pairs(src, start, L, tol):
    """Every two neighbours of one corner at equal distance: the places of the first and of the second in the edge list, the second one place after the first, then two, and so on (lists of
    arrays). A corner leaves the round once its list is used up. Over all edges in every round, one corner with 640 neighbours cost 640 passes over the whole mesh: 5 of the 8 seconds a ball of
    202,240 triangles took. The answer is the same."""
    I, J = [], []
    a = np.arange(len(src))
    left = start[src + 1] - a       # places from here to the end of the corner's list
    k = 1
    while True:
        a = a[left[a] > k]
        if not a.size:
            return I, J
        ok = np.abs(L[a] - L[a + k]) <= tol
        if ok.any():
            I.append(a[ok])
            J.append(a[ok] + k)
        k += 1


def find_chains(V, D, start, u):
    """Chains of mesh edges whose vertices step along one circle (or line) by equal steps, each step predicted from the
    three before it within TOL_PRED roundings. Seeds are vertices with two neighbours at equal distance; the shortest
    seeds go first so that a polygon's own sides are found before its diagonals."""
    nv = len(V)
    src, dst = D[:, 0], D[:, 1]
    L = np.linalg.norm(V[dst] - V[src], axis=1)
    I, J = equal_pairs(src, start, L, TOL_PRED * u)
    if not I:
        return []
    I, J = np.concatenate(I), np.concatenate(J)
    A_, B_, C_ = dst[I], src[I], dst[J]
    w1 = V[B_] - V[A_]
    w2 = V[C_] - V[B_]
    cosd = np.einsum("ij,ij->i", w1, w2) / (np.linalg.norm(w1, axis=1) * np.linalg.norm(w2, axis=1))
    keep = cosd >= math.cos(MAX_STEP)
    A_, B_, C_, Ls = A_[keep], B_[keep], C_[keep], L[I][keep]
    order = np.argsort(Ls, kind="stable")
    Vt = [tuple(p) for p in V.tolist()]
    nb_cache = {}

    def nbrs(v):
        r = nb_cache.get(v)
        if r is None:
            r = dst[start[v]:start[v + 1]].tolist()
            nb_cache[v] = r
        return r

    used = set()
    chains = []
    tol = TOL_PRED * u
    line_tol = 2.0 * u
    for o in order.tolist():
        a, b, c = int(A_[o]), int(B_[o]), int(C_[o])
        if (a * nv + b) in used or (b * nv + c) in used:
            continue
        chain = [a, b, c]
        inchain = {a, b, c}
        closed = False
        # forward
        while True:
            pred, _ = _predict(Vt[chain[-3]], Vt[chain[-2]], Vt[chain[-1]], line_tol)
            nxt = None
            for r in nbrs(chain[-1]):
                q = Vt[r]
                d = _norm(_sub(q, pred))
                if d <= tol:
                    if r == chain[0] and len(chain) >= 4:
                        closed = True
                        break
                    if r not in inchain:
                        nxt = r
                        break
            if closed or nxt is None:
                break
            chain.append(nxt)
            inchain.add(nxt)
        if not closed:
            while True:
                pred, _ = _predict(Vt[chain[2]], Vt[chain[1]], Vt[chain[0]], line_tol)
                nxt = None
                for r in nbrs(chain[0]):
                    if r in inchain:
                        continue
                    if _norm(_sub(Vt[r], pred)) <= tol:
                        nxt = r
                        break
                if nxt is None:
                    break
                chain.insert(0, nxt)
                inchain.add(nxt)
        segs = len(chain) if closed else len(chain) - 1
        if segs < 2:
            continue
        for i in range(len(chain) - 1):
            x, y = chain[i], chain[i + 1]
            used.add(x * nv + y)
            used.add(y * nv + x)
        if closed:
            used.add(chain[-1] * nv + chain[0])
            used.add(chain[0] * nv + chain[-1])
        chains.append((chain, closed))
    return chains


def describe_chain(chain, closed, V, u, key_s, opp_s, nv):
    """Fit and describe one chain: a line or a circle, its steps, and whether a flat face lies on one side of it."""
    P = V[chain]
    segs = len(chain) if closed else len(chain) - 1
    Pn = np.vstack([P, P[:1]]) if closed else P
    chords = np.linalg.norm(np.diff(Pn, axis=0), axis=1)
    # line?
    d = P[-1] - P[0]
    dl = np.linalg.norm(d)
    if not closed and dl > 0:
        t = (P - P[0]) @ (d / dl)
        off = np.linalg.norm((P - P[0]) - np.outer(t, d / dl), axis=1)
        if off.max() <= TOL_FIT * u:
            return {"kind": "line", "segments": segs, "length": float(dl), "step": float(chords.mean()),
                    "spread": float((chords.max() - chords.min()) / chords.mean())}
    if len(chain) < 4:
        return None
    centre, n, R, worst = fit_circle(P)
    if worst > TOL_FIT * u or R <= 0:
        return None
    steps = 2.0 * np.arcsin(np.clip(chords / (2.0 * R), 0, 1))
    theta = 2.0 * math.pi if closed else float(steps.sum())
    # a flat face on one side: the vertex opposite a chain edge lies in the circle's plane
    a = np.array(chain[:-1] + ([chain[-1]] if closed else []))
    b = np.array(chain[1:] + ([chain[0]] if closed else []))
    keys = np.minimum(a, b).astype(np.int64) * nv + np.maximum(a, b)
    lo = np.searchsorted(key_s, keys, "left")
    hi = np.searchsorted(key_s, keys, "right")
    flat = 0
    for i in range(len(keys)):
        ops = opp_s[lo[i]:hi[i]]
        if len(ops) and np.any(np.abs((V[ops] - centre) @ n) <= TOL_FLAT * u):
            flat += 1
    # how well the step is known: chord rounding over the chord, and the radius' rounding over the arc's sagitta
    sag = R * (1.0 - math.cos(min(theta, math.pi) / 2.0))
    eps = 4.0 * u / max(chords.min(), 1e-300) + (TOL_FIT * u / sag if sag > 0 else 1.0)
    return {"kind": "arc", "segments": segs, "closed": closed, "R": R, "theta": theta,
            "centre": centre.tolist(), "normal": n.tolist(), "fit": worst / u,
            "step_mean": float(steps.mean()), "spread": float((chords.max() - chords.min()) / chords.mean()),
            "flat_side": flat / len(keys), "eps": min(eps, 0.5), "verts": frozenset(chain)}


def dedupe_arcs(arcs, u):
    """One circle found twice (its sides, and a run of equal diagonals of its flat face at a multiple of the step)
    keeps its finest steps: an arc whose vertices all lie on an arc already kept with a finer step is dropped."""
    out, owner = [], {}
    for a in sorted(arcs, key=lambda x: x["step_mean"]):
        common = None
        for v in a["verts"]:
            ids = owner.get(v, set())
            common = set(ids) if common is None else common & ids
            if not common:
                break
        if common:
            continue
        for v in a["verts"]:
            owner.setdefault(v, set()).add(len(out))
        out.append(a)
    return out


def crease_circles(V, F, u):
    """Circles along sharp model edges, found without assuming equal steps (Netgen's steps are graded): chains of crease
    edges, fitted, with how many of their steps equal the median step to rounding."""
    nv = len(V)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    tri = np.tile(np.arange(len(F)), 3)
    lo, hi = np.minimum(E[:, 0], E[:, 1]), np.maximum(E[:, 0], E[:, 1])
    key = lo.astype(np.int64) * nv + hi
    order = np.argsort(key, kind="stable")
    ks, ts = key[order], tri[order]
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    nl = np.linalg.norm(nrm, axis=1)
    nl[nl == 0] = 1
    nrm = nrm / nl[:, None]
    same = np.flatnonzero((ks[1:] == ks[:-1]))
    # edges used by exactly two triangles
    pair_ok = np.ones(len(same), bool)
    if len(same):
        cnt = np.diff(np.flatnonzero(np.r_[True, ks[1:] != ks[:-1], True]))
        uniq = ks[np.r_[True, ks[1:] != ks[:-1]]]
        two = set(uniq[cnt == 2].tolist())
        pair_ok = np.array([k in two for k in ks[same].tolist()])
    s = same[pair_ok]
    cosang = np.einsum("ij,ij->i", nrm[ts[s]], nrm[ts[s + 1]])
    crease = s[cosang < math.cos(math.radians(CREASE_DEG))]
    ek = ks[crease]
    ea, eb = ek // nv, ek % nv
    adj = {}
    for x, y in zip(ea.tolist(), eb.tolist()):
        adj.setdefault(x, []).append(y)
        adj.setdefault(y, []).append(x)
    seen = set()
    out = []
    for v0, nb in adj.items():
        if len(nb) != 2 or v0 in seen:
            continue
        chain = [v0]
        seen.add(v0)
        closed = False
        for direction in (0, 1):
            prev, cur = v0, nb[direction]
            path = []
            while True:
                if cur == v0:
                    closed = True
                    break
                if cur in seen or len(adj.get(cur, [])) != 2:
                    if len(adj.get(cur, [])) != 2:
                        path.append(cur)
                    break
                seen.add(cur)
                path.append(cur)
                n2 = adj[cur]
                prev, cur = cur, (n2[0] if n2[1] == prev else n2[1])
            if direction == 0:
                chain = chain + path
                if closed:
                    break
            else:
                chain = path[::-1] + chain
        if len(chain) < 6:
            continue
        P = V[chain]
        centre, n, R, worst = fit_circle(P)
        if worst > TOL_FIT * u or R <= 0:
            continue
        Pn = np.vstack([P, P[:1]]) if closed else P
        chords = np.linalg.norm(np.diff(Pn, axis=0), axis=1)
        if np.any(chords > 1.9 * R):
            continue
        st = 2 * np.arcsin(np.clip(chords / (2 * R), 0, 1))
        med = float(np.median(st))
        tol_step = 2 * TOL_PRED * u / R
        out.append({"R": R, "segments": len(chain) if closed else len(chain) - 1, "closed": closed,
                    "theta": 2 * math.pi if closed else float(st.sum()),
                    "spread": float((st.max() - st.min()) / st.mean()),
                    "equal_share": float(np.mean(np.abs(st - med) <= tol_step))})
    return out


def flat_and_shape(V, F, u):
    """Share of vertices whose every triangle lies in one plane (interior nodes of flat faces), and share of
    near-equilateral triangles."""
    nv = len(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    nrm = np.cross(b - a, c - a)
    area = np.linalg.norm(nrm, axis=1)
    good = area > 0
    n_unit = np.zeros_like(nrm)
    n_unit[good] = nrm[good] / area[good, None]
    # each vertex's largest triangle gives its plane
    vt = F.reshape(-1)
    tt = np.repeat(np.arange(len(F)), 3)
    order = np.lexsort((-area[tt], vt))
    first = np.r_[True, vt[order][1:] != vt[order][:-1]]
    ref_tri = np.full(nv, -1)
    ref_tri[vt[order][first]] = tt[order][first]
    ok = ref_tri >= 0
    worst = np.zeros(nv)
    for k in range(3):
        corner = V[F[tt, k]]
        d = np.abs(np.einsum("ij,ij->i", corner - V[vt], n_unit[ref_tri[vt]]))
        np.maximum.at(worst, vt, d)
    # a vertex on an open border is not interior
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    lo, hi = np.minimum(E[:, 0], E[:, 1]), np.maximum(E[:, 0], E[:, 1])
    k_, cnt = np.unique(lo.astype(np.int64) * nv + hi, return_counts=True)
    border = np.zeros(nv, bool)
    bad = k_[cnt != 2]
    border[bad // nv] = True
    border[bad % nv] = True
    flat = ok & (worst <= TOL_FLAT * u) & ~border
    # triangle angles
    la = np.linalg.norm(b - c, axis=1)
    lb = np.linalg.norm(c - a, axis=1)
    lc = np.linalg.norm(a - b, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cA = np.clip((lb ** 2 + lc ** 2 - la ** 2) / (2 * lb * lc), -1, 1)
        cB = np.clip((la ** 2 + lc ** 2 - lb ** 2) / (2 * la * lc), -1, 1)
        cC = np.clip((la ** 2 + lb ** 2 - lc ** 2) / (2 * la * lb), -1, 1)
    mn = np.degrees(np.arccos(np.nanmax(np.column_stack([cA, cB, cC]), axis=1)))
    equi = float(np.nanmean(mn >= EQUI_MIN_ANGLE)) if len(mn) else 0.0
    return float(flat.mean()) if nv else 0.0, equi, int(cnt[cnt != 2].size)


def grid20(vals32):
    """OpenSCAD's CGAL snap: share of coordinates on the 2^-20 grid, against the share expected by chance at each
    coordinate's own float32 step (only coordinates whose float32 step is finer than 2^-20 can tell)."""
    x = np.abs(vals32.astype(np.float64).reshape(-1))
    x = x[(x > 0) & (x < 8.0) & (np.mod(x, 2.0 ** -12) != 0)]   # values on a grid 2^8 coarser are round by design
    if SURER:
        x = np.unique(x)        # (a plain disc 4.7 thick has one such value, on every corner of its top: that was enough to be called OpenSCAD at 0.9)
    if len(x) == 0:
        return {"informative": 0}
    on = np.mod(x, 2.0 ** -20) == 0
    ulp = 2.0 ** (np.floor(np.log2(x)) - 23)
    p = np.minimum(1.0, ulp / 2.0 ** -20)
    out = {"informative": int(len(x)), "on_grid": float(on.mean()), "by_chance": float(p.mean())}
    if SURER:
        # (a part moved in float32 from the printer's bed, 16 units off and more, lies on the grid as well, but only on every second line of it or fewer)
        out["odd"] = float(np.mean(np.mod(x[on], 2.0 ** -19) != 0)) if on.any() else 0.0
    return out


def _snapped(gr):
    """Whether the small coordinates lie on OpenSCAD's 2^-20 grid (grid20's reading)."""
    return (gr.get("informative", 0) >= 20 and gr["on_grid"] >= 0.9 and gr["by_chance"] < 0.6
            and (not SURER or gr["odd"] >= ODD_SHARE))


def _poles(F):
    """(DESIGN_NAMES_SURER) The facets of no area that stand at a pole or an apex: at least POLE_FACETS of them share the corner they hold twice."""
    twice = np.concatenate([F[F[:, i] == F[:, j]][:, i] for i, j in ((0, 1), (1, 2), (0, 2))])
    n = np.unique(twice, return_counts=True)[1] if len(twice) else np.zeros(0, int)
    return int(n[n >= POLE_FACETS].sum())


def _squares(V, F, u):
    """(DESIGN_NAMES_SURER) The share of triangles that are halves of squares: two equal sides at a right angle, to the file's rounding."""
    if not len(F):
        return 0.0
    P = V[F]
    a = np.sort(np.linalg.norm(P - np.roll(P, 1, axis=1), axis=2), axis=1)
    return float(np.mean((a[:, 0] > 0) & (a[:, 1] - a[:, 0] <= 4 * u) & (np.abs(a[:, 2] - np.sqrt(2.0) * a[:, 0]) <= 6 * u)))


# ================================================================== A: the arc rules
def _intervals(arcs, floor_n=None):
    """Each arc's interval for the exporter's step s: n = ceil(span / s) gives s in [span/n, span/(n-1)), widened by
    the arc's own measurement uncertainty."""
    out = []
    for a in arcs:
        n, th, e = a["segments"], a["theta"], a["eps"]
        lo = th / n * (1 - e)
        hi = (th / (n - 1) * (1 + e)) if n > 1 and (floor_n is None or n > floor_n) else math.inf
        out.append((lo, hi))
    return out


def _best_point(intervals):
    """The value covered by the most intervals (half-open), and how many cover it."""
    ev = []
    for lo, hi in intervals:
        ev.append((lo, 1))
        ev.append((hi, -1))
    ev.sort(key=lambda t: (t[0], t[1]))
    best, cur, bx = 0, 0, None
    for i, (x, d) in enumerate(ev):
        cur += d
        if d == 1 and cur > best:
            best = cur
            nxt = ev[i + 1][0] if i + 1 < len(ev) else x
            bx = (x, nxt)
    return best, bx


def rule_onshape(arcs):
    iv = _intervals(arcs)
    ok = sum(1 for lo, hi in iv if lo <= ONSHAPE_STEP < hi)
    return {"consistent": ok, "of": len(arcs)}


def rule_chord(arcs, diag):
    """Fusion: one chord height t for every arc, t = c x diag. From s = 2 acos(1 - t/R)."""
    tv = [(a["R"] * (1 - math.cos(lo / 2)), a["R"] * (1 - math.cos(min(hi, math.pi) / 2)) if hi < math.inf else math.inf)
          for a, (lo, hi) in zip(arcs, _intervals(arcs))]
    ok, rng = _best_point(tv)
    res = {"consistent": ok, "of": len(arcs)}
    if rng:
        lo = max(t[0] for t in tv if t[0] <= rng[0] < t[1])
        hi = min(t[1] for t in tv if t[0] <= rng[0] < t[1])
        res.update(t=[lo, hi], c=[lo / diag, hi / diag])
        res["preset"] = [p for p, (a, b) in FUSION_C.items() if lo / diag <= b and hi / diag >= a]
        # Fusion's own body box can be looser than the mesh's (control nets): then c reads high, never low.
        below = [(p, a) for p, (a, b) in FUSION_C.items() if lo / diag >= a and hi / diag <= 1.5 * b]
        if below and not res["preset"]:
            p, a = max(below, key=lambda t: t[1])
            res["preset_loose"] = p
            res["loose_ratio"] = (lo / diag) / FUSION_C[p][0]
    return res


def rule_occ(arcs):
    """OCC: s = min(2 acos(1 - d/2R), A/2), n = max(ceil(span/s), 3). Per arc: A/2 >= s_lo always, d >= D_lo always,
    and when A/2 >= s_hi the deflection decided, so d < D_hi. Search the (A/2, d) pair that explains the most arcs."""
    iv = _intervals(arcs, floor_n=3)
    Dlo = [2 * a["R"] * (1 - math.cos(lo / 2)) for a, (lo, hi) in zip(arcs, iv)]
    Dhi = [2 * a["R"] * (1 - math.cos(min(hi, math.pi) / 2)) if hi < math.inf else math.inf for a, (lo, hi) in zip(arcs, iv)]
    cands = sorted(set([lo for lo, _ in iv] + [hi for _, hi in iv if hi < math.inf]))
    best = (-1, None)
    for aa in cands:
        allowed = []
        for (lo, hi), dl, dh in zip(iv, Dlo, Dhi):
            if aa < lo * (1 - 1e-12):
                continue
            allowed.append((dl, math.inf) if aa < hi else (dl, dh))
        cnt, rng = _best_point(allowed) if allowed else (0, None)
        if cnt > best[0]:
            best = (cnt, aa)
    cnt, aa = best
    res = {"consistent": max(cnt, 0), "of": len(arcs)}
    if aa is None:
        return res
    # intervals of A/2 and d over which that count holds
    a_ok = []
    for x in cands:
        allowed = [((dl, math.inf) if x < hi else (dl, dh)) for (lo, hi), dl, dh in zip(iv, Dlo, Dhi) if x >= lo * (1 - 1e-12)]
        c, rng = _best_point(allowed) if allowed else (0, None)
        if c == cnt:
            a_ok.append(x)
    a_lo = min(a_ok)
    later = [x for x in cands if x > max(a_ok)]
    a_hi = later[0] if later else math.inf
    allowed = [((dl, math.inf) if aa < hi else (dl, dh)) for (lo, hi), dl, dh in zip(iv, Dlo, Dhi) if aa >= lo * (1 - 1e-12)]
    c, rng = _best_point(allowed)
    covering = [t for t in allowed if t[0] <= rng[0] < t[1]]
    d_lo = max(t[0] for t in covering)
    d_hi = min(t[1] for t in covering)
    res.update(A=[2 * a_lo, 2 * a_hi], d=[d_lo, d_hi])
    return res


def rule_freecad(arcs):
    """FreeCAD's Mesh.export: the OCC rule with A = min(0.1, 5 d + 0.005). One free number, the deviation d: scan it."""
    if not arcs:
        return {"consistent": 0, "of": 0}
    iv = _intervals(arcs, floor_n=3)
    ds = np.geomspace(1e-6, 1e4, 40001)
    A = np.minimum(0.1, 5 * ds + 0.005)
    ok = np.zeros(len(ds), int)
    for a, (lo, hi) in zip(arcs, iv):
        R = a["R"]
        sd = np.where(ds / (2 * R) < 2, 2 * np.arccos(np.clip(1 - ds / (2 * R), -1, 1)), math.pi)
        s = np.minimum(sd, A / 2)
        ok += ((s >= lo) & (s < hi)).astype(int)
    best = int(ok.max())
    sel = ds[ok == best]
    return {"consistent": best, "of": len(arcs), "d": [float(sel.min()), float(sel.max())],
            "default_fits": bool(ok[np.argmin(np.abs(ds - FREECAD_DEFAULT_DEV))] == best)}


def rule_gmsh(arcs, lines):
    """Gmsh: one size h for every curve; segments = max(minimum, int(L/h + 0.99)); lines too (min 1)."""
    tv = []
    for a in arcs:
        S = a["segments"]
        L = a["R"] * a["theta"]
        mn = 7 if a["closed"] else int(0.99 + 6 * a["theta"] / (2 * math.pi))
        hi = L / (S - 0.99) if S > mn and S > 1 else math.inf
        tv.append((L / (S + 0.01) * (1 - a["eps"]), hi * (1 + a["eps"])))
    for ln in lines:
        S, L = ln["segments"], ln["length"]
        tv.append((L / (S + 0.01), L / (S - 0.99) if S > 1 else math.inf))
    if not tv:
        return {"consistent": 0, "of": 0}
    ok, rng = _best_point(tv)
    cov = [t for t in tv if t[0] <= rng[0] < t[1]]
    return {"consistent": ok, "of": len(tv), "h": [max(t[0] for t in cov), min(t[1] for t in cov)]}


def frags(r, fn, fa, fs):
    if fn > 0:
        return int(max(fn, 3))
    return int(math.ceil(max(min(360.0 / fa, r * 2 * math.pi / fs), 5)))


def _scad_boxes(grp, full_radius):
    """The ($fa, $fs) boxes for counts grp {n: largest circle radius with that count} (see scad_region)."""
    big = [(n, R) for n, R in grp.items() if n > 5]
    a0 = float(max([n - 1 for n, _ in big], default=0))
    b0 = max([(n - 1) / R for n, R in big], default=0.0) if full_radius else 0.0
    pts = sorted({a0} | {float(n) for n in grp if n > a0}) + [math.inf]
    boxes = []
    for p, q in zip(pts[:-1], pts[1:]):
        caps = [n / R for n, R in grp.items() if n <= p]
        bhi = min(caps) if caps else math.inf
        if bhi > b0:
            boxes.append({"fa": [360.0 / q if q < math.inf else 0.0, 360.0 / p if p > 0 else math.inf],
                          "fs": [2 * math.pi / bhi if bhi < math.inf else 0.0,
                                 2 * math.pi / b0 if b0 > 0 else math.inf]})
    return boxes


def _in_boxes(boxes, fa, fs):
    return any(b["fa"][0] <= fa < b["fa"][1] and b["fs"][0] <= fs < b["fs"][1] for b in boxes)


def scad_region(rs, ns):
    """Every ($fa, $fs) that gives each full circle its count, exactly, as boxes (version 2).

    n = ceil(max(min(360/$fa, 2 pi R/$fs), 5)), R the primitive's largest radius. With a = 360/$fa and
    b = 2 pi/$fs, a count n > 5 needs a > n - 1, R b > n - 1 and (a <= n or R b <= n); the floor count 5 needs a <= 5
    or R b <= 5. Between consecutive counts the region is one box: $fa binds on the largest count (a in (nmax - 1,
    nmax]), or every count is bound by $fs (a > nmax), or the same at the floor.
    A circle only says R >= its radius r: a sphere's only circles beside a flat face are its two cap rings, far inside
    its radius. So "boxes" uses only what holds for any R >= r (no upper bound on $fs from a count), and
    "boxes_full_radius" adds R = the largest circle with that count, which holds for cylinders, holes and cones.
    Version 1 kept only the first box, ignored the floor and assumed R = r."""
    grp = {}
    for r, n in zip(rs, ns):
        grp[n] = max(grp.get(n, 0.0), r)
    boxes = _scad_boxes(grp, False)
    strict = _scad_boxes(grp, True)
    d = SCAD_DEFAULT
    out = {"boxes": boxes, "boxes_full_radius": strict,
           "defaults_fit": _in_boxes(boxes, d["fa"], d["fs"]),
           "defaults_fit_full_radius": _in_boxes(strict, d["fa"], d["fs"])}
    if len(grp) == 1:
        out["fn_alt"] = next(iter(grp))
    return out


def rule_openscad(arcs):
    """OpenSCAD: full circles only; n = $fn, or ceil(max(min(360/$fa, 2 pi r/$fs), 5)) from the primitive's largest
    radius (a cone's small end and a sphere's caps take the larger radius' n)."""
    full = [a for a in arcs if a["closed"]]
    res = {"full_circles": len(full), "partial_arcs": len(arcs) - len(full)}
    if not full:
        return res
    ns = [a["segments"] for a in full]
    rs = [a["R"] for a in full]
    res["n_by_r"] = sorted({(round(r, 4), n) for r, n in zip(rs, ns)})[:12]
    dflt = sum(1 for r, n in zip(rs, ns) if n == frags(r, **SCAD_DEFAULT))
    loose = sum(1 for r, n in zip(rs, ns) if frags(r, **SCAD_DEFAULT) <= n <= 30)
    res["default_exact"] = dflt
    res["default_loose"] = loose
    res.update(scad_region(rs, ns))
    nmax = max(ns)
    if len(set(ns)) == 1:
        res["reading"] = f"$fn = {nmax}, or $fa in [{360 / nmax:.4g}, {360 / max(nmax - 1, 1):.4g}) with a small $fs"
        res["fn"] = nmax
        res["fa"] = [360 / nmax, 360 / max(nmax - 1, 1)]
    else:
        fa = [360 / nmax, 360 / max(nmax - 1, 1)]
        fsv = [(2 * math.pi * r / n, 2 * math.pi * r / (n - 1)) for r, n in zip(rs, ns) if n < nmax and n > 5]
        rdg = {"fa": fa}
        if fsv:
            c, rng = _best_point(fsv)
            cov = [t for t in fsv if t[0] <= rng[0] < t[1]]
            rdg["fs"] = [max(t[0] for t in cov), min(t[1] for t in cov)]
            rdg["fs_consistent"] = c
            rdg["fs_of"] = len(fsv)
        res.update(rdg)
        res["reading"] = "$fn = 0, " + ", ".join(f"${k} in [{v[0]:.4g}, {v[1]:.4g})" for k, v in rdg.items()
                                                    if k in ("fa", "fs"))
    # version 2: the reading is the whole region (the v1 fa/fs fields above are kept only for comparison)
    def say(bs):
        return " or ".join(f"$fa in [{b['fa'][0]:.4g}, {b['fa'][1]:.4g}) and $fs in [{b['fs'][0]:.4g}, "
                           f"{b['fs'][1]:.4g})" for b in bs)
    fn_txt = f"$fn = {nmax}, or " if len(set(ns)) == 1 else ""
    if res["boxes"]:
        res["reading"] = (fn_txt + (say(res["boxes_full_radius"]) + " if every circle lies at its primitive's full "
                                    "radius (cylinders, holes, cones); for any shape: " if res["boxes_full_radius"]
                                    else "for any shape: ") + say(res["boxes"]))
    else:
        res["reading"] = fn_txt + "no $fa/$fs gives these counts" if fn_txt else "no setting gives these counts"
    if res["defaults_fit"]:
        res["reading"] += "; the defaults ($fa 12, $fs 2) fit"
    return res


def rule_netgen(circles):
    """Netgen: an arc sized by its curvature (h = R/cs) gets floor(span x cs + 0.5) segments, so
    cs in [(S - 0.5)/span, (S + 0.5)/span); a full circle at the default cs = 2 gets 13."""
    full = [c for c in circles if c["closed"] or c["theta"] >= math.pi / 2]
    if not full:
        return {}
    tv = [((c["segments"] - 0.5) / c["theta"], (c["segments"] + 0.5) / c["theta"]) for c in full]
    ok, rng = _best_point(tv)
    cov = [t for t in tv if t[0] <= rng[0] < t[1]]
    return {"consistent": ok, "of": len(tv), "cs": [max(t[0] for t in cov), min(t[1] for t in cov)]}


# ================================================================== the reading
def fits(r, share=OUTLIER_SHARE):
    return r.get("of", 0) > 0 and r.get("consistent", 0) >= r["of"] - max(0, math.floor(share * r["of"]))


def shared_edge_order(F):
    """Share of consecutive triangles in the file that share an edge (two corners): an exporter writes a face's triangles
    together (0.4-0.97), a mesher that fills faces writes them in its own order (Gmsh 0.04-0.09)."""
    if len(F) < 2:
        return None
    A = np.sort(F, axis=1)
    a, b = A[:-1], A[1:]
    same = (a[:, :, None] == b[:, None, :]).any(axis=2).sum(axis=1)
    return float(np.mean(same >= 2))


def geometry(st):
    """Everything the triangles themselves say, without the writer's traces."""
    tris = st["tris"]
    V, F = weld(tris)
    mag = float(np.abs(V).max()) if len(V) else 1.0
    lo, hi = V.min(axis=0), V.max(axis=0)
    diag = float(np.linalg.norm(hi - lo))
    degen = _poles(F) if SURER else int(np.sum((F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])))
    order = shared_edge_order(F)
    n_all, sampled = len(F), None
    if len(F) > GEOM_BUDGET:
        # (a mesh over the budget: its arcs, lines and shapes on one connected patch; the rules need dozens of arcs, and a
        # patch of a million triangles holds thousands. Sizes, the triangle order and the grids stay the whole file's)
        from .grid import _patch
        idx = _patch(F, GEOM_BUDGET)
        used, inv = np.unique(F[idx], return_inverse=True)
        V, F = V[used], inv.reshape(-1, 3)
        sampled = f"a connected patch of {len(idx)} of {n_all} triangles"
    nv = len(V)
    if st.get("hidden"):
        u = hidden_rounding(st["hidden"], mag)
    elif st["binary"] or st.get("is_f32"):
        u = f32_half_step(mag)
    else:
        u = print_rounding(st["fmt"], mag)
        if st["fmt"].get("format") in ("fixed 6 decimals", "%.6g"):
            u = max(u, f32_half_step(mag))   # both writers print float32 values
    D, start, key_s, opp_s = edge_table(F, nv)
    chains = find_chains(V, D, start, u)
    arcs, lines = [], []
    for ch, closed in chains:
        dsc = describe_chain(ch, closed, V, u, key_s, opp_s, nv)
        if dsc is None:
            continue
        if dsc["kind"] == "line":
            if dsc["segments"] >= 2:
                lines.append(dsc)
        elif dsc["segments"] >= MIN_ARC_SEGMENTS:
            arcs.append(dsc)
    arcs = dedupe_arcs(arcs, u)
    rule_arcs = [a for a in arcs if a["flat_side"] >= 0.8]
    on_arcs = len({v for ch, cl in chains for v in ch}) / max(nv, 1)
    flat, equi, open_edges = flat_and_shape(V, F, u)
    cc = crease_circles(V, F, u)
    g = {"triangles": int(n_all), "sampled": sampled, "vertices": nv, "rounding": u, "diag": diag, "degenerate_facets": degen,
         "open_edges": open_edges, "arcs": len(arcs), "rule_arcs": len(rule_arcs), "lines": len(lines),
         "share_on_chains": on_arcs, "flat_interior_share": flat, "equilateral_share": equi,
         "crease_circles": len(cc), "order_edge": order, "container": st.get("container") or "stl",
         "crease_equal_share": float(np.mean([c["equal_share"] for c in cc])) if cc else None}
    if st["binary"]:
        g["grid20"] = grid20(st["tris32"])
    elif (st["fmt"].get("format") or "").startswith("full double"):
        g["grid20"] = grid20(np.asarray(tris))
    if SURER:
        g["squares"] = _squares(V, F, u)
    g["rules"] = {
        "onshape": rule_onshape(rule_arcs),
        "fusion": rule_chord(rule_arcs, diag) if rule_arcs else {"consistent": 0, "of": 0},
        "occ": rule_occ(rule_arcs) if rule_arcs else {"consistent": 0, "of": 0},
        "freecad": rule_freecad(rule_arcs),
        "gmsh": rule_gmsh(rule_arcs, [ln for ln in lines if ln["segments"] >= 2]),
        "openscad": rule_openscad(rule_arcs),
        "netgen": rule_netgen(cc + [a for a in arcs if a["closed"] or a["segments"] >= MIN_ARC_SEGMENTS]),
        "gmsh_all": rule_gmsh(arcs, [ln for ln in lines if ln["segments"] >= 2]),
    }
    g["arc_sample"] = [{k: (round(v, 6) if isinstance(v, float) else v) for k, v in a.items()
                        if k in ("R", "segments", "closed", "theta", "flat_side")} for a in rule_arcs[:8]]
    for a in arcs:
        a.pop("verts", None)
    return g


def geometry_verdict(g):
    """Name the exporter from the triangles alone. Order: the 2^-20 grid; then meshers that fill flat faces with
    nodes (Gmsh, Netgen); then the boundary-only meshers by their arc rule, preferring the rule with the fewest free
    numbers that explains the arcs (a rule with nothing free that fits is far less likely by chance)."""
    ev = []
    r = g["rules"]
    gr = g.get("grid20") or {}
    if _snapped(gr):
        ev.append(f"{gr['on_grid']:.1%} of {gr['informative']} small coordinates on the 2^-20 grid "
                  f"(chance {gr['by_chance']:.1%}): OpenSCAD's CGAL snap")
        return [("OpenSCAD 2021.01 or 2026 (CGAL backend)", 0.9)], ev
    if g.get("order_edge") is not None and g["order_edge"] < ORDER_MESHER and g["triangles"] >= 50 and \
            g.get("container", "stl") != "3mf":     # (a slicer saving a 3MF reorders triangles: not measured there)
        ev.append(f"shared-edge order {g['order_edge']:.2f}: triangles not written face by face, as a mesher that fills "
                  "faces writes them (Gmsh: 258 of 357 files under 0.15; none of 520 from OCC, FreeCAD, Fusion, Netgen, "
                  "Onshape, OpenSCAD). Remeshers (MeshLab's isotropic remesh) write so too: not measured among exporters")
        gm = r["gmsh_all"]
        sure = not SURER or fits(gm, GMSH_OUTLIER_SHARE) and gm["of"] >= CURVES_TELL and g["share_on_chains"] <= LINES_MOST
        return [("Gmsh", 0.6 if sure else GUESS)], ev
    k = g["rule_arcs"]
    filled = (g["flat_interior_share"] > 0.02 and g["equilateral_share"] > 0.5) or \
        (g["equilateral_share"] >= 0.95 and g["share_on_chains"] <= 0.5 and g["triangles"] >= FILLED_MIN)
    if SURER:
        # (a 20 mm cube is 12 near-equilateral triangles, and blocks and a relief's square back are halves of squares: no mesher's free nodes)
        filled = filled and g["triangles"] >= FILLED_MIN and g["squares"] <= SQUARE_SHARE and g["share_on_chains"] <= LINES_MOST
    if filled:
        ev.append(f"{g['flat_interior_share']:.1%} of vertices inside flat regions, {g['equilateral_share']:.0%} "
                  f"near-equilateral triangles, {g['share_on_chains']:.0%} of vertices on equal-step chains: "
                  "a mesher that fills faces with free nodes (Gmsh, Netgen)")
        gm, ng = r["gmsh_all"], r["netgen"]
        gm_ok = fits(gm, GMSH_OUTLIER_SHARE)
        gm_def = gm_ok and gm["h"][1] >= GMSH_DEFAULT_H * g["diag"] and gm["h"][0] <= GMSH_DEFAULT_H * g["diag"] * 1.1
        ng_ok = fits(ng)
        ng_def = ng_ok and ng["cs"][0] <= NETGEN_DEFAULT_CS < ng["cs"][1]
        if gm_ok:
            ev.append(f"curves fit one Gmsh size h in [{gm['h'][0]:.5g}, {gm['h'][1]:.5g}] ({gm['consistent']} of "
                      f"{gm['of']}), h/diag in [{gm['h'][0] / g['diag']:.4g}, {gm['h'][1] / g['diag']:.4g}]"
                      + (" (Gmsh's default 0.1)" if gm_def else ""))
        elif gm.get("of"):
            ev.append(f"curves do not share one size ({gm['consistent']} of {gm['of']}): Netgen grades its sizes")
        if ng_ok:
            ev.append(f"arcs fit Netgen's curvature count, cs in [{ng['cs'][0]:.4g}, {ng['cs'][1]:.4g})"
                      + (" (Netgen's default 2)" if ng_def else ""))
        if not gm.get("of"):
            ev.append("no curve divided into equal steps: Gmsh divides every curve longer than its size equally; "
                      "Netgen grades")
            return [("Netgen", GUESS if SURER else 0.5), ("Gmsh", 0.3)], ev      # (a remesh of a sculpture is filled so too)
        if gm_def and not ng_def:
            return [("Gmsh", 0.8), ("Netgen", 0.1)], ev
        if ng_def and not gm_def:
            return [("Netgen", 0.75), ("Gmsh", 0.15)], ev
        if gm.get("of") and not gm_ok:
            return [("Netgen", 0.6 if ng_ok or not SURER else GUESS), ("Gmsh", 0.2)], ev
        if gm_ok and not ng_def:
            return [("Gmsh", 0.5 if gm["of"] >= CURVES_TELL or not SURER else GUESS), ("Netgen", 0.4)], ev
        return [("Gmsh", 0.45), ("Netgen", 0.4)], ev
    metres = g["diag"] < 1.0
    if k == 0:
        ev.append("no arc with equal steps on a flat face's border: nothing to read the rule from")
        if g["degenerate_facets"]:
            ev.append(f"{g['degenerate_facets']} zero-area facets with two equal corners: OpenCascade's pole or apex "
                      "facet (Gmsh and Netgen write none; OpenSCAD drops them)")
            return [("OpenCascade StlAPI", 0.4), ("FreeCAD Mesh.export", 0.3)], ev
        if metres:
            ev.append(f"part {g['diag']:.4g} units across: metres, as Onshape writes (weak: a part under 1 mm, or "
                      "another tool writing metres, looks the same)")
            return [("Onshape", 0.3)], ev
        return [("unknown", 0.0)], ev
    cand = []
    on, fu, oc, fc, sc = r["onshape"], r["fusion"], r["occ"], r["freecad"], r["openscad"]
    metres = g["diag"] < 1.0
    if fits(on):
        ev.append(f"{on['consistent']} of {on['of']} arcs in steps of span/ceil(span/0.05 rad) (Onshape's rule; "
                  "also FreeCAD's default under r ~ 160 mm)")
        if metres:
            ev.append(f"part {g['diag']:.4g} units across: metres, as Onshape writes")
            cand += [("Onshape", 0.8), ("FreeCAD Mesh.export", 0.1)]
        else:
            cand += [("FreeCAD Mesh.export", GUESS if SURER else 0.5), ("Onshape", 0.3)]      # (Onshape exports in millimetres too)
        if g["degenerate_facets"]:
            ev.append(f"{g['degenerate_facets']} zero-area facets (OCC's pole/apex facet): favours FreeCAD")
            cand = [(n, p + (0.2 if n.startswith("FreeCAD") else -0.2)) for n, p in cand]
        return sorted(cand, key=lambda t: -t[1]), ev
    if fits(fu) and fu.get("preset"):
        ev.append(f"{fu['consistent']} of {fu['of']} arcs fit one chord height t = c x diagonal, c in "
                  f"[{fu['c'][0]:.4g}, {fu['c'][1]:.4g}]: Fusion's {'/'.join(fu['preset'])} preset")
        cand.append(("Fusion", 0.75 if k >= 3 else 0.55))
    elif fits(fu) and fu.get("preset_loose") and fits(oc) and oc["A"][1] == math.inf:
        ev.append(f"{fu['consistent']} of {fu['of']} arcs fit one chord height, no angle cap; c in "
                  f"[{fu['c'][0]:.4g}, {fu['c'][1]:.4g}] is {fu['loose_ratio']:.3g} x Fusion's "
                  f"{fu['preset_loose']} preset (a body box looser than the mesh's?)")
        cand.append(("Fusion", 0.45))
    if sc.get("full_circles", 0) == k and sc.get("default_exact", 0) == k and k >= 1:
        ev.append(f"all {k} circles closed with OpenSCAD's default counts (n = 30 cap, ceil(pi r) below)")
        cand.append(("OpenSCAD 2021.01 or 2026", 0.7))
    elif sc.get("full_circles", 0) == k and sc.get("default_loose", 0) == k and k >= 1:
        ev.append(f"all {k} circles closed with counts OpenSCAD's defaults give a primitive of this or a larger "
                  "radius (a cone's small end, a sphere's caps)")
        cand.append(("OpenSCAD 2021.01 or 2026", 0.4))
    if fits(fc):
        txt = "FreeCAD's rule (A tied to d) fits " + f"{fc['consistent']} of {fc['of']} arcs, d in [{fc['d'][0]:.4g}, {fc['d'][1]:.4g}]"
        ev.append(txt)
        cand.append(("FreeCAD Mesh.export", 0.45))
    if fits(oc):
        txt = (f"OCC's rule fits {oc['consistent']} of {oc['of']} arcs: A in [{oc['A'][0]:.4g}, {oc['A'][1]:.4g}), "
               f"d in [{oc['d'][0]:.4g}, {oc['d'][1]:.4g})")
        ev.append(txt)
        p = 0.4
        if oc["A"][0] <= OCC_DEFAULT_ANGLE < oc["A"][1] and oc["A"][1] < math.inf:
            p = 0.6
            ev.append("A brackets OCC's default 0.5 rad")
        elif oc["A"][0] <= OCC_DEFAULT_ANGLE < oc["A"][1]:
            p = OCC_UNPINNED
            ev.append("OCC's default A = 0.5 rad is allowed, but no arc pins A from above: the rule alone is not enough")
        if g["degenerate_facets"]:
            p += 0.15
            ev.append(f"{g['degenerate_facets']} zero-area facets (OCC's pole/apex facet)")
        cand.append(("OpenCascade StlAPI", p))
    if sc.get("full_circles", 0) == k and k >= 1 and not any(n.startswith("OpenSCAD") for n, _ in cand):
        ev.append(f"all {k} arcs are full circles ({sc.get('reading', '')}): OpenSCAD possible")
        cand.append(("OpenSCAD 2021.01 or 2026", 0.35))
    if not cand:
        ev.append("no exporter's arc rule explains the arcs")
        return [("unknown", 0.0)], ev
    return sorted(cand, key=lambda t: -t[1]), ev


def read_mesh(tris, container, tokens=None, comments=None, application=None, mode="full"):
    """The reading of an OBJ file or one 3MF object: its triangles (n, 3, 3) in file order, the corner values as written
    (tokens, text) and what the container says of its writer."""
    st = {"bytes": None, "binary": False, "header": None, "first_line": "", "crlf": False, "tokens": tokens,
          "normal_tokens": [], "indents": {}, "tris": np.asarray(tris, np.float64), "tris32": None, "normals": None,
          "attr": None, "container": container, "comments": comments, "application": application}
    return _read_st(st, mode)


def read(path, mode="full"):
    """The reading of one file. mode 'full' uses the writer's traces and the triangles; 'geometry' only the triangles
    (what is left after a neutral tool re-saves the file); 'header' only the writer's traces (the cheap reading)."""
    return _read_st(read_stl(path), mode)


def _read_st(st, mode="full"):
    st["fmt"] = number_format(st["tokens"]) if (not st["binary"] and st["tokens"]) else {"format": "binary float32" if st["binary"] else "unread"}
    if st["binary"] and len(st["tris"]):
        st["hidden"] = hidden_print(st["tris32"])
        if st["hidden"]:
            h = st["hidden"]
            st["fmt"] = {"format": "binary float32 holding " + (f"%.{h['digits']}g" if h["kind"] == "sig" else
                                                                 f"{h['digits']} fixed decimals") + " values"}
    if not st["binary"] and st["fmt"].get("format") not in ("%.12e",) and len(st["tris"]):
        v = st["tris"].reshape(-1)
        st["is_f32"] = bool(np.all(v.astype(np.float32).astype(np.float64) == v)) and \
            (st["fmt"].get("max_digits", 0) or 0) >= 9
        if SURER and not st["is_f32"]:
            st["is_f32"] = prints_of_f32(st["tokens"], st["fmt"].get("max_digits", 0) or 0)
    w_name, w_txt, w_p = writer_evidence(st)
    if mode == "header":
        # (the cheap reading: what the writer left in the file, no triangles read. A file whose header names no writer is
        # undecided here; the triangles' reading is the costly one, asked for only when a cart needs it)
        name = w_name or "undecided"
        if name == "OpenSCAD":
            name = "OpenSCAD 2021.01 or 2026"
        return {"file_bytes": st["bytes"], "binary": st["binary"], "number_format": st["fmt"].get("format"),
                "geometry": None, "geometry_verdict": None, "evidence": ["writer: " + w_txt], "mode": "header",
                "writer": {"exporter": w_name, "text": w_txt, "strength": w_p}, "exporter": name, "saved_by": saved_by(st),
                "confidence": round(min(0.995, w_p), 3) if w_name else 0.0, "settings": None}
    g = geometry(st)
    gv, gev = geometry_verdict(g)
    out = {"file_bytes": st["bytes"], "binary": st["binary"], "number_format": st["fmt"].get("format"),
           "geometry": g, "geometry_verdict": gv, "evidence": []}
    out["writer"] = {"exporter": w_name, "text": w_txt, "strength": w_p}
    out["saved_by"] = saved_by(st)
    if mode == "geometry" or w_name is None:
        out["evidence"].append("writer: " + w_txt)
        out["evidence"] += gev
        name, p = gv[0]
        out["exporter"] = name
        out["confidence"] = round(p, 2)
        out["alternatives"] = gv[1:]
    else:
        out["evidence"].append("writer: " + w_txt)
        name = w_name
        if name == "OpenSCAD":
            gr = g.get("grid20") or {}
            if _snapped(gr):
                name = "OpenSCAD 2021.01 or 2026 (CGAL backend)"
                out["evidence"].append("2^-20 grid: a CGAL boolean (2021.01, or the 2026 snapshot with --backend CGAL)")
            else:
                name = "OpenSCAD 2021.01 or 2026"
                out["evidence"].append("binary float32 in both versions; no 2^-20 grid: the version is not readable")
        agree = any(n.split()[0] == name.split()[0] for n, _ in gv)
        out["evidence"] += ["triangles: " + e for e in gev]
        out["exporter"] = name
        out["confidence"] = round(min(0.995, w_p + (0.0 if agree else -0.05)), 3)
        out["geometry_agrees"] = agree
    out["settings"] = settings_for(out["exporter"], g)
    return out


def settings_for(name, g):
    """The settings reading for the named exporter, where its page says it is readable."""
    r = g["rules"]
    if name.startswith("OpenSCAD"):
        sc = r["openscad"]
        return {"reading": sc.get("reading"), "fn": sc.get("fn"), "fa": sc.get("fa"), "fs": sc.get("fs"),
                "boxes": sc.get("boxes"), "boxes_full_radius": sc.get("boxes_full_radius"),
                "defaults_fit": sc.get("defaults_fit"), "defaults_fit_full_radius": sc.get("defaults_fit_full_radius"),
                "n_by_r": sc.get("n_by_r")}
    if name.startswith("OpenCascade"):
        oc = r["occ"]
        return {"A": oc.get("A"), "d": oc.get("d"), "arcs": f"{oc.get('consistent')} of {oc.get('of')}"}
    if name.startswith("FreeCAD"):
        fc = r["freecad"]
        return {"deviation": fc.get("d"), "default_fits": fc.get("default_fits"),
                "arcs": f"{fc.get('consistent')} of {fc.get('of')}"}
    if name.startswith("Fusion"):
        fu = r["fusion"]
        return {"preset": fu.get("preset") or ([fu["preset_loose"] + " (loose)"] if fu.get("preset_loose") else []),
                "c": fu.get("c"), "t": fu.get("t"), "arcs": f"{fu.get('consistent')} of {fu.get('of')}"}
    if name.startswith("Onshape"):
        on = r["onshape"]
        return {"step_0.05": f"{on.get('consistent')} of {on.get('of')} arcs", "unit": "metres" if g["diag"] < 1 else "mm?"}
    if name.startswith("Gmsh"):
        gm = r["gmsh_all"]
        h = gm.get("h")
        return {"h": h, "h_over_diag": [h[0] / g["diag"], h[1] / g["diag"]] if h else None,
                "curves": f"{gm.get('consistent')} of {gm.get('of')}"}
    if name.startswith("Netgen"):
        ng = r["netgen"]
        return {"curvaturesafety": ng.get("cs"), "circles": f"{ng.get('consistent')} of {ng.get('of')}"}
    return {}


def _clean(o):
    if isinstance(o, float):
        return None if (math.isnan(o)) else (o if math.isfinite(o) else ("inf" if o > 0 else "-inf"))
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return _clean(float(o))
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main(argv):
    if argv and argv[0] == "--jsonl":
        out, mode, files = argv[1], "full", argv[2:]
        if files and files[0].startswith("--mode="):
            mode, files = files[0][7:], files[1:]
        with open(out, "a", encoding="utf-8", newline="\n") as fh:
            for f in files:
                try:
                    rd = read(f, mode)
                except Exception as e:  # not engine work: a reader records a file it could not read
                    rd = {"exporter": "unknown", "confidence": 0.0, "error": repr(e)}
                rd["file"] = f.replace("\\", "/").split("/")[-1]
                rd["mode"] = mode
                fh.write(json.dumps(_clean(rd)) + "\n")
                fh.flush()
        return
    mode = "full"
    if argv and argv[0].startswith("--mode="):
        mode, argv = argv[0][7:], argv[1:]
    print(json.dumps(_clean(read(argv[0], mode)), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
