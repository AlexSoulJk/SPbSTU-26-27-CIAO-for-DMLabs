"""Поведение переноса Дейкстры из зачтённого отчёта."""

from math import inf

from ciao import Runtime

from labs.mukhlynin.dijkstra.automatos.controller import DijkstraController
from labs.mukhlynin.dijkstra.automatos.view import DijkstraView
from labs.mukhlynin.dijkstra.contracts import StartInput
from labs.mukhlynin.dijkstra.program import build_program
from labs.mukhlynin.dijkstra.ui.window import parse_edges


def test_report_example_keeps_vertex_order_results_and_tick_count():
    sample = build_program()
    runtime = Runtime(sample.program)
    weights = (
        (inf, 4, 2, inf, inf),
        (4, inf, 1, 5, inf),
        (2, 1, inf, 8, 10),
        (inf, 5, 8, inf, 2),
        (inf, inf, 10, 2, inf),
    )
    runtime.send(sample.controller, DijkstraController.start, StartInput(weights, 1))
    runtime.run()
    while runtime.snapshot(sample.controller).state is DijkstraController.wait:
        runtime.send(sample.view, DijkstraView.next_clicked)
        runtime.run()

    snapshot = runtime.snapshot(sample.controller)
    assert snapshot.state is DijkstraController.finish
    assert snapshot.context.distances == [0, 3, 2, 8, 10]
    assert snapshot.context.predecessors == [0, 3, 1, 2, 4]
    assert sum(event.object_name == "controller" and event.operation == "tick" for event in runtime.trace) == 127


def test_undirected_edge_input_builds_symmetric_matrix():
    request = parse_edges(3, 1, "1 2 0\n2 3 2.5", directed=False)
    assert request.weights == ((inf, 0, inf), (0, inf, 2.5), (inf, 2.5, inf))


def test_negative_weight_is_rejected():
    import pytest

    with pytest.raises(ValueError, match="неотрицательным"):
        parse_edges(2, 1, "1 2 -1", directed=True)


def test_unreachable_vertices_remain_in_queue_and_tie_uses_lower_number():
    sample = build_program()
    runtime = Runtime(sample.program)
    weights = ((inf, 1, 1, inf), (inf, inf, inf, inf),
               (inf, inf, inf, inf), (inf, inf, inf, inf))
    runtime.send(sample.view, DijkstraView.start_clicked, StartInput(weights, 1))
    runtime.run()
    while runtime.snapshot(sample.controller).state is DijkstraController.wait:
        runtime.send(sample.view, DijkstraView.next_clicked)
        runtime.run()
    result = runtime.snapshot(sample.controller).context
    assert result.distances == [0, 1, 1, inf]
    assert result.predecessors == [0, 1, 1, 0]
    assert result.in_queue == [False, False, False, True]
    assert runtime.snapshot(sample.view).context.snapshot.current == 3
