# Modified 2026-12-25 (DESIGN_FLAT_FACETS, off by default: the same output): flats() can tell a small
# flat face from a strip of a curve by the engine's own test (fidelity.designed_flats) in place of its number of triangles.
# Modified 2026-12-15 (the scan line): mesh() applies the engine's own "never a scan" test
# (fidelity.flats_rule_out_scan) where the scan signs fire, so the reader's mesh field and the Segmenter draw one line.
# identify/cues.py: three readers taken into the engine
#  as report-only readers on 2026-12-13. Changes from the probes: they read one
# body (corners and triangles in file order) instead of a file; the flat grouping runs on scipy's connected components
# instead of a Python union-find (the probe skipped files over 3,000,000 triangles for its cost); the mesh kind is MMM's
# fidelity.mesh_kind on its three cheap measurements. Nothing in the engine routes on them.
"""Cheap readings of one body that need no surface fitting.

topology(V, F): corner valence shares, edge-length spread, near-equilateral and right-angled shares, corners with two or
  more coordinates on values many corners share ("popular": a CAD export repeats a corner's coordinate across the
  triangles of a face, and a lattice puts corners on common planes), split near-square quads, and the shared-edge order
  (consecutive triangles in the file sharing an edge: an exporter writes face by face, a remesher does not).
layout(c, remesh_grid): the kind of layout, from those cues and the grid reader's regular remesh grid:
  G regular remesh grid, Q quads, U uniform triangles out of face order, E exporter layout, "-" under MIN_TRIS.
flats(V, F): flat faces (neighbours whose normals agree within FLAT_DEG), their share of the area, and the content line.
mesh(V, F): MMM's mesh kind (clean, coarse, scan) from its chord deflection, noise and thin share at the CAD tolerance."""
import math
import os

import numpy as np

POPULAR = 4          # a coordinate value shared by at least this many corners is "popular" (a choice)
EQUI_DEG = 10.0      # every angle within this of 60 degrees: near-equilateral (a choice)
RIGHT_DEG = 2.0      # an angle within this of 90 degrees: right-angled (a choice)
QUAD_COS = 0.9999    # neighbours whose normals' cosine is over this are coplanar, for a split quad (a choice)
QUAD_RATIO = 1.25    # the outer four sides of a split near-square quad lie within this ratio (a choice)
MIN_TRIS = 200       # triangles under which the layout is not read
EVEN = 0.6           # edge-length spread (std / mean) under which the edges are even: library 0 of 520 exporter files
                     # with order < 0.3 under it (a measured gap for the order; the spread value is a choice)
SPLIT = 0.3          # share of triangles pairing into split quads (a choice)
ORDER = 0.3          # shared-edge order over which triangles were written face by face: exporters 0.4-0.97, remeshers
                     # 0.28 at most (a measured gap)
VAL_HALF = 0.3       # valence 4 and 8+ both over this: the quad-centre split (a choice)
FLAT_DEG = 0.05      # degrees: neighbours whose normals agree within this lie on one flat (the front end's facet join)
FLAT_MIN = 4         # triangles at least in a flat face (the census' facet size)...
FLAT_EDGE_DEG = 30.0 # ... or fewer, when every edge round it bends more than this (a cube's faces; a choice: the crease)
MIXED = (0.3, 0.7)   # flat share between these: mixed (a choice)


def _edges(F):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    Es = np.sort(E, 1)
    u, ui = np.unique(Es, axis=0, return_inverse=True)
    return u, ui.ravel()


def _pairs(ui, nf):
    """Triangle pairs across an edge used exactly twice (i, j) and the edge index."""
    tid = np.tile(np.arange(nf), 3)
    o = np.argsort(ui, kind="stable")
    us, ts = ui[o], tid[o]
    same = us[1:] == us[:-1]
    return ts[:-1][same], ts[1:][same], us[:-1][same]


