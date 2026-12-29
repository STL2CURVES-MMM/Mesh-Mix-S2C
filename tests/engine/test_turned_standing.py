"""The nine turned switches and the second look's early stop stand on as one table: a plain run has them all, and "0" on DESIGN_TURNED_LIMIT, which the others act through, is the way back."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NINE = ["LIMIT", "PROFILE", "EXACT", "FOOT", "PIECES", "PIECES_FREE", "GUARD", "FREEFORM", "LOOK"]


def _child(env):
    """the switches as a fresh program's back end reads them, with only ``env`` set of the engine's own"""
    e = {k: v for k, v in os.environ.items() if not k.startswith(("DESIGN_", "EFF_", "MM_S2C_"))}
    e.update(env, PYTHONPATH=os.path.join(ROOT, "engine"))
    code = ("import mms2c; from mmm import cad, sweep; "
            "print(*[int(x) for x in (sweep.TURNED_LIMIT, sweep.TURNED_PROFILE, sweep.TURNED_EXACT, sweep.TURNED_LOOK, cad._TURNED_LIMIT, cad._TURNED_PROFILE, cad._TURNED_EXACT, cad._TURNED_FOOT, "
            "cad._TURNED_PIECES, cad._TURNED_PIECES_FREE, cad._TURNED_GUARD, cad._TURNED_FREEFORM, cad._TURNED_LOOK, cad._LOOK_STOP)])")
    r = subprocess.run([sys.executable, "-s", "-c", code], env=e, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return [int(x) for x in r.stdout.strip().splitlines()[-1].split()]


def test_all_ten_stand_on():
    import mms2c
    assert all(mms2c.STANDING["DESIGN_TURNED_" + n] == "1" for n in NINE) and mms2c.STANDING["EFF_LOOK_STOP"] == "1"
    assert _child({}) == [1] * 14


def test_a_users_own_0_wins():
    x = _child({"DESIGN_TURNED_LIMIT": "0"})
    assert x[0] == x[4] == 0 and sum(x) == 12
    assert _child({"EFF_LOOK_STOP": "0"}) == [1] * 13 + [0]
