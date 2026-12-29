# Modified 2026-12-28 (the same answers): the tails of chance come from mmm/tails.py, which doesn't load scipy.stats.
# identify/grid.py: grid.py taken into the engine as a
# report-only reader on 2026-12-13. Changes from the probe: files are
# loaded by identify.verdict (one loader for every reader), so its command line became read_bodies; the engine's imports.
# Nothing in the engine routes on it.
# Modified 2026-12-14: read_bodies takes a 3MF object's placement, and reads
# the design grid (units) on the placed corners too, as "design_placed", beside the reading as written.
"""Read, per mesh file, what GRID it uses. Read-only; one JSON row per file.

    Read through identify.verdict (python -m mms2c.identify FILE).

Three readings, each per body (connected piece; a 3MF's mesh objects first) for the 20 largest bodies, plus a file summary.
Every answer is one of: a type with its parameters and the test's numbers, "none" (the test had enough data and rejected), or
"undecided" (too little data to say). No length is fixed: every tolerance is the file's own resolution r (half the float32
spacing of each value for float32 values, a few double spacings for text values) or a share of the part's size.

(a) Coordinate grid in the numbers (the writer). Three families of grids are scanned from coarse to fine on the distinct
    nonzero |values|: a decimal step 10^-d, N significant digits (step 10^(e-N+1) at each value's decade e), and a power-of-
    two step 2^-k. A value tells for a grid of step g only when 2r < g/2 (it could sit off it, with chance 2r/g < 1/2). A
    grid is accepted when at least MIN_INF values tell, ACCEPT_SHARE of them sit on it within r, and the binomial tail of
    that count against chance is under TAIL. The coarsest accepted grid of each family is its answer; fixed decimals beat a
    power-of-two step, which beats significant digits (a fixed-decimal file is also on the significant-digit grid of its top
    decade). OpenSCAD's CGAL snap is 2^-20. If none holds: float32 values with no grid beyond float32 ("float32 only"), or
    text written to full double precision. Bridged units: the decimal family is scanned on v / 25.4 and v x 25.4 (an inch
    file's decimals carried into mm, or the reverse) when the own reading finds no grid. A grid coarser than DESIGN_SIZE x
    the part's size is the format's only if the corners on curved surfaces tell and sit on it; with no such corners it is
    "undecided: writer or design". The engine's own reading (mmm.precision.read_writer, the print read) is recorded.

(b) Surface grid in the corner layout.
    rings: fp_reader's equal-step chains on one circle (find_chains, describe_chain), grouped by a
      common axis (normals parallel, centres on one line, within RING_TOL roundings). Two or more arcs on one axis are a
      ring family (a hole through a plate gives two); the step counts per full turn and the phase agreement between rings
      are given (phase agreement 1 = the rings' corners on common meridians, a revolve's iso-lines).
    lattice: on curved interior corners (no crease, not on an open edge, some edge bent beyond rounding), each edge is
      continued through its far corner by the neighbour edge most nearly opposite in the tangent plane, when both choose
      each other and the line turns by less than LINE_TURN degrees. Chains of such edges are lines. A structured grid
      (iso-lines of the face's parameters: Parasolid, Fusion, OCC faceting; a revolve's rings and meridians) has long lines
      whose consecutive edges have equal length within a span; an isotropic remesh has short lines with uneven steps and
      near-equilateral triangles. Read: the edge-weighted mean line length, the share of consecutive edge pairs along lines
      within 5% length (even), near 2 (x2 jumps: quadtree or power-of-two refinement) and between 1.3 and 1.7 (mid).
    remesh: near-equilateral share (smallest angle >= EQUI_ANGLE), corners inside flat faces (CAD faceters put none
      there), valence-6 share of inner corners, edge-length spread.
    Big bodies are read on a connected patch; TRI_BUDGET triangles in all per file (said in the row).

(c) Design grid: corners whose coordinates in the file's axes sit on round values. For each of three unit readings (own; /25.4,
    an inch design written in mm; x 25.4, a mm design written in inches) and a ladder of round steps, the distinct coordinate
    values on a step (within half of q = max(2r, the coordinate grid of (a))) are counted against chance q/s. The design step
    is the finest step whose new values (on it and on no coarser step) are beyond chance (tail < DESIGN_TAIL, at least 3).
    Another reading counts only values that are round in no own step down to OWN_ROUND_MIN. Bridged: values round in another
    reading at a step of at least BRIDGE_MIN, on no own step down to OWN_ROUND_MIN, beyond the union chance. A round offset
    in place of the origin: per axis, the most crowded residue of the distinct values modulo 1 and 0.1, when it is not 0,
    holds at least 3 times the values at 0, and is beyond chance (Bonferroni over the residue bins)."""
import math
import time

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from mmm import tails

from . import exporter as FP

