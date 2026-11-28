"""The workers are sized by the memory a program can still have. Linux counts the files it has cached as used and
gives them up when asked, so the figure for unused memory alone (SC_AVPHYS_PAGES) is near nothing on a machine that
has run a while, and going by it the engine gave itself one worker or none (seen on a 4-core test machine,
2026-11-27)."""
import os

import pytest

from mms2c import workers


@pytest.mark.skipif(not os.path.exists("/proc/meminfo"), reason="Linux's own account of its memory")
def test_on_linux_the_free_memory_is_what_a_program_can_have(monkeypatch):
    def unused(name):
        raise AssertionError("the unused figure was asked, though /proc/meminfo gives the available one")

    with open("/proc/meminfo", encoding="ascii") as f:
        available = next(int(line.split()[1]) * 1024 for line in f if line.startswith("MemAvailable:"))
    monkeypatch.setattr(os, "sysconf", unused)
    free = workers._free_memory()
    assert free is not None and abs(free - available) < 0.2 * available


def test_the_free_memory_is_a_number_or_unknown():
    free = workers._free_memory()
    assert free is None or free > 0
