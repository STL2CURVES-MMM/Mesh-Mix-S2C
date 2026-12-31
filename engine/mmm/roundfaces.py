"""The faces a building round didn't change, taken over with all that was found out about them (DESIGN_ROUND_FACES, standing
on, off by default in the code, 2026-12-30).

cad.build_cad_shell builds a body's whole shell, looks for faces that fail, gives those another surface and builds the whole
shell again, up to six rounds, with whole shells between them for a trial or for two borders drawn another way. The owner's
part of 1,185 faces was built nine times for 25, 9 and 2 failing faces. The first try at keeping faces (EFF_FACE_REUSE)
gained no time, for two reasons, and both are answered here:

1. Nothing stood still. Every build tidies all surfaces again (regular.regularise), and the tidying never comes to rest: a third
   of the surfaces moved a little in each round, and every border and face with them. Here a surface is tidied for the
   triangles it has until nothing moves by more than the file can state (regular.regularise_to_rest), and then stands (``standing``); the others are tidied against those that stand. A region cut in pieces after the
   tidying is tidied again piece by piece, as every round did: five faces cut from one cylinder stood 7e-5 off their corners as
   long as they shared it and 7e-7 once each had its own. A strip trial, which fits every surface of the body again, keeps the old
   surface wherever no triangle came or went (put_back).
2. A copy of a face has other bytes than the face, so every memory keyed by the bytes missed it. Here a face taken over carries
   the key of the face it was copied from (cad._face_key), and so finds everything found out about it: that it is valid, crosses
   nothing, reads back sound, its triangles, its box.

What is taken over, and when (all is matched by content, never by a region's or a border's number, which shift between builds):
- a corner stands when every border ending at it has the same points and the same surfaces either side as in the build before;
  it takes the place and the vertex it ended with there, moves of the corner looks included, and, once every new border is made,
  the tolerance: a new border is judged at it as at any other corner;
- a border is taken when both its corners stand: all that its edges are made from is then the same, the look at the edges beside
  it at its corners too;
- a face is taken when its triangles and its surface are the same and all its borders were taken.
A border may run the other way round in this build; it is then turned round in the region graph first.

The build before is never touched: what is taken is a copy of its topology (some 0.03 s for 1,200 faces) that shares the curves
and surfaces, so a trial that is refused leaves nothing behind. A border between a taken face and one built anew keeps its curve on
the taken face and loses the other. Only the faces built anew are settled, and the taken face's own curves are put aside
meanwhile: the settling draws every curve of an edge again, and lowered the tolerance to what the new face alone needs. So a
taken face can only have a corner's or an edge's tolerance raised, by a hair, which breaks nothing it was found to be (a STEP file
keeps no tolerances at all). One whose own curve did change (two faces cut from one surface share it) gets a key of its own and
is checked like a new one."""
import collections

import numpy as np

from . import faults, keptcheck




SAME_PLACE = 1e-9       # of the part's size: a border taken over and the one made from nothing lie this near (rounding alone; 727 faces of three parts
                        # lay within 1e-9 file units, 12-30)


class _Built:
    """A finished build, as the next one may take from it: its assembler, with its borders' keys and which end at each corner."""

    def __init__(self, asm):
        self.asm = asm
        self.keys = asm._chain_keys
        self.ends = asm._corner_ends
        self.by_key = {}
        for cid, k in self.keys.items():
            self.by_key[k] = None if k in self.by_key else cid      # (two borders that can't be told apart are neither's)
        self.regions = {_region_id(reg): r for r, reg in enumerate(asm.regions)}


def _region_id(reg):
    return np.sort(np.asarray(reg.faces, dtype=np.int64)).tobytes()


def _same_or_both_none(a, b):
    return a is b or (a is not None and b is not None and np.array_equal(a, b))