# ------------------------------------------------------------------ constants (counts, shares, angles; no lengths)
MIN_INF = 30            # values that must tell before a coordinate grid can be accepted or rejected
ACCEPT_SHARE = 0.98     # share of telling values that must sit on a grid
TAIL = 1e-9             # binomial tail under which "that many on the grid by chance" is ruled out
DESIGN_SIZE = 1e-4      # a grid coarser than this share of the part's size could be the designer's, not the writer's
VALUE_SAMPLE = 200000   # distinct values read per family scan, at most (seeded sample)
BODIES_MAX = 20         # bodies reported one by one
TRI_BUDGET = 120000     # triangles read by (b) over all bodies of a file (a cost bound)
RING_TOL = 60.0         # roundings: arcs on one axis (centre off the line; normal angle x radius)
LINE_TURN = 15.0        # degrees: the most a lattice line may turn at a corner, in the tangent plane
CREASE_DEG = 30.0       # degrees: an edge bent more than this is a crease (ends a curved region)
EQUI_ANGLE = 40.0       # degrees: smallest angle of a near-equilateral triangle
DESIGN_TAIL = 1e-6      # tail under which round design values are beyond chance
LADDER = [10.0, 5.0, 1.0, 0.5, 0.25, 0.125, 0.1, 0.0625, 0.05, 1 / 32, 0.01, 1 / 64, 0.005, 0.001]
BRIDGE_MIN = 1 / 64     # (other reading) witness steps at least this coarse...
OWN_ROUND_MIN = 0.01    # ... on values not on any own step at least this coarse
INCH = 25.4
# lattice and remesh verdicts (set on the development files)
RING_SECONDS = 6.0      # seconds: the chain search's budget per body (a cost bound; the row says what share was cut)
POW2_MIN = 100          # values that must tell before a power-of-two snap is read...
POW2_SHARE = 0.01       # ... and at least this share of the distinct values
OFFSET_SHARE = 0.01     # a round offset holds at least this share of an axis' distinct values
LAT_MIN = 50            # curved corners needed to read a lattice
LAT_LEN = 8.0           # edges: edge-weighted mean line length of a lattice, at least
LAT_EVEN = 0.6          # share of consecutive edge pairs within 5% length of a lattice, at least
LAT_EVEN_NONE = 0.55    # under this, or near-equilateral triangles (REM_EQUI), no lattice
REM_EQUI = 0.8          # near-equilateral share of a regular remesh, at least
REM_FLAT = 0.02         # share of corners inside flat faces of a regular remesh, at least (when the body has flats)
REM_EQUI_NONE = 0.6     # under this: no regular remesh


# ================================================================== loading
def bodies_of(V, F):
    """Connected pieces (triangles sharing a corner), largest first: [(V, F)]."""
    if len(F) == 0:
        return []
    nv = len(V)
    a = np.repeat(np.arange(len(F)), 3)
    m = coo_matrix((np.ones(len(a)), (a, F.ravel())), shape=(len(F), nv)).tocsr()
    nc, lab = connected_components(m @ m.T, directed=False)
    out = []
    for c in np.argsort(-np.bincount(lab)):
        Fc = F[lab == c]
        used, inv = np.unique(Fc, return_inverse=True)
        out.append((V[used], inv.reshape(-1, 3)))
    return out


def resolution(v, f32):
    """Half-resolution r of each value: half the float32 spacing, or a few double spacings for text values."""
    a = np.abs(v)
    if f32:
        return np.spacing(a.astype(np.float32)).astype(np.float64) / 2.0
    return 4.0 * np.spacing(a)


# ================================================================== (a) coordinate grid
def _steps(fam, c, v):
    if fam == "decimal":
        return np.full(len(v), 10.0 ** -c)
    if fam == "pow2":
        return np.full(len(v), 2.0 ** -c)
    e = np.floor(np.log10(v))
    return 10.0 ** (e - c + 1)


FAMILIES = {"decimal": list(range(-3, 10)), "sigfig": list(range(1, 10)), "pow2": list(range(-6, 46))}


def scan_family(v, r, fam):
    """Coarse to fine: the first grid of this family that holds (a dict), else None and (most values that told, the
    candidate rejected on the most values)."""
    told = 0
    best_reject = None
    for c in FAMILIES[fam]:
        g = _steps(fam, c, v)
        inf = 2.0 * r < 0.5 * g
        n = int(inf.sum())
        if n < MIN_INF:
            continue
        vi, gi, ri = v[inf], g[inf], r[inf]
        slack = 8.0 * np.spacing(vi)
        d = np.abs(vi - np.round(vi / gi) * gi)
        on = d <= ri * 1.0001 + slack
        k = int(on.sum())
        p = float(np.clip(np.mean((2.0 * ri + 2 * slack) / gi), 1e-15, 1.0))
        tail = tails.binom_sf(k - 1, n, p) if k else 1.0
        told = max(told, n)
        row = {"family": fam, "param": c, "told": n, "on": k, "share": round(k / n, 4), "chance": p, "tail": tail}
        if k / n >= ACCEPT_SHARE and tail < TAIL:
            return row, told
        if best_reject is None or n > best_reject["told"]:
            best_reject = row
    return None, (told, best_reject)


def _gname(row):
    f, c = row["family"], row["param"]
    if f == "decimal":
        return f"decimal step 1e{-c}"
    if f == "pow2":
        return f"power-of-two step 2^{-c}"
    return f"{c} significant digits"


