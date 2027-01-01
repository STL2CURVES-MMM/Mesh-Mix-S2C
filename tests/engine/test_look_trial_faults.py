"""The second look's trial builds (2026-12-17): a trial whose shape is thrown away must not add its failures to the
user's summary (test part 6 read 75 failed faces where the kept shape had 21), and a trial that is kept must count its own.
summary_words already leaves out every phase named 'trial:...'; rename_phase moves the kept trial's events to a
counted phase. Events are put in the record by hand; no mesh is built."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import faultlog  # noqa: E402


def _record(kept):
    faultlog.begin("in.stl", "out.step")
    faultlog.part(0)
    faultlog.attempt_begin("cad")
    faultlog.build_begin(0, 100, 0.01)
    b = faultlog._build()
    b["events"].append({"phase": "round 1", "region": 1, "stages": ["invalid"]})
    faultlog.phase("trial: second look, all witnesses")
    b["events"] += [{"phase": "trial: second look, all witnesses", "region": r, "stages": ["invalid"]} for r in (2, 3, 4)]
    if kept:
        faultlog.rename_phase("trial: second look, all witnesses", "second look: the kept trial")
    return faultlog.summary_words()


def test_a_thrown_away_trial_adds_nothing_to_the_summary():
    assert _record(False).startswith("1 face(s) failed")


def test_a_kept_trial_counts_its_own_failures():
    assert _record(True).startswith("4 face(s) failed")