class RoundFaces:
    """What build_cad_shell hands from one build to the next (asm.reuse, in the place EFF_FACE_REUSE's store has)."""

    def __init__(self):
        self.chains = None      # the build taken from (_Built); by this name because the second look puts it back by it
        self.faces = None
        self.tidied = {}        # (triangles, id of the surface) -> the surface, as regularise left it (kept alive by this)
        self.counts = collections.Counter()     # (borders and faces taken and in all, over the builds: for the log and tests)

    # ---- the surfaces
    def standing(self, regions):
        """The regions (by id) whose surface was tidied for the very triangles they have: regularise leaves these alone. Not that
        of a face that failed in the build before: on the same surface it fails the same way again (a wall of 2,741 triangles whose
        outline crossed itself was one cylinder once it had been tidied again, and five freeform faces while it stood)."""
        if not self.tidied:
            return ()
        failed = self._failed()
        return {id(reg) for reg in regions
                if len(reg.faces) and (_region_id(reg), id(reg.prim)) in self.tidied and _region_id(reg) not in failed}

    def _failed(self):
        """The regions (_region_id) of the build before without a sound face: none made, not valid, crossing itself, or broken once saved."""
        if self.chains is None:
            return set()
        from . import cad
        asm, known = self.chains.asm, cad._cache
        keys = cad._round_keys(asm)
        return {i for i, r in self.chains.regions.items()
                if keys.get(r) not in known["sound"] or known["cross"].get(keys[r]) or known["saved"].get(keys[r])}

    def were_tidied(self, regions):
        self.tidied.update({(_region_id(reg), id(reg.prim)): reg.prim for reg in regions if len(reg.faces)})

    def put_back(self, regions, seg):
        """After a strip trial moved triangles: every region of ``seg`` that has the triangles of one of ``regions`` is that one again."""
        import copy
        was = {_region_id(reg): reg for reg in regions}
        seg.regions = [copy.copy(was.get(_region_id(reg), reg)) for reg in seg.regions]

    # ---- what a border and a face are made from
    def _prim(self, p):
        from . import cad
        k = cad._pure_prim_key(p)
        if k is not None:
            return k
        # (the build taken from keeps its surfaces alive, so a number is one surface's; but a swept one can be widened in place,
        # CADAssembler._extrusions_reach, and its range says so, as in the key of the curves drawn on it)
        return ("object", id(p)) + tuple(tuple(float(x) for x in w) for w in (getattr(p, "s_range", None), getattr(p, "t_range", None)) if w is not None)

    def _keys_of(self, asm, c):
        """A border's key as it runs and as it would run the other way round, or None for one no face holds."""
        if len(c.verts) < 2 or c.left < 0:
            return None
        L, R = asm.regions[c.left], asm.regions[c.right] if c.right >= 0 else None
        ends = (c.verts[0], c.verts[-1])
        P = asm.V[c.verts]
        own = np.array([asm.V_mesh[v] if v < len(asm.V_mesh) else (np.nan,) * 3 for v in ends])
        one = R is not None and (L.prim is R.prim or getattr(L.prim, "twin", None) is R.prim)
        said = tuple(ends in s for s in (asm.fit_instead, asm.curve_instead, asm.lay_refused, asm.axis_back))
        left = (self._prim(L.prim), L.kind, L.sense)
        right = None if R is None else (self._prim(R.prim), R.kind, R.sense)
        rest = (bool(c.closed), bool(one), said)
        ahead = (P.tobytes(), own.tobytes(), left, right) + rest
        return ahead, None if R is None else (P[::-1].tobytes(), own[::-1].tobytes(), right, left) + rest

    def _turn(self, asm, c):
        """The border run the other way round, in the region graph alone: nothing has been made from it yet."""
        for r in {c.left, c.right}:
            for loop in asm.rg.region_loops[r]:
                loop[:] = [(cid, (not fwd) if cid == c.id else fwd) for cid, fwd in loop]
        c.verts = c.verts[::-1]
        c.left, c.right = c.right, c.left

    # ---- one build
    def seed(self, asm):
        """Before any edge is made, when every corner stands where its surfaces meet: takes over what the build before has of it."""
        from OCP.BRep import BRep_Builder, BRep_Tool
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
        from OCP.TopoDS import TopoDS, TopoDS_Compound
        from . import cad

        old = self.chains
        asm._chain_keys, asm._corner_ends = keys, ends = {}, collections.defaultdict(list)
        asm._taken, asm._taken_from, asm._taken_was, asm._carried = {}, {}, None, {}
        asm._raised, asm._raised_there = {}, {}
        found = {}          # border -> the border of the build before it is, the same way round
        for c in asm.rg.chains:
            two = self._keys_of(asm, c)
            if two is None:
                continue
            keys[c.id], back = two
            if old is not None:
                o = old.by_key.get(keys[c.id])
                if o is None and back is not None and keys[c.id] != back:
                    o = old.by_key.get(back)
                    if o is not None:
                        self._turn(asm, c)
                        keys[c.id] = back
                if o is not None:
                    found[c.id] = o
            ends[c.verts[0]].append((c.id, 0))
            ends[c.verts[-1]].append((c.id, 1))
        if old is None:
            return
        was = old.asm
        was._taken, was._taken_from, was._taken_was = {}, {}, None      # (it took from a build that is no longer needed)
        oc = was.rg.chains
        stands = {}         # corner -> the build before's corner that it is
        for v, here in ends.items():
            if any(cid not in found for cid, _ in here):
                continue
            there = {self._ends_were(old, found[cid])[e] for cid, e in here}
            if len(there) != 1:
                continue
            pv = there.pop()
            if sorted((found[cid], e) for cid, e in here) == sorted(old.ends[pv]):
                stands[v] = pv
        take = [c for c in asm.rg.chains if c.id in found and c.verts[0] in stands and c.verts[-1] in stands
                and oc[found[c.id]].edges and all(stands[v] in was._verts for v in (c.verts[0], c.verts[-1]))]
        self.counts["borders"] += len(keys)
        self.counts["faces"] += len(asm.regions)
        if not take:
            return
        # the faces that may stand: the same triangles, surface and side, all borders taken
        taken = {c.id for c in take}
        was_keys = cad._round_keys(was)
        # (only a face found valid as it stood: another is made again, as every round did)
        sound = {r for r in was.region_faces if was_keys.get(r) in cad._cache["sound"]}
        cand = {}
        for r, reg in enumerate(asm.regions):
            o = old.regions.get(_region_id(reg)) if len(reg.faces) else None
            if o is None or o not in sound:
                continue
            q = was.regions[o]
            if (self._prim(q.prim) != self._prim(reg.prim) or q.kind != reg.kind or q.sense != reg.sense or q.facet != reg.facet
                    or not _same_or_both_none(q.cut, reg.cut)):
                continue
            mine = [cid for loop in asm.rg.region_loops[r] for cid, _ in loop]
            theirs = [cid for loop in was.rg.region_loops[o] for cid, _ in loop]
            if all(cid in taken for cid in mine) and sorted(found[cid] for cid in mine) == sorted(theirs):
                cand[r] = o
        B, comp = BRep_Builder(), TopoDS_Compound()
        B.MakeCompound(comp)
        for o in cand.values():
            B.Add(comp, was.region_faces[o])
        for c in take:
            for e in oc[found[c.id]].edges:
                B.Add(comp, e)
        for pv in stands.values():
            if pv in was._verts:
                B.Add(comp, was._verts[pv])
        try:
            cp = BRepBuilderAPI_Copy(comp, False, False)

            def of(s):
                return cp.ModifiedShape(s).Oriented(s.Orientation())

            edges = {c.id: [TopoDS.Edge(of(e)) for e in oc[found[c.id]].edges] for c in take}
            verts = {v: TopoDS.Vertex(of(was._verts[pv])) for v, pv in stands.items() if pv in was._verts}
            faces = {r: TopoDS.Face(of(was.region_faces[o])) for r, o in cand.items()}
        except Exception as fault:      # (then this build makes everything itself)
            faults.caught(fault)
            return
        # (a corner has the tolerance it ended with only once the new borders are made, edges_made: judged by that, a border that
        # doesn't fit there passed. A straight border of a coarse cylinder came out as an arc, and both its faces failed)
        asm._ended = {}
        for v, pv in stands.items():
            asm.V[v] = was.V[pv]
            asm._ended[v] = was.vtol[pv], None, 0.0
            if v in verts:
                asm._ended[v] = was.vtol[pv], verts[v], BRep_Tool.Tolerance_s(verts[v])
                verts[v].TShape().Tolerance(max(cad.MIN_TOL, 1.5 * asm.vtol[v] + 1e-9))
        asm._verts.update(verts)
        for c in take:
            c.edges = edges[c.id]
            asm._seeded[id(c)] = c.edges
            if self._ends_were(old, found[c.id]) in was.laid_keys:
                asm.laid_keys.add((c.verts[0], c.verts[-1]))
        asm._raised_there = {c.id: was._raised.get(found[c.id], []) for c in take}
        asm._taken_from = {r: (f, cand[r]) for r, f in faces.items()}
        asm._taken_was = (was, was_keys)
        self.counts["borders taken"] += len(take)

    # A border also loosens its two corners, for the borders made after it (each by how far it ends from them). A taken one does the
    # same at its turn, so that a new border beside it is made as in a build from nothing: neither against the tolerance the corner
    # ended with (seed) nor against none of it.
    @staticmethod
    def corners(asm, chain):
        """The tolerances of a border's two corners, before it is made."""
        return [float(asm.vtol[v]) for v in (chain.verts[0], chain.verts[-1])] if chain.verts else []

    @classmethod
    def made(cls, asm, chain, was):
        """The border is made: what it loosened its corners to, None for one it left alone."""
        asm._raised[chain.id] = [t if t > t0 else None for t, t0 in zip(cls.corners(asm, chain), was)]

    def passed(self, asm, chain):
        from . import cad

        ts = asm._raised[chain.id] = asm._raised_there.get(chain.id, [])
        for v, t in zip((chain.verts[0], chain.verts[-1]), ts):
            if t is not None and t > asm.vtol[v]:
                asm.vtol[v] = t
                asm.B.UpdateVertex(asm.vertex(v), max(cad.MIN_TOL, 1.5 * t + 1e-9))

    @staticmethod
    def _ends_were(old, cid):
        v = old.asm.rg.chains[cid].verts
        return v[0], v[-1]

    def quiet(self, asm, borders):
        """Whether these borders at one corner were all taken: they were looked at together in the build before, and stood."""
        return all(asm._seeded.get(id(c)) is c.edges for c, _ in borders)

    def edges_made(self, asm):
        """Every border has its edges: which faces are taken is settled, and a taken border loses its curve on a face that isn't."""
        from OCP.BRep import BRep_Tool

        for v, (t, vertex, own) in getattr(asm, "_ended", {}).items():
            if vertex is not None and asm._verts.get(v) is not vertex:
                continue        # (moved by this build's own look at it: another corner, with borders all made anew)
            asm.vtol[v] = max(asm.vtol[v], t)
            if vertex is not None:
                asm.B.UpdateVertex(vertex, own)     # (it only ever raises)
        chains = asm.rg.chains
        for r, (f, _) in asm._taken_from.items():
            if all(asm._seeded.get(id(chains[cid])) is chains[cid].edges for loop in asm.rg.region_loops[r] for cid, _ in loop):
                asm._taken[r] = f
        for c in chains:
            if asm._seeded.get(id(c)) is not c.edges or c.left < 0:
                continue
            sides = [r for r in (c.left, c.right) if r >= 0]
            if all(r in asm._taken for r in sides):
                continue
            stay = [BRep_Tool.Surface_s(asm._taken[r]) for r in sides if r in asm._taken]
            for e in c.edges:
                _only_curves_on(e, stay)
        self.counts["faces taken"] += len(asm._taken)

    def face_for(self, asm, r):
        return asm._taken.get(r)

    def capture(self, asm, faces):
        """The build is what the next one takes from. It is kept as it is, not copied: the next takes copies, when it knows what."""
        if keptcheck.ON and asm._taken:
            _taken_afresh(asm)
        self.chains = _Built(asm)

    def settle(self, asm, faces, how):
        """how(faces), the engine's settling, over the faces built anew alone, the taken faces' own curves put aside meanwhile."""
        from OCP.BRep import BRep_Tool

        taken = asm._taken
        if not taken:
            how(faces)
            return
        aside = []
        for c in asm.rg.chains:
            sides = [r for r in (c.left, c.right) if r >= 0]
            stay = [r for r in sides if r in taken]
            if len(stay) != 1 or len(sides) != 2 or asm.region_faces.get(sides[0]) is None or asm.region_faces.get(sides[1]) is None:
                continue
            mine = BRep_Tool.Surface_s(taken[stay[0]])
            if mine == BRep_Tool.Surface_s(asm.region_faces[sides[0] if sides[1] == stay[0] else sides[1]]):
                continue        # (one curve for both: _as_it_was looks whether it changed)
            for e in c.edges:
                aside.append((e, BRep_Tool.Tolerance_s(e), _without_curves_on(e, mine)))
        new = [f for r, f in asm.region_faces.items() if r not in taken]
        try:
            if new:
                how(new)
        finally:
            for e, tol, curves in aside:
                for q in curves:
                    e.TShape().ChangeCurves().Append(q)
                asm.B.UpdateEdge(e, tol)        # (it only ever raises)
        self._carry(asm)

    def _carry(self, asm):
        """A taken face whose curves are as they were carries the key of the face it was copied from."""
        was, was_keys = asm._taken_was
        chains = asm.rg.chains
        asm._carried = {}
        for r, f in asm._taken.items():
            o = asm._taken_from[r][1]
            beside = any(q not in asm._taken for loop in asm.rg.region_loops[r] for cid, _ in loop
                         for q in (chains[cid].left, chains[cid].right) if q >= 0)
            if not beside or _as_it_was(f, was.region_faces[o]):
                asm._carried[r] = was_keys[o]
            else:
                self.counts["faces taken and changed"] += 1

    def settled_again(self, asm, regions):
        """These regions' faces were settled once more on their own: they and those beside them have no key any more."""
        chains = asm.rg.chains
        for r in regions:
            for q in {r} | {q for loop in asm.rg.region_loops[r] for cid, _ in loop for q in (chains[cid].left, chains[cid].right)}:
                asm._carried.pop(q, None)

    def key(self, asm, r, f):
        from . import cad
        k = asm._carried.get(r)
        return cad._face_key(f) if k is None else k


