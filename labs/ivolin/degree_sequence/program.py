"""Единственный CIAO Program и строго типизированные связи."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.controller import DegreeContext, DegreeController
from .automatos.view import DegreeView, DegreeViewContext


@dataclass(frozen=True)
class DegreeProgram:
    """Собранная программа CIAO для критерия степенной последовательности."""
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> DegreeProgram:
    """Связывает автоматы Controller и View в декларативную CIAO-программу."""
    controller = AutomatonObject("controller", DegreeController, DegreeContext())
    view = AutomatonObject("view", DegreeView, DegreeViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, DegreeView.start), (controller, DegreeController.start)),
            Connection((view, DegreeView.next_step), (controller, DegreeController.next_step)),
            Connection((controller, DegreeController.draw), (view, DegreeView.draw)),
            Connection((view, DegreeView.draw_completed), (controller, DegreeController.draw_completed)),
            Connection((controller, DegreeController.restart_ready), (view, DegreeView.restart_ready)),
            Connection((controller, DegreeController.step_ready), (view, DegreeView.step_ready)),
            Connection((controller, DegreeController.continue_run), (controller, DegreeController.tick)),
            Connection((controller, DegreeController.continue_dispatch), (controller, DegreeController.resume)),
            Connection((view, DegreeView.continue_render), (view, DegreeView.tick)),
        ),
    )
    return DegreeProgram(program, controller, view)
