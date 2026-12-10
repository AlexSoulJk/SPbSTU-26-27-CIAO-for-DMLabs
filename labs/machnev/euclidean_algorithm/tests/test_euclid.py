"""Тесты реального CIAO Runtime. Требуют установленный фреймворк."""
import math
import random
import pytest
from ..automatos.controller import EuclidController
from ..automatos.view import EuclidView
from ..contracts import Phase, StartInput
from ..session import LabSession


def run(a, b):
    session = LabSession()
    session.start(StartInput(a, b))
    for _ in range(100):
        if not session.presentation.can_step:
            break
        session.step()
    assert session.presentation.data.phase is Phase.COMPLETED
    assert session.runtime.pending_messages == 0
    return session


@pytest.mark.parametrize("a,b,result", [(252,105,21), (48,18,6), (17,13,1), (100,100,100), (7,35,7), (1,1,1), (1071,462,21), (1000,10,10), (999999999,999999998,1)])
def test_result(a,b,result):
    session = run(a,b)
    data = session.presentation.data
    assert data.a == result and data.b == 0
    assert data.tick_count == len(data.history) + 1
    assert session.runtime.snapshot(session.lab.controller).state is EuclidController.completed
    assert session.runtime.snapshot(session.lab.view).state is EuclidView.completed
    assert sum(e.object_name == "controller" and e.operation == "tick" for e in session.runtime.trace) == data.tick_count


def test_intermediate_values_and_handshake():
    s = LabSession()
    p = s.start(StartInput(252,105))
    assert p.data.tick_count == 0 and p.can_step
    assert (p.data.a,p.data.b) == (252,105)
    for a,b,q,r in [(252,105,2,42),(105,42,2,21),(42,21,2,0)]:
        trace_start = len(s.runtime.trace)
        p = s.step()
        row = p.data.history[-1]
        assert (row.a,row.b,row.quotient,row.remainder) == (a,b,q,r)
        assert (p.data.a,p.data.b) == (b,r)
        assert s.runtime.pending_messages == 0
        pairs = [(e.object_name,e.operation) for e in s.runtime.trace[trace_start:]]
        expected = [("view","next_clicked"),("controller","request_step"),
                    ("controller","tick"),("view","draw"),("controller","draw_completed")]
        if r == 0:
            expected += [("controller","tick"),("view","draw"),("controller","draw_completed")]
        assert [x for x in pairs if x in expected] == expected
        assert p.data.tick_count == len(p.data.history) + (r == 0)
    assert not p.can_step
    assert p.data.tick_count == 4 and len(p.data.history) == 3
    trace_length = len(s.runtime.trace)
    assert s.step() == p
    assert len(s.runtime.trace) == trace_length


@pytest.mark.parametrize("complete", [False, True])
def test_reset_and_restart(complete):
    s = LabSession()
    s.start(StartInput(252,105))
    s.step()
    if complete:
        while s.presentation.can_step:
            s.step()
    p = s.reset()
    assert p.can_start and p.data.phase is Phase.IDLE and p.data.history == ()
    assert p.data.tick_count == 0
    assert s.runtime.snapshot(s.lab.controller).state is EuclidController.idle
    s.start(StartInput(48,18))
    while s.presentation.can_step:
        s.step()
    assert s.presentation.data.a == 6


def test_independent_sessions():
    a,b = LabSession(), LabSession()
    a.start(StartInput(48,18))
    b.start(StartInput(17,13))
    a.step()
    assert b.presentation.data.tick_count == 0
    assert (b.presentation.data.a,b.presentation.data.b) == (17,13)


def test_random():
    rng = random.Random(42)
    for _ in range(100):
        a,b = rng.randint(1,999999999),rng.randint(1,999999999)
        assert run(a,b).presentation.data.a == math.gcd(a,b)


def test_final_check_is_a_real_tick():
    s = LabSession()
    p = s.start(StartInput(100, 100))
    assert p.data.tick_count == 0
    assert not any(e.object_name == "controller" and e.operation == "tick" for e in s.runtime.trace)
    p = s.step()
    assert p.data.phase is Phase.COMPLETED and not p.busy
    assert p.data.a == 100 and p.data.b == 0
    assert len(p.data.history) == 1 and p.data.tick_count == 2
    checks = [e for e in s.runtime.trace if e.object_name == "controller" and e.operation == "tick"]
    assert len(checks) == 2
    assert all(e.source_state == "checking" and e.target_state == "publishing" for e in checks)
    assert s.runtime.pending_messages == 0
