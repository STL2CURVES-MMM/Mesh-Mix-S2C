"""Puts engine/ on the path so `import mmm` and `import mms2c` work under pytest from
the repository root, the way they do for the app's engine process (both packages sit in
engine/), and in the processes a test starts. What one test leaves behind is cleared for the next."""
import os
import sys

import pytest

ENGINE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "engine")
if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)
# (strict: a programming error that one of the engine's fallbacks catches fails the test, also in the processes a test starts)
os.environ["MM_S2C_STRICT"] = "1"
os.environ["PYTHONPATH"] = os.pathsep.join([ENGINE] + [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p])


@pytest.fixture(autouse=True)
def _nothing_from_other_tests():
    """A test may plant a bug on purpose (faults), and one that loads a mesh file keeps its writer's reading for that
    conversion (precision.set_file): the next test mustn't find either."""
    from mmm import faults, precision

    faults.reset()
    precision.set_file(None, pin=False)
    yield
    faults.reset()
    precision.set_file(None, pin=False)
