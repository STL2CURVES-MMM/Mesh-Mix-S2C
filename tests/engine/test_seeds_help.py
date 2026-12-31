"""EFF_SEEDS_HELP (2026-12-30, mmm/cad.py Segmenter._seeds_ahead, lend_a_hand): while the main process waits for a seed's answer it solves a later seed itself, on a copy of the
segmenter as a worker holds it. The segmentation is the plain loops', with two workers and with six; and it does lend a hand."""
import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import pytest

import test_seeds_ahead as seeds
from mms2c import workers
from mmm import cad
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)


@pytest.mark.parametrize("n", [2, 6])
def test_the_segmentation_is_the_plain_loops(n, monkeypatch):
    monkeypatch.setenv("DESIGN_TIERS", "0")
    seeds._fresh_workers()
    monkeypatch.setattr(workers, "WORKERS", n)
    monkeypatch.setattr(workers, "_free_memory", lambda: None)
    monkeypatch.setattr(cad, "SEEDS_AHEAD_MIN", 8)
    monkeypatch.setattr(cad, "CLAIM_POOL_SEEDS", 8)
    sh = seeds._wave_holed()
    plain = seeds._segmented(sh, False, monkeypatch)
    here = []
    monkeypatch.setattr(cad, "_SEEDS_HELP", True)
    counted = workers.load
    monkeypatch.setattr(workers, "load", lambda key: here.append(1) or counted(key))
    try:
        got = seeds._segmented(sh, True, monkeypatch)
        if not workers.same_numbers(workers.get()):
            pytest.skip("numpy was loaded before the engine here, so the workers' last digits differ")
        assert got._seg_hash() == plain._seg_hash()
        assert bool(here) == (n <= cad.SEEDS_HELP_TO)        # (this process read the shared segmenter: it lent a hand, with two workers and not with six)
        assert not [k for k in workers._loaded if "stl2curves" in str(k)]       # (and gave the copy back)
    finally:
        workers.stop()


def test_a_question_put_to_the_segmenter_does_not_keep_its_seeds_at_home(monkeypatch, capfd):
    """EFF_SEEDS_ASKED: merged._segment hands the segmenter a function to ask once our surfaces are marked (ask_first). It can't be pickled, and with it the whole segmenter
    couldn't: the seeds of every such pass were solved on one core, without a word."""
    monkeypatch.setenv("DESIGN_TIERS", "0")
    seeds._fresh_workers()
    monkeypatch.setattr(workers, "WORKERS", 2)
    monkeypatch.setattr(workers, "_free_memory", lambda: None)
    monkeypatch.setattr(cad, "SEEDS_AHEAD_MIN", 8)
    monkeypatch.setattr(cad, "CLAIM_POOL_SEEDS", 8)
    monkeypatch.setattr(cad, "_SEEDS_LOG", True)
    run = cad.Segmenter.run

    def asked(self):
        self.ask_first = lambda seg: False
        run(self)
    monkeypatch.setattr(cad.Segmenter, "run", asked)
    sh = seeds._wave_holed()
    try:
        got = []
        for on in (False, True):
            monkeypatch.setattr(cad, "_SEEDS_ASKED", on)
            got.append(seeds._segmented(sh, True, monkeypatch)._seg_hash())
            if not workers.same_numbers(workers.get()):
                pytest.skip("numpy was loaded before the engine here, so the workers' last digits differ")
            said = capfd.readouterr().out
            assert ("EFF seeds, main: ahead" in said) == on
            assert ("can't be handed over" in said) != on
        assert got[0] == got[1]
    finally:
        workers.stop()