def coord_grid(vals, f32, size, curved_vals=None):
    """(a) for a set of values. vals: all coordinates (any shape). curved_vals: coordinates of curved corners, to tell a
    writer's grid from a designer's when the grid is coarse."""
    v = np.abs(np.asarray(vals, float).ravel())
    v = v[np.isfinite(v)]
    top = float(v.max()) if len(v) else 0.0
    if top == 0.0:
        return {"type": "undecided", "why": "no nonzero values"}
    v = np.unique(v[v >= float(np.spacing(np.float32(top)))])
    if len(v) > VALUE_SAMPLE:
        v = np.sort(np.random.default_rng(0).choice(v, VALUE_SAMPLE, replace=False))
    r = resolution(v, f32)
    floor = float(np.spacing(np.float32(top))) if f32 else float(np.spacing(top))
    out = {"values": int(len(v)), "f32": bool(f32), "top": top, "floor": floor}
    found, telling = {}, {}
    for fam in ("decimal", "sigfig", "pow2"):
        row, t = scan_family(v, r, fam)
        if row and fam == "pow2" and row["told"] < max(POW2_MIN, POW2_SHARE * len(v)):
            # a handful of small values on 2^-k is arithmetic history (differences of nearby float32 numbers), not a snap
            out["pow2_small_values"] = row
            row, t = None, (row["told"], row)
        if row:
            found[fam] = row
        else:
            telling[fam] = {"told": t[0], "closest": t[1]}
    pick = found.get("decimal") or found.get("pow2") or found.get("sigfig")
    if found.get("decimal") and found.get("sigfig"):
        # the coarser at the top value wins (a fixed-decimal file ties: decimals; a significant-digit file's small values
        # need more decimals, so its decimal step is finer)
        gd = float(_steps("decimal", found["decimal"]["param"], np.array([top]))[0])
        gs = float(_steps("sigfig", found["sigfig"]["param"], np.array([top]))[0])
        if gs > gd * 1.5:
            pick = found["sigfig"]
    out["families"] = {k: found.get(k) or {"rejected" if telling[k]["told"] >= MIN_INF else "undecided": telling[k]}
                       for k in ("decimal", "sigfig", "pow2")}
    if pick is None:
        for name, fac in (("inch decimals written in mm (v/25.4)", 1 / INCH), ("mm decimals written in inches (v*25.4)", INCH)):
            row, _ = scan_family(v * fac, r * fac, "decimal")
            if row:
                out.update(type="bridged", grid=f"{name}: step 1e{-row['param']}", test=row)
                return out
        told_any = max(t["told"] for t in telling.values())
        if told_any >= MIN_INF:
            out["type"] = "float32 only" if f32 else "text, no grid coarser than the printed digits"
            out["confidence"] = f"every family rejected (up to {told_any} telling values)"
        else:
            out["type"] = "undecided"
            out["why"] = f"too few telling values (at most {told_any})"
        return out
    g_top = float(_steps(pick["family"], pick["param"], np.array([top]))[0])
    out["grid"] = _gname(pick)
    out["test"] = pick
    out["step_at_top"] = g_top
    out["step_over_floor"] = g_top / floor
    out["step_over_size"] = g_top / size if size else None
    kind = {"decimal": "decimal grid", "sigfig": "significant digits", "pow2": "power-of-two snap"}[pick["family"]]
    if not f32 and pick["family"] == "sigfig" and pick["param"] >= 8:
        # float32 values printed in full? (the text is each value's float32 printed back)
        vs = v[:20000]
        back = np.array([float(format(float(np.float32(x)), ".9g")) for x in vs])
        back8 = np.array([float(format(float(np.float32(x)), ".8g")) for x in vs])
        if float(np.mean((back == vs) | (back8 == vs))) >= ACCEPT_SHARE:
            out["printed_float32"] = True
            kind = "float32 printed as text"
    if size and g_top >= DESIGN_SIZE * size:
        if curved_vals is not None and len(curved_vals):
            cv = np.unique(np.abs(np.asarray(curved_vals, float).ravel()))
            cv = cv[cv > 0]
            cr = resolution(cv, f32)
            g = _steps(pick["family"], pick["param"], cv)
            inf = 2 * cr < 0.5 * g
            n = int(inf.sum())
            if n >= MIN_INF:
                on = np.abs(cv[inf] - np.round(cv[inf] / g[inf]) * g[inf]) <= cr[inf] * 1.0001 + 8 * np.spacing(cv[inf])
                out["curved_check"] = {"told": n, "on": int(on.sum())}
                if on.mean() >= ACCEPT_SHARE:
                    out["type"] = kind
                    return out
                out["type"] = "undecided"
                out["why"] = "a coarse grid the curved corners do not sit on: the designer's; the writer's is finer"
                return out
        out["type"] = "undecided"
        out["why"] = f"{kind} coarse ({g_top / size:.2g} of the part's size) and no curved corners tell: writer or design"
        return out
    out["type"] = kind
    return out


# ================================================================== (b) surface grid
def _patch(F, cap, seed=0):
    """A connected patch of at most cap triangles (breadth first over shared edges from a seeded start)."""
    if len(F) <= cap:
        return np.arange(len(F))
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E.sort(axis=1)
    t = np.tile(np.arange(len(F)), 3)
    _, inv = np.unique(E, axis=0, return_inverse=True)
    inv = inv.ravel()
    m = coo_matrix((np.ones(len(t)), (t, inv)), shape=(len(F), inv.max() + 1)).tocsr()
    adj = (m @ m.T).tocsr()
    rng = np.random.default_rng(seed)
    start = int(rng.integers(len(F)))
    seen = np.zeros(len(F), bool)
    seen[start] = True
    front = np.array([start])
    got = 1
    while len(front) and got < cap:
        nb = np.unique(adj[front].indices)
        nb = nb[~seen[nb]]
        if got + len(nb) > cap:
            nb = nb[:cap - got]
        seen[nb] = True
        got += len(nb)
        front = nb
    return np.flatnonzero(seen)


