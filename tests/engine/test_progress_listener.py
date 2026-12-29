"""The user hears each step of a long stage as it starts."""
from mms2c import progress


def test_a_listener_hears_each_step_with_what_it_is_within():
    heard = []
    progress.listen(heard.append)
    try:
        progress.within("body 2 of 5")
        progress.step("finding screw threads")
        progress.within("")
        progress.step("finding fillets")
    finally:
        progress.listen(None)
    assert heard == ["body 2 of 5: finding screw threads", "finding fillets"]


def test_steps_are_quiet_without_a_listener():
    progress.listen(None)
    progress.step("finding fillets")
    assert progress.current()[0] == "finding fillets"