class Judged:
    """What the check against the mesh (cad._inaccurate_regions) found of each region, kept from one build round to the next.

    A region's points are drawn from streams of its own (DESIGN_FAR_OWN), those on its face by the face's key and those on the mesh
    by its triangles, and measured to the mesh, which never changes, and to the shape, of which only the face itself and those
    beside it come near. So the answer is kept by the region's triangles, its face's key and the keys of all faces beside it, those
    that touch it at a corner alone too (a face with the same bytes was once judged otherwise, in 2,178 cases, when a neighbour had
    changed). Kept are only regions that passed: their counts, which the rule for the whole shell adds up, the farthest point past
    near of a face that isn't simple (the second look's witness), and the places let through."""

    def __init__(self, store, labels, F, keys, measured, limits):
        import hashlib
        from scipy import sparse

        lab = np.asarray(labels, dtype=np.int64)
        self.store, self.m = store, int(lab.max(initial=-1)) + 1
        at = np.repeat(lab, 3)
        on = at >= 0
        verts = np.asarray(F).reshape(-1)[on]
        A = sparse.csr_matrix((np.ones(len(verts), dtype=np.int32), (at[on], verts)), shape=(self.m, int(np.max(F, initial=0)) + 1))
        N = (A @ A.T).tocsr()
        order = np.argsort(lab, kind="stable")
        sl = lab[order]
        inside = set(measured)
        self.at = {}
        for r in measured:
            mine = order[np.searchsorted(sl, r):np.searchsorted(sl, r, side="right")]
            beside = sorted(keys[int(q)] if int(q) in inside else (b"", 0) for q in N.indices[N.indptr[r]:N.indptr[r + 1]] if q != r)
            self.at[r] = (hashlib.blake2b(mine.astype(np.int64).tobytes(), digest_size=16).digest(), keys[r], tuple(beside), limits)
        self.known = {r: store[k] for r, k in self.at.items() if k in store}
        if len(self.known) == len(self.at) and self.known:
            self.known.popitem()        # (one is always asked: the check needs a point to measure)
        self.sums = {r: {} for r in self.at if r not in self.known}

    def asked_only(self, items, SF, owner, own_region, meshed_from):
        """The measured faces and their triangles without those already judged."""
        ask = [i for i, (r, _) in enumerate(items) if r not in self.known]
        new = np.full(len(items), -1, dtype=np.int64)
        new[ask] = np.arange(len(ask))
        t = new[owner] >= 0
        return ([items[i] for i in ask], SF[t], new[owner[t]], own_region[t],
                None if meshed_from is None else {int(new[i]): f for i, f in meshed_from.items() if new[i] >= 0})

    def whole(self, side, reg_of, w, n_near, n_far_w):
        """The points past near and past far of every region, those already judged with what they had then, and all points."""
        def full(x):
            return np.r_[x, np.zeros(max(self.m - len(x), 0))]
        near, far = full(n_near), full(n_far_w)
        points = full(np.bincount(reg_of, weights=w)) if len(reg_of) else np.zeros(self.m)
        for r, s in self.sums.items():
            s[side] = float(points[r]), float(near[r]), float(far[r])
        for r, (sums, _, _) in self.known.items():
            points[r], near[r], far[r] = sums.get(side, (0.0, 0.0, 0.0))
        return near, far, float(points.sum())

    def keep(self, out, witnesses, let):
        for r, s in self.sums.items():
            if r not in out:
                self.store[self.at[r]] = s, witnesses.get(r), [dict(q) for q in let if q["region"] == r]

    def let_through(self, out):
        return [dict(q, region=int(r)) for r, (_, _, let) in sorted(self.known.items()) if r not in out for q in let]

    def witnesses(self):
        return {int(r): w for r, (_, w, _) in sorted(self.known.items()) if w is not None}


