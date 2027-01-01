"""For the tests of the steps shared out on 2026-12-30: each holds the new way against the old one and turns the new one on itself. The switches stand on since they were joined,
so a test that says nothing would hold the new way against itself. `from oldway import old_way` in a test file puts them all off, in this process, before each of its tests."""
import pytest

SWITCHES = {
    "seedturns": "ON", "axesahead": "ON", "fillets": "LARGE SHARED", "cylinderlook": "STEPS", "pipes": "PIPES_KEPT SPINE_SUMS", "blends": "FREEFORM_SHARED ROLLED_ONCE BLENDS_LARGE",
    "freeform": "BENDING_KEPT", "features": "MERGE_OUTLINE", "bodies": "AT_ONCE", "workers": "SAY_REFUSED READING_SHARED",
    "mmm.piecework": "JOINS JUDGE CELLS CLAIM LOOSE TURNED", "mmm.cad": "_TURNED_KEPT CLAIM_NEAR _SEEDS_ASKED _SEEDS_HELP _AXES_GROW _STRIP_SCRATCH", "mmm.fitting": "FIT_LEAN FIT_ONCE",
    "mmm.stated": "PROFILE_CELLS", "mmm.planar": "FLATS_KEPT", "mmm.seedkeep": "ON", "mmm.calmtrial": "ON"}


@pytest.fixture(autouse=True)
def old_way(monkeypatch):
    import importlib
    import mms2c  # noqa: F401  (first: it says which kernel numpy runs on)
    for module, names in SWITCHES.items():
        m = importlib.import_module(module if module.startswith("mmm.") else "mms2c." + module)
        for name in names.split():
            assert isinstance(getattr(m, name), bool), (module, name)       # (a switch renamed would be left on without a word)
            monkeypatch.setattr(m, name, False)
    monkeypatch.setattr(importlib.import_module("mms2c.cylinderlook"), "LOOK", 0)
