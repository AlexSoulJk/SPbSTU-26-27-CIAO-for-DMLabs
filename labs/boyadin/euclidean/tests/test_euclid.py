import math
import random
from ..automatos.controller import Context, EuclidController, StartInput, Phase, parse_input
from ..contracts import Snapshot, StartInput
from ..automatos.view import EuclidView, ViewContext
from ..contracts import Snapshot
from ..program import build_program
from ciao import Runtime


class Lab:

    def __init__(self):
        sample = build_program()
        self.program = sample.program
        self.runtime = Runtime(sample.program)
        self.view = sample.view

    @property
    def presentation(self):
        snapshot = self.runtime.snapshot(self.view)
        data = snapshot.context.data
        phase = data.phase if data is not None else Phase.IDLE
        return type('Presentation', (), {'data': data, 'busy': False,
                                          'can_step': phase in (Phase.RUNNING, Phase.IDLE),
                                          'can_start': phase is Phase.IDLE,
                                          'can_reset': phase in (Phase.RUNNING, Phase.COMPLETED)})()

    def start(self, request):
        if self.presentation.can_start:
            self.runtime.send(self.view, EuclidView.init_clicked, request)
            self.runtime.run()

    def step(self):
        if self.presentation.can_step:
            self.runtime.send(self.view, EuclidView.next_clicked)
            self.runtime.run()

    def reset(self):
        if self.presentation.can_reset:
            self.runtime.send(self.view, EuclidView.reset_clicked)
            self.runtime.run()


def run(a, b):
    lab = Lab()
    lab.start(StartInput(a, b))
    for _ in range(100):
        if not lab.presentation.can_step:
            break
        lab.step()
    assert lab.presentation.data.phase is Phase.COMPLETED
    return lab


def test_result():
    for a, b, result in [(252, 105, 21), (48, 18, 6), (17, 13, 1), (100, 100, 100)]:
        lab = run(a, b)
        data = lab.presentation.data
        assert data.a == result and data.b == 0


def test_intermediate_values():
    lab = Lab()
    lab.start(StartInput(252, 105))
    assert lab.presentation.data.tick_count == 0 and (lab.presentation.data.a, lab.presentation.data.b) == (252, 105)
    for a, b, q, r in [(252, 105, 2, 42), (105, 42, 2, 21), (42, 21, 2, 0)]:
        lab.step()
        row = lab.presentation.data.history[-1]
        assert (row.first, row.second, row.quotient, row.remainder) == (a, b, q, r)
        assert (lab.presentation.data.a, lab.presentation.data.b) == (b, r)
    assert lab.presentation.data.tick_count == 4 and len(lab.presentation.data.history) == 3


def test_reset_and_restart():
    lab = Lab()
    lab.start(StartInput(252, 105))
    lab.step()
    lab.reset()
    assert lab.presentation.data.phase is Phase.IDLE and lab.presentation.data.history == ()
    lab.start(StartInput(48, 18))
    while lab.presentation.can_step:
        lab.step()
    assert lab.presentation.data.a == 6


def test_independent_sessions():
    a, b = (Lab(), Lab())
    a.start(StartInput(48, 18))
    b.start(StartInput(17, 13))
    a.step()
    assert b.presentation.data.tick_count == 0
    assert (b.presentation.data.a, b.presentation.data.b) == (17, 13)


def test_random():
    rng = random.Random(42)
    for _ in range(50):
        a, b = (rng.randint(1, 999999999), rng.randint(1, 999999999))
        assert run(a, b).presentation.data.a == math.gcd(a, b)


def test_parse_input():
    assert parse_input('252', '105') == StartInput(252, 105)
    assert parse_input('  1', '1  ') == StartInput(1, 1)


def test_invalid_input():
    for a, b in [('', '1'), ('1', ''), ('0', '1'), ('1', '0'), ('-1', '2'), ('2.5', '1')]:
        try:
            parse_input(a, b)
            raise AssertionError('should have raised')
        except ValueError:
            pass


def test_invalid_types():
    for a, b in [(1, 1), (1, '1'), ('1', 1)]:
        try:
            parse_input(a, b)
            raise AssertionError('should have raised')
        except ValueError:
            pass


def test_too_large():
    try:
        parse_input('10000000000', '1')
        raise AssertionError('should have raised')
    except ValueError:
        pass


if __name__ == '__main__':
    import pytest
    raise SystemExit(pytest.main([__file__, '-q']))
