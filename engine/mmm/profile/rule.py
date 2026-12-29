# Modified 2026-12-28: a limit's name says how many of the file's floors it is
# (precision.E_FLOORS, J_FLOORS, limit_e_or_scatter, limit_j; the asm's file_limit, two floors, is edge_limit). No number changes.
# Engine copy (2026-12-23 22:15) of rule_of_mesh and _either from
# rule_v1.py, sha256 7d327d52860c9ede80ff2a970baf4f78c79147332e4058abb7158b61ba456d85 (its lines 42-132), with the imports made the engine's own:
# `from mms2c import prism, xwall` -> `from mms2c import prism` and `from. import xwall` (this package's copy of xwall),
# `from mmm import precision` -> `from mmm import precision`. Left out: its sys.path PIN, bodies(), allowance() (edge
# chords; the turned reading takes allowance_v2's face chords) and the command line.
"""The mesher's rule read from a mesh (see the frozen file's note for the method and the verdicts)."""
import numpy as np

from . import section_v1 as S

VERSION = "1 (12-23 20:2x: either, lower)"


def rule_of_mesh(V, F, writer=None):
    """the rule of one body (see the module's note)"""
    from mms2c import prism
    from . import xwall
    from mmm import precision
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    pm = precision.of_mesh(V, F, [], writer=writer if writer is not None else precision.read_writer(V))
    floor, lim = float(pm.floor()), float(pm.limit_e_or_scatter())
    J = float(pm.limit_j())
    d, walls, _ = xwall.read(V, F, lim)
    out = {"floor": floor, "lim": lim, "J": J, "direction": None if d is None else [float(x) for x in d], "walls": 0,
           "arcs": 0, "even": 0, "explained": 0, "deflection_hi": None, "angle_hi": None, "verdict": "no rule", "version": VERSION}
    if d is None:
        return out
    w2 = [w for w in walls if w["columns"] >= 2]
    out["walls"] = len(w2)
    x, y = prism.basis(d)
    arcs = []
    for w in w2:
        t = np.asarray(w["tris"])
        Fw = F[t]
        vs = np.unique(Fw)
        loc = -np.ones(len(V), np.int64)
        loc[vs] = np.arange(len(vs))
        foot, pos = S._feet(np.c_[V[vs] @ x, V[vs] @ y], lim)
        E, _ = S._edges(loc[Fw])
        for seq, closed in S.order_runs(E, foot, pos):
            Q = pos[seq + seq[:1]] if closed else pos[seq]
            for a, b, kind in S.split(Q, lim):
                if kind != "circle" or b - a + 1 < 4:
                    continue
                P = Q[a:b + 1]
                c, r = S._circle_fit(P)
                arcs.append(S.arc(P, c, r))
    rule = S.read_rule(arcs, lim)
    out.update(arcs=len(arcs), even=int(rule.get("even", 0)), explained=int(rule.get("explained", 0)),
               deflection_hi=rule.get("deflection_hi"), angle_hi=rule.get("angle_hi"))
    if out["deflection_hi"] is not None or out["angle_hi"] is not None:
        out["verdict"] = "read" if out["explained"] == out["even"] else "partly"
    elif out["even"] and out["explained"]:
        out["either"] = _either(arcs, lim)
        if out["either"]:
            out["verdict"] = "either"
    if arcs and not out["even"]:   # (as step0b's strict reading: only where no arc is even; an uneven circle piece's long chords
        out["lower"] = {"deflection": float(max(np.median(c["sag"]) for c in arcs)),
                        "angle": float(max(np.median(c["turn"]) for c in arcs))}
    return out


def _either(arcs, lim):
    """the readings when no single pair names a bound (section_v1.read_rule's pair search, repeated here because read_rule returns
    only its bounds): [{"deflection_hi", "angle_hi"}] for the pairs that explain the most even arcs, grouped as deflection alone,
    angle alone and both, each with read_rule's upper bound (the next candidate above the largest value of its group)"""
    even = [c for c in arcs if c["chords"] >= 3 and c["L_spread"] <= 4 * lim]
    cand_d, cand_a = {None}, {None}
    for c in even:
        n, sp, r = c["chords"], c["span"], c["r"]
        for k in (n, n - 1):
            if k >= 1:
                cand_a.add(sp / k * (1 + 1e-9))
                cand_d.add(r * (1 - np.cos(sp / (2 * k))) * (1 + 1e-9))

    def count(c, dl, an):
        nd = 1 if dl is None else int(np.ceil(c["span"] / max(2.0 * np.arccos(np.clip(1.0 - dl / c["r"], -1.0, 1.0)), 1e-12) - 1e-6))
        na = 1 if an is None else int(np.ceil(c["span"] / an - 1e-6))
        return max(nd, na, 1)

    best, pairs = -1, []
    for dl in sorted(cand_d, key=lambda v: (v is None, v or 0.0)):
        for an in sorted(cand_a, key=lambda v: (v is None, v or 0.0)):
            k = sum(count(c, dl, an) == c["chords"] for c in even)
            if k > best:
                best, pairs = k, [(dl, an)]
            elif k == best:
                pairs.append((dl, an))
    alld = sorted(x for x in cand_d if x is not None)
    alla = sorted(x for x in cand_a if x is not None)
    nxt = lambda xs, v: next((x for x in xs if x > v * (1 + 1e-6)), None)
    out = []
    for name, grp in (("deflection alone", [p for p in pairs if p[0] is not None and p[1] is None]),
                      ("angle alone", [p for p in pairs if p[0] is None and p[1] is not None]),
                      ("both", [p for p in pairs if p[0] is not None and p[1] is not None])):
        if not grp:
            continue
        ds = max((p[0] for p in grp if p[0] is not None), default=None)
        as_ = max((p[1] for p in grp if p[1] is not None), default=None)
        out.append({"reading": name, "deflection_hi": None if ds is None else float(nxt(alld, ds) or ds),
                    "angle_hi": None if as_ is None else float(nxt(alla, as_) or as_)})
    return out
