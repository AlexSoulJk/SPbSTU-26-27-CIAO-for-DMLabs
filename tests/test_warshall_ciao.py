"""Run these tests after installing the official SPbSTU CIAO framework."""
from __future__ import annotations

import pytest

from labs.ivolin.warshall.contracts import RunMode, expected_ticks, parse_matrix
from labs.ivolin.warshall.headless_run import run_warshall


@pytest.mark.parametrize(
    "matrix, expected, added",
    [
        (
            ((0, 1, 0), (0, 0, 1), (0, 0, 0)),
            ((0, 1, 1), (0, 0, 1), (0, 0, 0)),
            1,
        ),
        (
            ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
            ((1, 1, 1), (1, 1, 1), (1, 1, 1)),
            6,
        ),
        (
            ((0,),),
            ((0,),),
            0,
        ),
        (
            ((1,),),
            ((1,),),
            0,
        ),
    ],
)
def test_ciao_closure(matrix, expected, added):
    result = run_warshall(matrix)
    assert result.closure == expected
    assert result.checked == len(matrix) ** 3
    assert result.added == added
    assert (result.controller_ticks, result.view_ticks) == expected_ticks(len(matrix))


def test_manual_ciao_warshall():
    matrix = ((0, 1, 0), (0, 0, 1), (0, 0, 0))
    result = run_warshall(matrix, mode=RunMode.STEP)
    assert result.closure[0][2] == 1
    assert (result.controller_ticks, result.view_ticks) == expected_ticks(3)


def test_parse():
    assert parse_matrix("0 1\n0 0\n") == ((0, 1), (0, 0))
    with pytest.raises(ValueError):
        parse_matrix("0 2\n0 0")


def test_repeated_full_run_on_same_runtime():
    """After the finish acknowledgement CIAO must accept a new start."""
    from ciao import Runtime

    from labs.ivolin.warshall.automatos.controller import WarshallController
    from labs.ivolin.warshall.automatos.view import WarshallView
    from labs.ivolin.warshall.contracts import StartInput
    from labs.ivolin.warshall.program import build_program
    from labs.ivolin.warshall.headless_run import drive_to_completion

    built = build_program()
    runtime = Runtime(built.program)
    first = ((0, 1, 0), (0, 0, 1), (0, 0, 0))
    second = ((0, 0), (1, 0))
    for input_matrix in (first, second):
        runtime.send(
            built.view,
            WarshallView.start_clicked,
            StartInput(input_matrix, RunMode.AUTOMATIC),
        )
        drive_to_completion(runtime, built, len(input_matrix), RunMode.AUTOMATIC)
        controller = runtime.snapshot(built.controller).context
        assert controller.finished
        assert controller.checked == len(input_matrix) ** 3
        assert controller.controller_ticks == expected_ticks(len(input_matrix))[0]

    assert tuple(tuple(row) for row in controller.closure) == second


def test_readiness_is_acknowledged_not_inferred_from_final_frame():
    """UI buttons may only be unlocked by readiness commands after draw_completed."""
    import ast
    from pathlib import Path

    # Static regression check: render_data must not enable either button.
    project = Path(__file__).resolve().parents[1]
    module = ast.parse((project / "labs/ivolin/warshall/ui/window.py").read_text())
    window = next(n for n in module.body if isinstance(n, ast.ClassDef) and n.name == "WarshallWindow")
    methods = {n.name: n for n in window.body if isinstance(n, ast.FunctionDef)}
    code = ast.unparse(methods["render_data"])
    assert '["!disabled"]' not in code
    assert 'def allow_restart' in ast.unparse(methods["allow_restart"])
    assert 'def allow_step' in ast.unparse(methods["allow_step"])


def test_auto_final_ack_does_not_raise_ambiguity():
    """Regression: automatic mode finishes its final View acknowledgement."""
    from ciao import Runtime
    from labs.ivolin.warshall.automatos.view import WarshallView
    from labs.ivolin.warshall.contracts import StartInput
    from labs.ivolin.warshall.program import build_program

    for matrix in (((0,),), ((0, 1), (0, 0)), ((0, 1, 0), (0, 0, 1), (0, 0, 0))):
        built = build_program()
        runtime = Runtime(built.program)
        runtime.send(built.view, WarshallView.start_clicked,
                     StartInput(matrix, RunMode.AUTOMATIC))
        from labs.ivolin.warshall.headless_run import drive_to_completion
        drive_to_completion(runtime, built, len(matrix), RunMode.AUTOMATIC)
        ctx = runtime.snapshot(built.controller).context
        assert ctx.finished
        assert ctx.checked == len(matrix) ** 3


def test_automatic_mode_waits_for_each_painted_frame():
    """Ключевой тест анимации: до frame_presented новый tick не выполняется."""
    from ciao import Runtime
    from labs.ivolin.warshall.automatos.view import WarshallView
    from labs.ivolin.warshall.contracts import StartInput
    from labs.ivolin.warshall.program import build_program

    built = build_program()
    runtime = Runtime(built.program)
    matrix = ((0, 1, 0), (0, 0, 1), (0, 0, 0))
    runtime.send(built.view, WarshallView.start_clicked,
                 StartInput(matrix, RunMode.AUTOMATIC))
    runtime.run()
    ctrl = runtime.snapshot(built.controller).context
    view = runtime.snapshot(built.view).context
    assert ctrl.checked == 1
    assert view.view_ticks == 1
    # Без ACK нет новых вычислений, хотя режим AUTOMATIC.
    runtime.run()
    assert runtime.snapshot(built.controller).context.checked == 1
    runtime.send(built.view, WarshallView.frame_presented)
    runtime.run()
    assert runtime.snapshot(built.controller).context.checked == 2
