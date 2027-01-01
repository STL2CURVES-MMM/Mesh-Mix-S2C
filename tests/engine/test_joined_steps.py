"""The steps shared out on 2026-12-30 all together (review w17, the join): what one of them leaves on the segmenter, in the workers or with the pool mustn't change what the next
one gives. All on against all off, with this process alone, with two workers (where it lends a hand) and with six."""
import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import numpy as np
import pytest

import test_seeds_kept as kept
from mms2c import features, workers
from mmm import cad, fitting, keptcheck, seedkeep
from test_seeds_kept import nothing_kept, pool  # noqa: F401
from test_seeds_ahead import _part, _wave_holed
from oldway import SWITCHES, old_way  # noqa: F401  (each test turns the switches on itself)


def _all_on(monkeypatch):
    import importlib
    for module, names in SWITCHES.items():
        for name in names.split():
            monkeypatch.setattr(importlib.import_module(module if module.startswith("mmm.") else "mms2c." + module), name, True)
    monkeypatch.setattr(importlib.import_module("mms2c.cylinderlook"), "LOOK", 1)
    if not getattr(fitting.Cylinder.fit, "__closure__", None):      # (EFF_FIT_ONCE wraps the fits as the module loads)
        for cls in fitting.CURVED:
            monkeypatch.setattr(cls, "fit", fitting._fit_once(cls))


def _features(sh):
    return [(f.kind, np.asarray(f.facets), f.convex, f.model) for f in features.analyze(np.asarray(sh.V, float), np.asarray(sh.F))[1]]


@pytest.mark.parametrize("n", [1, 2, 6])
def test_all_together_give_what_none_gives(n, pool, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DESIGN_TIERS", "0")
    shapes = _part(), _wave_holed()
    old = [(_features(sh), kept.segmented(sh, monkeypatch)) for sh in shapes]
    _all_on(monkeypatch)
    monkeypatch.setattr(features, "FEWER_FACETS", 1)
    pool(n)
    if n > 1 and not workers.same_numbers(workers.get()):
        pytest.skip("the workers' last digits differ here")
    for sh, (found, seg) in zip(shapes, old):
        assert keptcheck.differs(found, _features(sh)) is None
        for _ in range(2):          # (the second time most seeds are kept ones, a lent hand's among them)
            kept.same(kept.segmented(sh, monkeypatch, ahead=n > 1), seg)
    assert seedkeep.counted.of["found"] > 20


@pytest.mark.parametrize("n", [1, 2, 6])
def test_a_text_file_gives_the_same_too(n, pool, monkeypatch):  # noqa: F811
    """How a file wrote its numbers is known to the main process; the shapes above are 32-bit numbers, which say so themselves."""
    from mmm import precision
    monkeypatch.setenv("DESIGN_TIERS", "0")
    sh = _part()
    sh.V = np.round(np.asarray(sh.V, float), 5)
    was = list(precision._FILE)
    precision.set_file(precision.read_file(sh.V[sh.F].reshape(-1, 3), tris=np.arange(3 * len(sh.F)).reshape(-1, 3)))
    try:
        assert not precision.file_writer().values32
        old = _features(sh), kept.segmented(sh, monkeypatch)
        _all_on(monkeypatch)
        monkeypatch.setattr(features, "FEWER_FACETS", 1)
        pool(n)
        for _ in range(2):
            assert keptcheck.differs(old[0], _features(sh)) is None
            kept.same(kept.segmented(sh, monkeypatch, ahead=n > 1), old[1])
    finally:
        precision._FILE[:] = was


def test_what_other_steps_keep_on_a_segmenter_hides_no_kept_seed(monkeypatch):
    """A flat group's scratch, the corners' uses and the body's name are made when first wanted, before one loop and after another: the segmenter is the same."""
    monkeypatch.setenv("DESIGN_TIERS", "0")
    seg = kept.segmented(_part(), monkeypatch)[0]
    for name in ("_strip_scratch", "_corner_uses", "_vertex_degree", "_turned_body", "_axes_whole"):
        seg.__dict__.pop(name, None)
    was = seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED)
    seg._strip_scratch = np.zeros(len(seg.F), bool)
    seg._corner_uses = seg._vertex_degree = np.bincount(seg.F.ravel())
    seg._turned_body, seg._axes_whole = b"x", (3, 3)
    assert seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED) == was


def test_the_claim_is_made_here_where_the_workers_round_otherwise(monkeypatch):
    """_seeds_ahead refuses such workers, and the older claim loop it then falls back to took them without asking, and could not hand over a segmenter with a question on it."""
    monkeypatch.setenv("DESIGN_TIERS", "0")
    sh = _part()
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 1e-3, cad.NULL)
    seg.ask_first = lambda seg: False
    asked = []
    monkeypatch.setattr(cad, "CLAIM_POOL_SEEDS", 1)
    monkeypatch.setattr(workers, "start", lambda n: None)
    monkeypatch.setattr(workers, "get", lambda wait=True: object())
    monkeypatch.setattr(workers, "same_numbers", lambda pool: asked.append(1))
    n = len(seg.F)
    assert seg._claim_pass(range(n), np.arange(n), np.arange(n + 1)) is False and asked
    ctx = {k: v for k, v in seg.__dict__.items() if k not in cad._CLAIM_NOT_SHARED}
    assert "ask_first" not in ctx


def test_a_worker_lets_go_of_what_another_stage_kept(monkeypatch):
    """Regions and fits of the front, neighbour lists and the segmenter's arrays: each step kept its own in every worker to the end, together twice what is reckoned for one."""
    from mms2c import seedturns
    monkeypatch.setattr(workers, "memo", {"fillets": 1})
    monkeypatch.setattr(workers, "_loaded", {"mesh": 1})
    monkeypatch.setattr(workers, "_stage", ["front"])
    monkeypatch.setattr(seedturns, "_mine", {"key": 1, "regions": {}})
    workers.at("front")
    assert workers.memo and workers._loaded and seedturns._mine
    workers.at("segmentation")
    assert not workers.memo and not workers._loaded and not seedturns._mine


def test_a_kept_fit_is_small_and_the_same(monkeypatch):
    """A fit is kept under a name of 16 bytes and as bytes: every one of 50,000 on a large part goes to every worker."""
    seen, one = [], features._tube_through
    monkeypatch.setattr(features, "_tube_through", lambda region, near, pts: (seen.append((region, list(near), one(region, near, pts))), seen[-1][2])[1])
    _features(_wave_holed())
    if not seen:
        pytest.skip("no neighbourhood was fitted")
    for region, near, fit in seen:
        kept_ = region.tube_fits[features._fit_name(near)]
        assert len(kept_) < 1000 and keptcheck.differs(__import__("pickle").loads(kept_), fit) is None
    assert features._fit_name([1, 2]) != features._fit_name([2, 1])
