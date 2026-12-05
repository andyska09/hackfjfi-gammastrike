import pytest

from hawk.all import run


def test_a_failing_step_stops_the_run_before_the_next_step_runs():
    ran = []

    def broken():
        raise SystemExit("broken step")

    listed_steps = [
        ("1 first", lambda: ran.append("first")),
        ("2 broken", broken),
        ("3 next", lambda: ran.append("next")),
    ]
    with pytest.raises(SystemExit) as stop:
        run(listed_steps)
    assert ran == ["first"] and stop.value.code != 0
