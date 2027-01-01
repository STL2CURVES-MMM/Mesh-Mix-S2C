"""Manifold Mesh Mix conversion engine."""
# Modified 2026-11-27 for Mesh Mix-S2C: mms2c is imported first. Its __init__ sets the standing engine settings and
# pins the BLAS kernel, and this package's modules read those settings as they are imported. Here the two packages sit
# side by side, so without this line the app's engine (mmm_engine.py, mmm/cli.py) and the tests, which import mmm
# directly, ran with none of the standing settings.
import mms2c  # noqa: F401
__version__ = "5.0.0-test.2"


def build_id():
    """The commit the engine was built from (written into _build.py when it
    is frozen; read from git when it runs from the source tree), or ''."""
    try:
        from ._build import BUILD

        if BUILD:
            return BUILD
    except ImportError:
        pass
    try:
        import os
        import subprocess

        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=os.path.dirname(__file__),
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:  # not engine work: a label for reports
        return ""
