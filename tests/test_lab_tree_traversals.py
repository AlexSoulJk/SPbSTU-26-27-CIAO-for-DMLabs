"""Протоколы трёх автоматов обхода из зачтённого отчёта."""

import pytest

from ciao import Runtime
from labs.mukhlynin.tree_traversals.automatos.view import TraversalView
from labs.mukhlynin.tree_traversals.contracts import StartInput, TraversalMode
from labs.mukhlynin.tree_traversals.program import build_program
from labs.mukhlynin.tree_traversals.ui.window import parse_tree


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        (TraversalMode.INORDER, (4, 2, 5, 1, 3, 6)),
        (TraversalMode.PREORDER, (1, 2, 4, 5, 3, 6)),
        (TraversalMode.POSTORDER, (4, 5, 2, 6, 3, 1)),
    ],
)
def test_report_traversal_order(mode, expected):
    sample = build_program()
    runtime = Runtime(sample.program)
    root = parse_tree("1, 2, 3, 4, 5, -, 6")
    runtime.send(sample.view, TraversalView.start_clicked, StartInput(root, mode))
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, TraversalView.next_clicked)
        runtime.run()
    assert runtime.snapshot(sample.view).context.output == expected


def test_empty_tree_finishes_without_output():
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, TraversalView.start_clicked, StartInput(None, TraversalMode.POSTORDER))
    runtime.run()
    assert runtime.snapshot(sample.view).context.output == ()
    assert not runtime.snapshot(sample.view).context.can_continue


def test_postorder_handles_equal_keys_in_different_nodes():
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view, TraversalView.start_clicked,
        StartInput(parse_tree("1, 2, 2, -, -, -, 2"), TraversalMode.POSTORDER),
    )
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, TraversalView.next_clicked)
        runtime.run()
    assert runtime.snapshot(sample.view).context.output == (2, 2, 2, 1)


def test_tree_input_rejects_orphan_node():
    with pytest.raises(ValueError, match="нет родителя"):
        parse_tree("1, -, 3, 4")