def topology(V, F):
    V = np.asarray(V, float)
    F = np.asarray(F)
    out = {"triangles": int(len(F)), "corners": int(len(V))}
    if len(F) == 0:
        return out
    u, ui = _edges(F)
    val = np.bincount(u.ravel(), minlength=len(V))
    for k, sel in (("v4", val == 4), ("v5", val == 5), ("v6", val == 6), ("v7", val == 7), ("v8plus", val >= 8),
                   ("v3minus", val <= 3)):
        out[k] = float(sel.mean())
    P = V[F]
    e = np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 1], P[:, 0] - P[:, 2]], 1)
    L = np.linalg.norm(e, axis=2)
    out["edge_cv"] = float(L.std() / L.mean()) if L.mean() > 0 else None

    def ang(a, b):
        return np.degrees(np.arccos(np.clip((a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-300),
                                            -1, 1)))
    A = np.stack([ang(e[:, 0], -e[:, 2]), ang(e[:, 1], -e[:, 0]), ang(e[:, 2], -e[:, 1])], 1)
    out["equilateral"] = float((np.abs(A - 60) < EQUI_DEG).all(1).mean())
    out["right_angle"] = float((np.abs(A - 90) < RIGHT_DEG).any(1).mean())
    pop = np.zeros(len(V), int)
    for ax in range(3):
        _, iv, c = np.unique(V[:, ax], return_inverse=True, return_counts=True)
        pop += (c[iv.ravel()] >= POPULAR)
    out["two_popular_coords"] = float((pop >= 2).mean())
    out["three_popular_coords"] = float((pop >= 3).mean())
    n = np.cross(e[:, 0], -e[:, 2])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-300)[:, None]
    i, j, ek = _pairs(ui, len(F))
    shared = u[ek]
    cop = (n[i] * n[j]).sum(1) > QUAD_COS
    sl = np.linalg.norm(V[shared[:, 0]] - V[shared[:, 1]], axis=1)
    longest = (sl >= L[i].max(1) - 1e-12) & (sl >= L[j].max(1) - 1e-12)
    outer = np.concatenate([L[i], L[j]], 1)
    outer = np.where(np.isclose(outer, sl[:, None]), np.nan, outer)
    outer = np.where(np.isnan(outer).all(1, keepdims=True), 1.0, outer)   # (a pair whose sides all equal the shared edge)
    ratio = np.nanmax(outer, 1) / np.maximum(np.nanmin(outer, 1), 1e-300)
    q = cop & longest & (ratio < QUAD_RATIO)
    out["split_quad_pairs"] = float(2 * q.sum() / len(F))
    a, b = F[:-1], F[1:]
    out["order_shared_edge"] = float(((a[:, :, None] == b[:, None, :]).any(2).sum(1) >= 2).mean()) if len(F) > 1 else None
    return out


LAYOUTS = {"G": "regular remesh grid", "Q": "quads", "U": "uniform triangles", "E": "exporter layout",
           "-": f"under {MIN_TRIS} triangles"}


def layout(c, remesh_grid):
    """(letter, why): the layout reading. remesh_grid: the grid reader's remesh type for the body, or None."""
    if c.get("triangles", 0) < MIN_TRIS:
        return "-", f"{c.get('triangles', 0)} triangles"
    if remesh_grid not in (None, "none", "undecided"):
        return "G", f"the grid reader's {remesh_grid}"
    cv, order = c.get("edge_cv"), c.get("order_shared_edge")
    even = cv is not None and cv < EVEN
    if c["v4"] >= VAL_HALF and c["v8plus"] >= VAL_HALF:
        return "Q", f"valence 4 {c['v4']:.2f} and 8+ {c['v8plus']:.2f} (the quad-centre split)"
    if even and order is not None and order < ORDER:
        if c["split_quad_pairs"] >= SPLIT:
            return "Q", f"even edges (spread {cv:.2f}), order {order:.2f}, split quads {c['split_quad_pairs']:.2f}"
        return "U", f"even edges (spread {cv:.2f}), shared-edge order {order:.2f}"
    return "E", (f"shared-edge order {order:.2f}" if order is not None else "one triangle") + \
        (f", edge spread {cv:.2f}" if cv is not None else "")


