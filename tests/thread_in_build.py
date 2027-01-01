"""The built engine places a screw thread: a made M8 bolt goes through the packed engine as the app converts it.

  python tests/thread_in_build.py ENGINE [OUT_DIR]

A thread is taken out of the mesh with manifold3d and put back from its numbers (engine/mms2c/placed.py). Where a package
or one of the engine's own modules is missing from a build, nothing fails: the thread is built face by face, slower and
with looser edges. So the build is asked for the placed thread itself, and for its name in the STEP file.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import manifold3d as m3
import numpy as np

LEAD, CREST = 1.25, 4.0                         # an M8 x 1.25, in mm
ROOT = CREST - 5 / 8 * LEAD * math.sqrt(3) / 2
PROFILE = ((0, ROOT), (5 / 16, CREST), (7 / 16, CREST), (3 / 4, ROOT))      # one turn's corners: height in leads, radius
FLATS = 48                                      # a turn


def rod(z0, z1):
    """The threaded rod between two heights: the profile's corners carried along the helix, both ends closed, and cut square."""
    N, V, F = (math.ceil((z1 - z0) / LEAD) + 3) * FLATS, [], []
    at = {}
    for i, (h, r) in enumerate(PROFILE):
        for j in range(N + 1 + (FLATS if i == 0 else 0)):
            at[i, j] = len(V)
            a = 2 * math.pi * j / FLATS
            V.append((r * math.cos(a), r * math.sin(a), z0 + LEAD * (h - 2 + j / FLATS)))
    for i in range(4):
        for j in range(N):
            c, d = (at[i + 1, j], at[i + 1, j + 1]) if i < 3 else (at[0, j + FLATS], at[0, j + FLATS + 1])
            F += [(at[i, j], at[i, j + 1], d), (at[i, j], d, c)]
    for j0, way in ((0, 1), (N, -1)):
        V.append((0, 0, z0 + LEAD * (j0 / FLATS - 1.5)))
        A, ring = len(V) - 1, [at[i, j0] for i in range(4)] + [at[0, j0 + FLATS]]
        F += [t[::way] for t in [(A, a, b) for a, b in zip(ring, ring[1:])] + [(A, at[0, j + 1], at[0, j]) for j in range(j0, j0 + FLATS)]]
    return m3.Manifold(m3.Mesh64(vert_properties=np.array(V, float), tri_verts=np.array(F, np.uint64))) ^ tube(20, z0, z1)


def tube(r, z0, z1, top=None):
    return m3.Manifold.cylinder(z1 - z0, r, r if top is None else top, 96).translate((0, 0, z0))


def write_stl(path, m):
    q = m.to_mesh64()
    T = np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts).astype(np.int64)]
    d = np.zeros(len(T), dtype=[("n", "<f4", 3), ("t", "<f4", (3, 3)), ("a", "<u2")])
    d["t"] = T
    path.write_bytes(b"\0" * 80 + np.uint32(len(T)).tobytes() + d.tobytes())


def main():
    engine = sys.argv[1]
    out = Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="thread-")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    mesh, step = out / "bolt.stl", out / "bolt.step"
    # a head, 6 mm of thread, a chamfer at the tip
    write_stl(mesh, (rod(0, 6) ^ (tube(5, -1, 4.1) + tube(5, 4, 7, 2))) + tube(7, -3, 0))
    r = subprocess.run([engine, "convert", str(mesh), "-o", str(step), "--json", "--preset", "cad"], capture_output=True, text=True, encoding="utf-8")
    events = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
    result = next((e for e in events if e["event"] == "result"), {})
    names = step.read_bytes().count(b"'M8 x 1.25 ") if step.exists() else 0
    ok = r.returncode == 0 and result.get("sound") and result.get("placed_threads") == ["M8 x 1.25, right-hand, outside, 6 mm long"] and names >= 3
    print(f"{'PASS' if ok else 'FAIL'}  placed: {result.get('placed_threads')}, {result.get('faces')} faces, {names} of them named, {result.get('seconds')} s")
    if not ok:
        print(*(e["message"] for e in events if e.get("message")), r.stderr[-3000:], sep="\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
