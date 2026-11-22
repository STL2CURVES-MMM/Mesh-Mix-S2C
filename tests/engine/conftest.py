"""Puts engine/ on the path so `import mmm` and `import mms2c` work under pytest from
the repository root, the way they do for the app's engine process (both packages sit in
engine/, which is also where the engine starts the child processes of its rival conversions)."""
import os
import sys

ENGINE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "engine")
if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)

import pytest


@pytest.fixture(autouse=True)
def _no_faults_from_other_tests():
    """A test may plant a bug on purpose (test_converter_faults_are_not_blamed_on_the_file); the next test mustn't
    find it on its own result. Under MM_S2C_STRICT=1 it was raised again there and failed six later tests. The same
    reset as the private suite's tests/mmm/conftest.py."""
    from mmm import faults

    faults.reset()
    yield
    faults.reset()
