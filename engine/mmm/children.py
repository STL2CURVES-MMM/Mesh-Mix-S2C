"""The flags the engine starts itself with, for a built program's entry point.

A built (frozen) program has no interpreter to run a child with, so the engine starts the program itself with a flag:
meshguard's watched mesher with --mesh-child, remesh_guard's remesher with --remesh-child. The program's entry point must
hand each such flag to its child before anything else. The installed 3.0.0 program handled --remesh-child and not
--mesh-child: every meshing and wire check then ran unwatched, and every report said so
(2026-12-01). An entry point that calls run() first handles every flag listed here, and
tests/engine/test_child_flags.py checks that every flag the engine starts itself with is listed.

Written 2026-12-01 for the merged engine (not part of Manifold Mesh Mix as published).
"""
import sys


def _mesh_child(argv):
    from .meshguard import child_main
    child_main(argv)


def _remesh_child(argv):
    from .remesh_guard import child_main
    child_main(argv)


FLAGS = {"--mesh-child": _mesh_child, "--remesh-child": _remesh_child}   # flag -> the child it starts, given the arguments after it


def run(argv=None):
    """For a built program's entry point, before anything else: when started as one of the engine's children, run that
    child and exit; otherwise return and let the program go on. Usage: `from mms2c.children import run; run()`."""
    argv = sys.argv if argv is None else argv
    if len(argv) > 1 and argv[1] in FLAGS:
        FLAGS[argv[1]](argv[2:])
        sys.exit(0)
