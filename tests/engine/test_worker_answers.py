"""workers.answers: the workers' answers in order, waited for as long as any come back; what is late or failed is the caller's to do, and nothing is left queued."""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from mms2c import workers
from mmm import faults


@pytest.fixture
def given_up(monkeypatch):
    seen = []
    monkeypatch.setattr(workers, "abandoned", lambda: seen.append(1))
    return seen


@pytest.fixture
def free():
    """Set at the end, so that a stuck job of a test ends with it."""
    e = threading.Event()
    yield e
    e.set()


def test_in_the_jobs_order_whoever_is_first(given_up):
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(lambda k=k: (time.sleep(0.05 * (4 - k)), k)[1]) for k in range(4)]
        assert workers.answers(jobs, 5.0) == [0, 1, 2, 3]
    assert workers.answers([], 5.0) == [] and not given_up


def test_waited_for_as_long_as_answers_come(given_up):
    with ThreadPoolExecutor(1) as pool:
        t = time.perf_counter()
        assert workers.answers([pool.submit(lambda k=k: (time.sleep(0.4), k)[1]) for k in range(5)], 1.0) == list(range(5))
        assert time.perf_counter() - t > 1.5
    assert not given_up


def test_a_stuck_job_is_given_up_with_all_that_wait_behind_it(given_up, free):
    pool, asked = ThreadPoolExecutor(1), []
    jobs = [pool.submit(lambda: "first"), pool.submit(free.wait, 60)] + [pool.submit(lambda: "behind") for _ in range(12)]

    def late(k):
        assert all(j.cancelled() for j in jobs[2:])         # (all taken back before the first is done here: the workers don't go on with what is done twice)
        asked.append(k)
        return ("here", k)

    t = time.perf_counter()
    assert workers.answers(jobs, 0.5, late) == ["first"] + [("here", k) for k in range(1, 14)]
    assert time.perf_counter() - t < 20 and asked == list(range(1, 14)) and given_up == [1]


def test_jobs_no_worker_began_are_no_reason_to_restart_the_workers(given_up, free):
    pool = ThreadPoolExecutor(1)
    pool.submit(free.wait, 60)                              # (somebody else's job holds the only worker)
    assert workers.answers([pool.submit(int) for _ in range(3)], 0.2) == [None] * 3 and not given_up


def test_a_failed_job_is_done_here_and_none_is_an_answer(given_up, monkeypatch):
    looked = []
    monkeypatch.setattr(faults, "caught", lambda e, *a: looked.append(type(e)))
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(lambda: None), pool.submit(lambda: 1 / 0), pool.submit(lambda: 7)]
        assert workers.answers(jobs, 5.0, lambda k: ("here", k)) == [None, ("here", 1), 7]
        assert workers.answers(jobs, 5.0) == [None, None, 7]
        with pytest.raises(ZeroDivisionError):              # (what fails here too is seen)
            workers.answers(jobs, 5.0, lambda k: 1 / 0)
    assert ZeroDivisionError in looked and not given_up