def _vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n)
    ln = np.linalg.norm(vn, axis=1)
    ln[ln == 0] = 1
    return vn / ln[:, None], n


def _edges(F, nv):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    t = np.tile(np.arange(len(F)), 3)
    lo, hi = E.min(1), E.max(1)
    key = lo.astype(np.int64) * nv + hi
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    return uk, inv.ravel(), cnt, t


def curved_corners(V, F, u):
    """Curved interior corners: every edge round them used twice, none a crease, at least one bent beyond rounding."""
    nv = len(V)
    vn, tn = _vertex_normals(V, F)
    tl = np.linalg.norm(tn, axis=1)
    tl[tl == 0] = 1
    tu = tn / tl[:, None]
    uk, inv, cnt, t = _edges(F, nv)
    order = np.argsort(inv, kind="stable")
    first = np.r_[0, np.cumsum(cnt)[:-1]]
    two = cnt == 2
    ta = t[order][first]
    tb = t[order][np.minimum(first + 1, len(order) - 1)]
    cosd = np.einsum("ij,ij->i", tu[ta], tu[tb])
    a, b = uk // nv, uk % nv
    L = np.linalg.norm(V[a] - V[b], axis=1)
    L[L == 0] = 1e-300
    bend_tol = np.maximum(20.0 * u / L, 1e-6)
    ang = np.arccos(np.clip(cosd, -1, 1))
    bent = two & (ang > bend_tol) & (ang < math.radians(CREASE_DEG))
    bad = (~two) | (ang >= math.radians(CREASE_DEG))
    vbad = np.zeros(nv, bool)
    vbad[a[bad]] = True
    vbad[b[bad]] = True
    vbent = np.zeros(nv, bool)
    vbent[a[bent]] = True
    vbent[b[bent]] = True
    return vbent & ~vbad, vn, (uk, a, b, L, cnt)


def rings(V, F, u):
    """Ring families: equal-step arcs grouped by a common axis."""
    nv = len(V)
    D, start, key_s, opp_s = FP.edge_table(F, nv)
    chains, cut = find_chains_budget(V, D, start, u, RING_SECONDS)
    arcs = []
    for ch, closed in chains:
        d = FP.describe_chain(ch, closed, V, u, key_s, opp_s, nv)
        if d is not None and d["kind"] == "arc" and d["segments"] >= FP.MIN_ARC_SEGMENTS:
            arcs.append(d)
    arcs = FP.dedupe_arcs(arcs, u)
    fams = []
    FN = np.zeros((len(arcs), 3))
    FC = np.zeros((len(arcs), 3))
    FR = np.zeros(len(arcs))
    for a in sorted(arcs, key=lambda x: -x["segments"]):
        n = np.array(a["normal"])
        c = np.array(a["centre"])
        k = len(fams)
        if k:
            dots = np.clip(np.abs(FN[:k] @ n), 0, 1)
            ang = np.arccos(dots)
            off = c - FC[:k]
            along = np.sum(off * FN[:k], axis=1)
            dist = np.linalg.norm(off - along[:, None] * FN[:k], axis=1)
            ok = np.flatnonzero((ang * np.maximum(a["R"], FR[:k]) <= RING_TOL * u) & (dist <= RING_TOL * u))
            if len(ok):
                fams[int(ok[0])]["arcs"].append(a)
                continue
        FN[k], FC[k], FR[k] = n, c, a["R"]
        fams.append({"n": n, "c": c, "R": a["R"], "arcs": [a]})
    out = []
    ring_verts = set()
    for f in fams:
        if len(f["arcs"]) < 2:
            continue
        n0, c0 = f["n"], f["c"]
        ex = np.cross(n0, [1.0, 0, 0])
        if np.linalg.norm(ex) < 0.1:
            ex = np.cross(n0, [0, 1.0, 0])
        ex /= np.linalg.norm(ex)
        ey = np.cross(n0, ex)
        counts, phases = [], []
        for a in f["arcs"]:
            st = a["step_mean"]
            counts.append(int(round(2 * math.pi / st)) if st > 0 else 0)
            P = V[list(a["verts"])] - c0
            th = np.arctan2(P @ ey, P @ ex)
            ph = np.angle(np.mean(np.exp(1j * th * (2 * math.pi / st)))) if st > 0 else 0.0
            phases.append(float(ph))
            ring_verts |= set(a["verts"])
        cnt_mode = max(set(counts), key=counts.count)
        ph = np.array([p for p, k in zip(phases, counts) if k == cnt_mode])
        agree = float(abs(np.mean(np.exp(1j * ph)))) if len(ph) >= 2 else None
        out.append({"arcs": len(f["arcs"]), "radii": sorted({round(a["R"], 6) for a in f["arcs"]})[:6],
                    "steps_per_turn": sorted(set(counts))[:8], "same_step": len(set(counts)) == 1,
                    "phase_agreement": None if agree is None else round(agree, 3)})
    out.sort(key=lambda x: -x["arcs"])
    return {"arcs": len(arcs), "families": len(out), "arcs_in_families": int(sum(f["arcs"] for f in out)),
            "top": out[:5], "chain_search_cut": cut}, ring_verts


