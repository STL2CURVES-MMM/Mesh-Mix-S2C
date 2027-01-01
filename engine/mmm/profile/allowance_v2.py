# Engine copy (2026-12-23 22:14) of
# allowance_v2.py, sha256 22a149bc321e79a75b90020135e8a25f6ca4bd8cf722953b059b5957a38870f8.
# Every line below this header is that file, unchanged (it imports nothing of the engine).
# (its comments are shortened in this repository, so the sum no longer fits the text)
# (end of the engine copy's header)
"""not engine work (2026-12-23 20:1x; FF 19:38): each chord's sag allowance by the KIND of
chord. section_v1.allowance (v1) gave every chord the rule read from the file's circle arcs; on ring_cut a turned face's
profile chord (3.81 long, true sag 0.0897) lay 3.8 times past it. Measured on knownff's 20 OCC BRepMesh meshes (one stated rule:
deflection d 0.1, angle a 0.1 rad; results in
step0/kinds), each chord's true sag against the design's edge or face:

  edge  a chord along a designed LINE or CIRCLE edge; an extruded wall's section chords are these (the wall's corners are its
        caps' edge corners): min(dhi, L tan(ahi / 4) / 2), the rule as the circle arcs show it (= v1). On knownff the circle
        edges sit within it (worst 0.975, turn at most 0.496 a: OCC divides them at half the stated rule, step 0b).
  free  a chord along a designed edge that is NOT a line or circle (a free curve: here the B-spline edges where a torus meets a
        plane): min(2 dhi, L tan(ahi / 2) / 2), the stated rule when the read values are OCC's halves. Of 8,174 edge chords, 62
        (all on B-spline edges, on the two meshes scaled by 0.3) are past the circle rule, worst 1.285; none past this one
        (worst 0.654).
  face  a chord across a face's inside; a turned face's profile chords between its rings are these: 2 dhi, the stated
        deflection, alone. Of 235,034 face chords none is past it (worst 0.9865). The angle does not bound a face chord's sag:
        their normals turn up to twice the stated angle (1.998 a), and the circle of twice the angle, L tan(ahi) / 2 with
        ahi = a / 2, leaves one chord past it (ring_cut, L 0.5448, sag 0.01373: 1.0055 of it with J), whose curvature changes
        along it (1.2% over the circle of its own turn). When the deflection is not read (dhi None) that circle term is the
        only bound there is, with that miss known: allowance(..., "face") then gives it.

dhi, ahi: the reading (rule_v1 / section_v1.read_rule), from circle arcs. The caller adds J, as with v1 (fit_v1 does).
Only OCC BRepMesh is measured. For other writers the free and face kinds are unmeasured: the edge kind is the reading itself.
Usage: from allowance_v2 import allowance;  A = allowance(L, dhi, ahi, kind)   (kind "edge", "free" or "face")"""
import numpy as np

VERSION = "allowance_v2 (2026-12-23)"
KINDS = ("edge", "free", "face")


def _rule(L, d, a):
    out = np.full(L.shape, np.inf)
    if d is not None:
        out = np.minimum(out, d)
    if a is not None:
        out = np.minimum(out, L * np.tan(a / 4.0) / 2.0)
    return out


def allowance(L, dhi, ahi, kind="edge"):
    """each chord's sag allowance (without J) under the read rule (dhi, ahi) for chords of this kind; inf where nothing bounds it"""
    L = np.asarray(L, float)
    if kind == "edge":
        return _rule(L, dhi, ahi)
    if kind == "free":
        return _rule(L, None if dhi is None else 2.0 * dhi, None if ahi is None else 2.0 * ahi)
    if kind == "face":
        if dhi is not None:
            return np.full(L.shape, 2.0 * dhi)
        return _rule(L, None, None if ahi is None else 4.0 * ahi)
    raise ValueError(f"allowance_v2: kind '{kind}' is not one of {KINDS}")
