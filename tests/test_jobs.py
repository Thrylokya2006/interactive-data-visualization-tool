import time

import pytest

from data_visualizer.jobs import Jobs


def wait(jobs):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        result = jobs.poll()
        if result is not None:
            return result
        time.sleep(0.01)
    pytest.fail("Worker timed out")


def test_worker_results_and_errors():
    jobs = Jobs()
    jobs.start(lambda: 42)
    assert wait(jobs) == (True, 42)

    def fail():
        raise ValueError("bad input")

    jobs.start(fail)
    success, error = wait(jobs)
    assert not success and isinstance(error, ValueError)