def find_chains_budget(V, D, start, u, seconds):
    """fp_reader.find_chains (meshers/probes) with a time budget: the same seeds in the same order
    (shortest first), stopped after `seconds`. Returns (chains, cut) with cut the share of seeds left unread (0: all)."""
    nv = len(V)
    src, dst = D[:, 0], D[:, 1]
    L = np.linalg.norm(V[dst] - V[src], axis=1)
    tol = FP.TOL_PRED * u
    I, J = FP.equal_pairs(src, start, L, tol)
    if not I:
        return [], 0.0
    I, J = np.concatenate(I), np.concatenate(J)
    A_, B_, C_ = dst[I], src[I], dst[J]
    w1 = V[B_] - V[A_]
    w2 = V[C_] - V[B_]
    with np.errstate(invalid="ignore", divide="ignore"):
        cosd = np.einsum("ij,ij->i", w1, w2) / (np.linalg.norm(w1, axis=1) * np.linalg.norm(w2, axis=1))
    keep = cosd >= math.cos(FP.MAX_STEP)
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
    line_tol = 2.0 * u
    t_end = time.time() + seconds
    olist = order.tolist()
    for i_seed, o in enumerate(olist):
        if (i_seed & 255) == 0 and time.time() > t_end:
            return chains, round(1.0 - i_seed / len(olist), 3)
        a, b, c = int(A_[o]), int(B_[o]), int(C_[o])
        if (a * nv + b) in used or (b * nv + c) in used:
            continue
        chain = [a, b, c]
        inchain = {a, b, c}
        closed = False
        while True:
            pred, _ = FP._predict(Vt[chain[-3]], Vt[chain[-2]], Vt[chain[-1]], line_tol)
            nxt = None
            for r in nbrs(chain[-1]):
                if FP._norm(FP._sub(Vt[r], pred)) <= tol:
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
                pred, _ = FP._predict(Vt[chain[2]], Vt[chain[1]], Vt[chain[0]], line_tol)
                nxt = None
                for r in nbrs(chain[0]):
                    if r in inchain:
                        continue
                    if FP._norm(FP._sub(Vt[r], pred)) <= tol:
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
    return chains, 0.0


def lattice(V, F, u, curved, vn, ed):
    """Straight-through edge lines over the curved interior corners (see the module note)."""
    nv = len(V)
    uk, ea, eb, L, _ = ed
    nc = int(curved.sum())
    if nc < LAT_MIN:
        return {"curved_corners": nc}
    src = np.r_[ea, eb]
    dst = np.r_[eb, ea]
    eid = np.r_[np.arange(len(uk)), np.arange(len(uk))]
    o = np.lexsort((dst, src))
    src, dst, eid = src[o], dst[o], eid[o]
    start = np.searchsorted(src, np.arange(nv + 1))
    deg = np.diff(start)
    links = []
    ends_inside = 0
    for d in np.unique(deg[curved]):
        if d < 3:
            continue
        vs = np.flatnonzero(curved & (deg == d))
        idx = start[vs][:, None] + np.arange(d)[None, :]
        nb = dst[idx]
        ei = eid[idx]
        w = V[nb] - V[vs][:, None, :]
        nrm = vn[vs][:, None, :]
        w = w - np.sum(w * nrm, axis=2, keepdims=True) * nrm
        wl = np.linalg.norm(w, axis=2, keepdims=True)
        wl[wl == 0] = 1e-300
        w = w / wl
        C = np.einsum("mik,mjk->mij", w, w)
        C[:, np.arange(d), np.arange(d)] = 2.0
        best = np.argmin(C, axis=2)
        cb = np.take_along_axis(C, best[:, :, None], 2)[:, :, 0]
        mutual = np.take_along_axis(best, best, 1) == np.arange(d)[None, :]
        ok = mutual & (cb <= -math.cos(math.radians(LINE_TURN)))
        ends_inside += int((~ok).sum())
        i_ok = np.argwhere(ok & (np.arange(d)[None, :] < best))
        e1 = ei[i_ok[:, 0], i_ok[:, 1]]
        e2 = ei[i_ok[:, 0], best[i_ok[:, 0], i_ok[:, 1]]]
        links.append(np.c_[e1, e2])
    Lk = np.vstack(links) if links else np.zeros((0, 2), np.int64)
    if len(Lk) == 0:
        return {"curved_corners": nc, "lines": 0}
    touch = curved[ea] | curved[eb]
    m = coo_matrix((np.ones(len(Lk)), (Lk[:, 0], Lk[:, 1])), shape=(len(uk), len(uk)))
    _, lab = connected_components(m, directed=False)
    sizes = np.bincount(lab)
    ln = sizes[lab[touch]]
    w_mean = float(ln.mean()) if len(ln) else 0.0
    lines_k = sizes[np.unique(lab[touch])]
    ends_border = int((~curved[ea[touch]]).sum() + (~curved[eb[touch]]).sum())
    n_ends = ends_border + ends_inside
    r = L[Lk[:, 0]] / L[Lk[:, 1]]
    r = np.maximum(r, 1 / r)
    return {"curved_corners": nc, "lines": int(len(lines_k)), "edge_weighted_line_length": round(w_mean, 2),
            "line_length_over_sqrt_corners": round(w_mean / math.sqrt(nc), 3),
            "ends_on_border_share": round(ends_border / n_ends, 3) if n_ends else None,
            "links": int(len(Lk)), "ratio_even_share": round(float(np.mean(r < 1.05)), 3),
            "ratio_x2_share": round(float(np.mean((r > 1.8) & (r < 2.2))), 4),
            "ratio_mid_share": round(float(np.mean((r > 1.3) & (r < 1.7))), 4),
            "ratio_median": round(float(np.median(r)), 4)}


