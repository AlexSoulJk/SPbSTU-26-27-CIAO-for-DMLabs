"""Поведение автомата Флойда — Уоршелла из зачтённого отчёта."""

from math import inf

from ciao import Runtime
from labs.mukhlynin.floyd_warshall.automatos.controller import FloydController
from labs.mukhlynin.floyd_warshall.automatos.view import FloydView
from labs.mukhlynin.floyd_warshall.contracts import StartInput
from labs.mukhlynin.floyd_warshall.program import build_program
from labs.mukhlynin.floyd_warshall.ui.window import parse_matrix


def _run_to_end(weights):
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, FloydView.start_clicked, StartInput(weights))
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, FloydView.next_clicked)
        runtime.run()
    return sample, runtime


def test_shorter_path_updates_distance_and_predecessor():
    weights = ((0, 4, 10), (inf, 0, -2), (inf, inf, 0))
    sample, runtime = _run_to_end(weights)
    controller = runtime.snapshot(sample.controller)
    assert controller.state is FloydController.finish
    assert controller.context.distances == [[0, 4, 2], [inf, 0, -2], [inf, inf, 0]]
    assert controller.context.predecessors[0][2] == 2
    assert sum(event.object_name == "controller" and event.operation == "tick" for event in runtime.trace) == 3**3 + 4 * 3**2 + 5 * 3 + 2


def test_negative_cycle_stops_after_current_intermediate_vertex():
    weights = ((0, -2), (-1, 0))
    sample, runtime = _run_to_end(weights)
    assert runtime.snapshot(sample.controller).state is FloydController.stop
    assert runtime.snapshot(sample.view).context.snapshot.negative_cycle


def test_matrix_input_accepts_infinity_and_negative_edges():
    assert parse_matrix("0 4 ∞\n∞ 0 -2\n∞ ∞ 0") == ((0, 4, inf), (inf, 0, -2), (inf, inf, 0))