def _taken_afresh(asm):
    """(MM_S2C_KEPT_CHECK) The build made once more from nothing, on the same regions: each face taken over must have its borders where
    that build puts them. The verdicts on such a face are asked again by stores of their own; this asks for the face itself."""
    import copy

    from . import cad
    from .topology import RegionGraph

    rg = RegionGraph(asm.V_mesh, asm.rg.F, asm.rg.labels, asm.rg.topo)
    new = cad.CADAssembler(asm.V_mesh, rg, [copy.copy(q) for q in asm.regions], asm.tol)
    for k in ("touch", "horn_floor", "edge_limit"):
        setattr(new, k, getattr(asm, k))
    for k in ("fit_instead", "curve_instead", "lay_refused", "axis_back"):
        setattr(new, k, set(getattr(asm, k)))
    new.axis_acted = {}
    said = cad._NEAR_AXIS_ACTS[:], cad._AXIS_READINGS[:]
    kept = {k: v.copy() for k, v in cad._cache.items()}
    cad._cache_clear()
    try:
        new.build()
    finally:
        cad._cache_clear()
        for k, v in kept.items():
            cad._cache.setdefault(k, type(v)()).update(v)
        cad._NEAR_AXIS_ACTS[:], cad._AXIS_READINGS[:] = said
    near = SAME_PLACE * asm.ext
    for r in asm._taken:
        A, B = _borders_run(asm, r), _borders_run(new, r)
        off = np.inf
        if r in new.region_faces and len(A) == len(B):
            off = max((min((_apart(P, Q) for name, Q in B if name == was), default=np.inf) for was, P in A), default=0.0)
        keptcheck.same("faces taken over from the build before", "in its place", "in its place" if off <= near else f"{off:.3g} off", f"region {r}")