def flats(V, F):
    """Flat faces: triangles joined across edges where their normals agree within FLAT_DEG; groups of FLAT_MIN or more, or
    bounded by creases. {flat_share (of the area), flats, area}.

    (switch "DESIGN_FLAT_FACETS", off by default) The number of triangles says little: a wall between two fillets has two,
    and its bend into the fillet is no crease, so it was left out (10% of the area of the 144 reference parts, on
    average). With the switch a group of two triangles or more is flat unless it is one facet of a curve by
    fidelity.designed_flats, asked without a floor on size; a lone triangle still needs creases all round.
    On 388 files with a known flat share the word is wrong on 11 where it was wrong on 71.
    Known miss: the strips of a short coarse cylinder, about as tall as wide, bend along less than half their outline and
    count as flat."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V = np.asarray(V, float)
    F = np.asarray(F)
    if len(F) == 0:
        return {"flat_share": None, "flats": 0, "area": 0.0}
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    A = np.linalg.norm(N, axis=1)
    ok = A > 0
    N[ok] /= A[ok, None]
    _, ui = _edges(F)
    i, j, _ = _pairs(ui, len(F))
    keep = ok[i] & ok[j] & (np.einsum("ij,ij->i", N[i], N[j]) > math.cos(math.radians(FLAT_DEG)))
    g = coo_matrix((np.ones(int(keep.sum())), (i[keep], j[keep])), shape=(len(F), len(F)))
    ng, lab = connected_components(g, directed=False)
    cnt = np.bincount(lab)
    # a small group is a flat face when it is bounded by creases (a 2-triangle face of a box), not a strip of a curve
    cross = lab[i] != lab[j]
    cosb = np.einsum("ij,ij->i", N[i[cross]], N[j[cross]])
    soft = np.zeros(ng, bool)
    soft_edge = ok[i[cross]] & ok[j[cross]] & (cosb > math.cos(math.radians(FLAT_EDGE_DEG)))
    soft[lab[i[cross]][soft_edge]] = True
    soft[lab[j[cross]][soft_edge]] = True
    flat_group = (cnt >= FLAT_MIN) | ~soft
    if os.environ.get("DESIGN_FLAT_FACETS") == "1":
        from mmm.fidelity import designed_flats
        flat_group = np.where(cnt >= 2, designed_flats(V, F, N, A / 2, lab, ng, least=(0.0, 0.0)), ~soft)
    big = flat_group[lab] & ok
    tot = float(A.sum())
    return {"flat_share": float(A[big].sum() / tot) if tot > 0 else None, "flats": int(flat_group.sum()),
            "area": tot / 2}


def content(share):
    """The content line from the flat share (shares of area). Organic is not read: it needs recognition."""
    if share is None:
        return "undecided", "no area"
    if share > MIXED[1]:
        return "mostly flat", f"flat {share:.2f} of the area"
    if share < MIXED[0]:
        return "mostly curved", f"flat {share:.2f} of the area (organic or CAD curves: not told apart without recognition)"
    return "mixed", f"flat {share:.2f} of the area"


def mesh(V, F):
    """MMM's mesh kind (clean, coarse, scan) at the CAD tolerance for the body's size, with its three measurements."""
    from types import SimpleNamespace

    from mmm import fidelity
    from mmm.pipeline import auto_tolerance
    V = np.asarray(V, float)
    F = np.asarray(F)
    if len(F) < 4:
        return {"kind": "undecided", "why": "under 4 triangles"}
    diag = float(np.linalg.norm(V.max(0) - V.min(0)))
    tol = auto_tolerance(diag, "cad", 0.7)
    defl = float(fidelity.mesh_deflection(V, F)[0])
    noise = float(fidelity.mesh_noise(V, F))
    thin = float(fidelity.thin_share(V, F, noise))
    M = SimpleNamespace(noise=noise, thin=thin, deflection=defl)
    flat = None
    if fidelity.scan_signs(M, tol):
        # (the rule, as the engine's Segmenter measures it: a mesh mostly of exactly flat facets is never a scan)
        from mmm.meshio import EdgeTopology, face_normals_areas
        fn, fa = face_normals_areas(V, F)
        M.flats_rule_out_scan, flat = fidelity.flats_rule_out_scan(V, F, EdgeTopology(V, F), fn, fa, tol, diag)
    kind = fidelity.mesh_kind(M, tol)
    return {"kind": kind, "tolerance": tol, "deflection": defl, "noise": noise, "thin": thin, "flat_share": flat}
