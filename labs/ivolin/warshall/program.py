"""CIAO Program: exact Controller/View connections, no UI dependencies."""
from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import WarshallContext, WarshallController
from .automatos.view import WarshallView, WarshallViewContext


@dataclass(frozen=True)
class WarshallSample:
    """Собранная программа CIAO и ссылки на два автоматных объекта."""
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> WarshallSample:
    """Связывает автоматы Controller и View в декларативную CIAO-программу."""
    controller = AutomatonObject("controller", WarshallController, WarshallContext())
    view = AutomatonObject("view", WarshallView, WarshallViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, WarshallView.start), (controller, WarshallController.start)),
            Connection((view, WarshallView.next_step), (controller, WarshallController.next_step)),
            Connection((controller, WarshallController.draw), (view, WarshallView.draw)),
            Connection((view, WarshallView.draw_completed), (controller, WarshallController.draw_completed)),
            Connection((controller, WarshallController.restart_ready), (view, WarshallView.restart_ready)),
            Connection((controller, WarshallController.step_ready), (view, WarshallView.step_ready)),
            Connection((controller, WarshallController.continue_run), (controller, WarshallController.tick)),
            Connection((view, WarshallView.continue_render), (view, WarshallView.tick)),
        ),
    )
    return WarshallSample(program, controller, view)