def _borders_run(asm, r):
    """Each border of a region: its name (its end corners and how many corners it has) and points along its edges."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    out = []
    for loop in asm.rg.region_loops[r]:
        for cid, _ in loop:
            c, P = asm.rg.chains[cid], []
            for e in c.edges:
                a = BRepAdaptor_Curve(e)
                P += [a.Value(float(t)).Coord() for t in np.linspace(a.FirstParameter(), a.LastParameter(), 9)]
            out.append(((frozenset((c.verts[0], c.verts[-1])), len(c.verts)), np.array(P).reshape(-1, 3)))
    return out


def _apart(P, Q):
    """How far the points of two borders lie apart, whichever way each runs."""
    if P.shape != Q.shape:
        return np.inf
    return min(float(np.abs(P - Q).max()), float(np.abs(P - Q[::-1]).max())) if len(P) else 0.0


def _only_curves_on(edge, surfaces):
    """Leaves an edge its 3D curve and its curves on these surfaces."""
    curves = edge.TShape().ChangeCurves()
    every = list(curves)
    keep = [q for q in every if q.IsCurve3D() or (q.IsCurveOnSurface() and any(q.Surface() == s for s in surfaces))]
    if len(keep) < len(every):
        curves.Clear()
        for q in keep:
            curves.Append(q)


def _without_curves_on(edge, surface):
    """Takes an edge's curves on this surface off it, and returns them."""
    curves = edge.TShape().ChangeCurves()
    every = list(curves)
    off = [q for q in every if q.IsCurveOnSurface() and q.Surface() == surface]
    if off:
        curves.Clear()
        for q in every:
            if not (q.IsCurveOnSurface() and q.Surface() == surface):
                curves.Append(q)
    return off


def _as_it_was(face, before):
    """Whether a copied face has the very curves on its surface that the face it was copied from has, and no edge a smaller tolerance."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    a, b = TopExp_Explorer(face, TopAbs_EDGE), TopExp_Explorer(before, TopAbs_EDGE)
    while a.More() and b.More():
        e, g = TopoDS.Edge(a.Current()), TopoDS.Edge(b.Current())
        if BRep_Tool.Tolerance_s(e) < BRep_Tool.Tolerance_s(g):
            return False
        p, q = BRep_Tool.CurveOnSurface_s(e, face, 0.0, 0.0), BRep_Tool.CurveOnSurface_s(g, before, 0.0, 0.0)
        if (p is None) != (q is None) or (p is not None and not p == q):
            return False
        a.Next()
        b.Next()
    return not (a.More() or b.More())