def remesh_shape(V, F, u, ed):
    nv = len(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    la = np.linalg.norm(b - c, axis=1)
    lb = np.linalg.norm(c - a, axis=1)
    lc = np.linalg.norm(a - b, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cA = np.clip((lb ** 2 + lc ** 2 - la ** 2) / (2 * lb * lc), -1, 1)
        cB = np.clip((la ** 2 + lc ** 2 - lb ** 2) / (2 * la * lc), -1, 1)
        cC = np.clip((la ** 2 + lb ** 2 - lc ** 2) / (2 * la * lb), -1, 1)
        mn = np.degrees(np.arccos(np.nanmax(np.column_stack([cA, cB, cC]), axis=1)))
    equi = float(np.nanmean(mn >= EQUI_ANGLE)) if len(mn) else 0.0
    flat_int, _, _ = FP.flat_and_shape(V, F, u)
    uk, ea, eb, L, cnt = ed
    deg = np.bincount(np.r_[ea, eb], minlength=nv)
    border = np.zeros(nv, bool)
    border[ea[cnt != 2]] = True
    border[eb[cnt != 2]] = True
    inner = ~border
    v6 = float(np.mean(deg[inner] == 6)) if inner.any() else None
    cv = float(L.std() / L.mean()) if len(L) else None
    return {"equilateral_share": round(equi, 3), "flat_interior_share": round(flat_int, 4),
            "valence6_share": None if v6 is None else round(v6, 3), "edge_length_cv": None if cv is None else round(cv, 3)}


def _lattice_verdict(lat, rs):
    nc = lat.get("curved_corners", 0)
    if nc < LAT_MIN or "edge_weighted_line_length" not in lat:
        return {"type": "undecided", "why": f"{nc} curved corners"}
    Lw, ev = lat["edge_weighted_line_length"], lat["ratio_even_share"]
    eq = rs["equilateral_share"]
    if eq >= REM_EQUI or ev < LAT_EVEN_NONE:
        return {"type": "none", "line_length": Lw, "even": ev, "equilateral": eq}
    if Lw >= LAT_LEN and ev >= LAT_EVEN:
        x2, mid = lat["ratio_x2_share"], lat["ratio_mid_share"]
        sub = "x2 refinement jumps" if x2 >= 0.02 and x2 >= 3 * mid else ("even per span" if ev >= 0.9 else "graded")
        return {"type": "iso-line lattice", "spacing": sub, "line_length": Lw, "even": ev, "x2": x2, "mid": mid}
    return {"type": "undecided", "line_length": Lw, "even": ev, "equilateral": eq}


def _remesh_verdict(rs, has_flats):
    e, f, v6 = rs["equilateral_share"], rs["flat_interior_share"], rs["valence6_share"] or 0.0
    if e >= REM_EQUI and (f >= REM_FLAT or not has_flats) and v6 >= 0.4:
        return {"type": "regular remesh grid", "equilateral": e, "flat_interior": f, "valence6": v6,
                "even_edges": rs["edge_length_cv"] is not None and rs["edge_length_cv"] < 0.35}
    if e < REM_EQUI_NONE or (has_flats and f < REM_FLAT / 10):
        return {"type": "none", "equilateral": e, "flat_interior": f}
    return {"type": "undecided", "equilateral": e, "flat_interior": f, "valence6": v6}


def surface_grid(V, F, u):
    t0 = time.time()
    curved, vn, ed = curved_corners(V, F, u)
    rg, ring_verts = rings(V, F, u)
    lat = lattice(V, F, u, curved, vn, ed)
    rs = remesh_shape(V, F, u, ed)
    nc = int(curved.sum())
    on_rings = len(ring_verts & set(np.flatnonzero(curved).tolist())) if ring_verts else 0
    if rg["families"]:
        rv = {"type": "rings", "families": rg["families"], "arcs_in_families": rg["arcs_in_families"], "arcs": rg["arcs"],
              "curved_corners_on_rings": round(on_rings / nc, 3) if nc else None}
    elif rg["arcs"] >= 1:
        rv = {"type": "none", "why": f"{rg['arcs']} equal-step arcs, none sharing an axis"}
    elif nc >= LAT_MIN:
        rv = {"type": "none", "why": f"{nc} curved corners and no equal-step arc on a circle"}
    else:
        rv = {"type": "undecided", "why": f"{nc} curved corners, no equal-step arc"}
    # has flats: some corners off the curved set and not on a crease only (a body that is all curved has no flat to fill)
    has_flats = (len(V) - nc) > 0.05 * len(V)
    return {"rings": rv, "rings_detail": rg, "lattice": _lattice_verdict(lat, rs), "lattice_detail": lat,
            "remesh": _remesh_verdict(rs, has_flats), "remesh_detail": rs, "curved_corners": nc, "corners": int(len(V)),
            "t": round(time.time() - t0, 2)}, curved


# ================================================================== (c) design grid
def _on(x, s, q):
    """On the s grid within half the value's resolution q (q = 2r for continuous values, the grid step for gridded)."""
    return np.abs(x - np.round(x / s) * s) <= 0.5 * q * 1.0001 + 8 * np.spacing(x)


def design_grid(V, q_of, size):
    """V: corners (n, 3); q_of(values) -> each value's resolution q (max(2r, the coordinate grid's step))."""
    cols = [np.unique(V[:, k] + 0.0, return_counts=True) for k in range(3)]
    xs = np.concatenate([c[0] for c in cols])
    ws = np.concatenate([c[1] for c in cols])
    axis = np.concatenate([np.full(len(c[0]), k) for k, c in enumerate(cols)])
    q = q_of(xs)
    nz = np.abs(xs) > q
    x, w, q, axis = xs[nz], ws[nz], q[nz], axis[nz]
    if len(x) < 10:
        return {"type": "undecided", "why": f"{len(x)} distinct nonzero coordinates"}
    readings = {}
    own_round = np.zeros(len(x), bool)
    for name, fac in (("own", 1.0), ("/25.4", 1 / INCH), ("x25.4", INCH)):
        y, qy = x * fac, q * fac
        steps = []
        coarser = own_round.copy() if name != "own" else np.zeros(len(x), bool)   # (own-round values tell nothing here)
        head = None
        for s in LADDER:
            tell = qy < 0.5 * s
            on = _on(y, s, qy) & tell
            new = on & ~coarser
            cand = tell & ~coarser
            n_new, k_new = int(cand.sum()), int(new.sum())
            p = float(np.clip(np.mean(qy[cand] / s), 1e-15, 1)) if n_new else 1.0
            tail = tails.binom_sf(k_new - 1, n_new, p) if k_new else 1.0
            sig = k_new >= 3 and tail < DESIGN_TAIL
            steps.append({"step": s, "on_distinct": int(on.sum()), "new": k_new, "of": n_new, "chance": p, "tail": tail,
                          "sig": sig, "corner_coord_share": round(float(w[on].sum() / w.sum()), 4)})
            if sig:
                head = s
            coarser |= on
            if name == "own" and s >= OWN_ROUND_MIN:
                own_round |= on
        readings[name] = {"design_step": head, "steps": steps}
    bridged = {}
    for name, fac in (("/25.4", 1 / INCH), ("x25.4", INCH)):
        y, qy = x * fac, q * fac
        hit = np.zeros(len(x), bool)
        pch = np.zeros(len(x))
        for s in LADDER:
            if s < BRIDGE_MIN:
                continue
            tell = qy < 0.5 * s
            hit |= _on(y, s, qy) & tell
            pch += np.where(tell, qy / s, 0.0)
        cand = ~own_round
        n, k = int(cand.sum()), int((hit & cand).sum())
        p = float(np.clip(np.mean(pch[cand]), 1e-15, 1)) if n else 1.0
        tail = tails.binom_sf(k - 1, n, p) if k else 1.0
        ex = [round(float(v), 6) for v in x[hit & cand][:6]]
        bridged[name] = {"witnesses": k, "of": n, "chance": p, "tail": tail, "sig": k >= 3 and tail < DESIGN_TAIL,
                         "examples": ex}
    offsets = {}
    for s in (1.0, 0.1):
        per = {}
        for k in range(3):
            m = axis == k
            xa, qa = x[m], q[m]
            if len(xa) < 10 or qa.max() >= 0.05 * s:
                continue
            wb = max(float(qa.max()), s * 1e-9)
            nb = int(math.ceil(s / wb))
            bins = np.floor(np.mod(xa, s) / wb).astype(np.int64) % nb
            ub, cnt = np.unique(bins, return_counts=True)
            d = dict(zip(ub.tolist(), cnt.tolist()))
            merged = {b: d.get(b, 0) + d.get((b - 1) % nb, 0) + d.get((b + 1) % nb, 0) for b in ub.tolist()}
            bstar = max(merged, key=merged.get)
            zero = d.get(0, 0) + d.get(nb - 1, 0) + d.get(1, 0)
            c = merged[bstar]
            p = min(1.0, 3 * wb / s)
            tail = tails.binom_sf(c - 1, len(xa), p) * nb
            o = ((bstar + 0.5) * wb) % s
            is_zero = bstar in (0, 1, nb - 1)
            # a residue that is itself a ladder step's multiple (0.5 mod 1, 0.05 mod 0.1) is a finer round grid, not an
            # offset; a residue shared by a few values only (a thread's pitch repeats one residue) is no offset either
            on_ladder = any(abs(o / t_ - round(o / t_)) * t_ <= 2 * wb for t_ in LADDER if s / 16 <= t_ < s)
            if (c >= 5 and tail < DESIGN_TAIL and not is_zero and c >= 3 * max(zero, 1) and not on_ladder
                    and c >= OFFSET_SHARE * len(xa)):
                per["xyz"[k]] = {"offset": round(o, 9), "on": c, "at_zero": zero, "of": len(xa)}
        if per:
            offsets[str(s)] = per
    best = None
    for name in ("own", "/25.4", "x25.4"):
        if readings[name]["design_step"] is not None:
            sg = sum(st["new"] for st in readings[name]["steps"] if st["sig"])
            if best is None or sg > best[1]:
                best = (name, sg)
    out = {"distinct": int(len(x)),
           "readings": {k: {"design_step": v["design_step"], "steps": [s for s in v["steps"] if s["sig"]][:8]}
                        for k, v in readings.items()},
           "bridged": bridged, "offsets": offsets}
    if best is None:
        tell_any = any(st["of"] >= 30 for st in readings["own"]["steps"])
        out["type"] = "none" if tell_any else "undecided"
    else:
        name = best[0]
        hs = readings[name]["design_step"]
        st = [s for s in readings[name]["steps"] if s["step"] == hs][0]
        on_any = [s for s in readings[name]["steps"] if s["sig"]]
        out.update(type="round values", reading=name, step=hs,
                   distinct_share=round(sum(s["new"] for s in on_any) / len(x), 4),
                   corner_coord_share=max(s["corner_coord_share"] for s in on_any), chance_at_step=st["chance"])
    sigb = [k for k, b in bridged.items() if b["sig"]]
    if sigb:
        out["bridged_readings"] = sigb
    if offsets:
        out["round_offset"] = offsets
    return out


# ================================================================== bodies of one file
def float32_values(vals):
    """Whether the values are float32 numbers (a binary file, or text printing float32 exactly)."""
    return bool(len(vals)) and bool(np.mean(vals == vals.astype(np.float32).astype(np.float64)) >= 0.99)


def _placed(V, place):
    return V if place is None else V @ place[:3, :3] + place[3, :3]


def read_bodies(bodies, allV, coord_of_file=True, place=None):
    """The three grid readings of the bodies (name, V, F), largest first, of one file (or one 3MF object), whose corners
    are allV: {"file": the file's coordinate and design grids and the surface shares, "bodies": {name: per body}}. Only
    the BODIES_MAX largest bodies are read one by one; the surface reading shares TRI_BUDGET triangles among them.
    place: a 3MF object's placement (4 x 4, row vectors: [x y z 1] @ place), or None. The coordinate and surface grids
    read the numbers as written, and so does the design grid (round values: the units), in the object's own frame: a
    slicer's plate position and turn say nothing of the designer's. The placed reading is kept as "design_placed"."""
    from mmm import faults
    vals = allV.ravel()
    vals = vals[np.isfinite(vals)]
    f32 = float32_values(vals)
    size = float(np.linalg.norm(allV.max(0) - allV.min(0))) if len(allV) else 0.0
    budget = TRI_BUDGET
    left = min(len(bodies), BODIES_MAX)
    per = {}
    curved_all = []
    for name, Vb, Fb in bodies[:BODIES_MAX]:
        br = {}
        bsize = float(np.linalg.norm(Vb.max(0) - Vb.min(0)))
        btop = float(np.abs(Vb).max())
        u = float(np.spacing(np.float32(btop))) / 2 if f32 else 4 * float(np.spacing(btop))
        cap = max(min(budget, 5000), budget // max(left, 1))      # (a share of what is left, so every body is read)
        left -= 1
        if budget > 0 and len(Fb) >= 4:
            try:
                idx = _patch(Fb, cap)
                Fp = Fb[idx]
                used, inv = np.unique(Fp, return_inverse=True)
                Vp, Fp = Vb[used], inv.reshape(-1, 3)
                if len(idx) < len(Fb):
                    br["sampled"] = f"a connected patch of {len(idx)} of {len(Fb)} triangles"
                sg, curved = surface_grid(Vp, Fp, u)
                br["surface"] = sg
                curved_all.append(Vp[curved])
                budget -= len(idx)
            except Exception as e:
                faults.caught(e)
                br["surface_failed"] = repr(e)[:300]
        else:
            br["surface_not_read"] = "triangle budget spent on larger bodies" if budget <= 0 else "under 4 triangles"
        try:
            cg = coord_grid(Vb, f32, bsize, None)
            br["coord"] = {k: cg.get(k) for k in ("type", "grid", "why", "step_at_top", "values")}
        except Exception as e:
            faults.caught(e)
            br["coord_failed"] = repr(e)[:300]
        per[name] = br
    out = {"f32_values": f32, "size": size}
    curved_vals = np.vstack(curved_all) if curved_all else np.zeros((0, 3))
    cg = {}
    if coord_of_file and len(vals):
        try:
            cg = out["coord"] = coord_grid(vals, f32, size, curved_vals)
        except Exception as e:
            faults.caught(e)
            out["coord_failed"] = repr(e)[:300]
    fam = (cg.get("test") or {}).get("family") if cg.get("type") not in ("undecided", "bridged", None) else None
    par = (cg.get("test") or {}).get("param")

    def q_of(x):
        q = 2 * resolution(x, f32)
        if fam is not None:
            ax = np.abs(x).copy()
            ax[ax == 0] = 1.0
            q = np.maximum(q, _steps(fam, par, ax))
        return q
    if len(allV):
        try:
            Vs = allV
            if len(Vs) > 400000:
                Vs = Vs[np.random.default_rng(0).choice(len(Vs), 400000, replace=False)]
            out["design"] = design_grid(Vs, q_of, size)
            if place is not None:
                out["design_placed"] = design_grid(_placed(Vs, place), q_of, size)
        except Exception as e:
            faults.caught(e)
            out["design_failed"] = repr(e)[:300]
    for name, Vb, Fb in bodies[:BODIES_MAX]:
        br = per[name]
        try:
            dg = design_grid(Vb, q_of, float(np.linalg.norm(Vb.max(0) - Vb.min(0))))
            br["design"] = {k: dg.get(k) for k in ("type", "reading", "step", "distinct_share", "corner_coord_share",
                                                   "round_offset", "bridged_readings", "why")}
        except Exception as e:
            faults.caught(e)
            br["design_failed"] = repr(e)[:300]
    return {"file": out, "bodies": per}
