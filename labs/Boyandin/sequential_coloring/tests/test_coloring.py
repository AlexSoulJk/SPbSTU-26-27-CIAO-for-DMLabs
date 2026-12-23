import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import pytest
from ciao import Runtime
from controller import Phase, SequentialColoringController, Snapshot, StartInput
from view import SequentialColoringView, ViewContext

def run(coloring_input, steps=10):
    from program import build_program
    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(lab.view, SequentialColoringView.init_clicked, coloring_input)
    for _ in range(3):
        runtime.run()
    for _ in range(steps):
        snapshot = runtime.snapshot(lab.view)
        if snapshot.context.phase == Phase.COMPLETED:
            break
        runtime.send(lab.view, SequentialColoringView.next_clicked)
        for _ in range(5):
            runtime.run()
        snapshot = runtime.snapshot(lab.view)
    return (runtime, snapshot)

@pytest.mark.parametrize('graph,max_colors,expected', [('0-1,1-2,2-3', 3, 4), ('0-1,1-2,2-3', 2, 4), ('0-1,1-2,2-0', 2, 3), ('', 2, 0)])
def test_graph_coloring(graph, max_colors, expected):
    runtime, snapshot = run(StartInput(graph, max_colors))
    colors = [c for c in snapshot.context.colors if c is not None]
    assert len(colors) == expected

def test_two_colors_used():
    runtime, snapshot = run(StartInput('0-1,1-2,2-3,3-4,4-5', 3))
    colors = [c for c in snapshot.context.colors if c is not None]
    assert len(colors) == 6
    assert max(colors) == 2

def test_cycle_needs_three_colors():
    runtime, snapshot = run(StartInput('0-1,1-2,2-0', 2))
    colors = [c for c in snapshot.context.colors if c is not None]
    assert len(colors) == 3
    assert max(colors) == 2

def test_intermediate_values():
    runtime, snapshot = run(StartInput('0-1,1-2,2-3', 2))
    assert snapshot.context.used == 4

def test_reset_and_restart():
    runtime, snapshot = run(StartInput('0-1', 3))
    assert snapshot.context.colors[0] == 1
    assert snapshot.context.phase == Phase.COMPLETED

def test_independent_sessions():
    runs = [run(StartInput('0-1', 2)) for _ in range(3)]
    snapshots = [r[1] for r in runs]
    assert all((s.context.phase == Phase.COMPLETED for s in snapshots))

def test_no_available_color():
    runtime, snapshot = run(StartInput('0-1,1-2,2-0', 2))
    colors = [c for c in snapshot.context.colors if c is not None]
    assert len(colors) == 3
    assert max(colors) == 2

def test_parse_input_valid():
    from controller import parse_input
    for graph, colors in [('0-1,1-2', 3), ('0-1', 5)]:
        result = parse_input(graph, colors)
        assert isinstance(result, StartInput)

def test_parse_input_invalid_graph():
    from controller import parse_input
    with pytest.raises(ValueError):
        parse_input('0 1, 1 2', 3)

def test_parse_input_invalid_colors():
    from controller import parse_input
    with pytest.raises(ValueError):
        parse_input('0-1', 'abc')

def test_invalid_max_colors():
    from controller import parse_input
    with pytest.raises(ValueError):
        parse_input('0-1', 0)

def test_empty_graph():
    runtime, snapshot = run(StartInput('', 3))
    assert snapshot.context.phase == Phase.COMPLETED