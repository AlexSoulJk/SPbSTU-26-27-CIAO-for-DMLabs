"""Единственная сборка CIAO Program для BFS/DFS."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.controller import TraversalContext, TraversalController
from .automatos.view import TraversalView, TraversalViewContext


@dataclass(frozen=True)
class TraversalProgram:
    """Содержит связанную CIAO-программу и два автоматных объекта."""
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> TraversalProgram:
    """Создаёт Controller, View и все соединения их команд CIAO."""
    controller = AutomatonObject("controller", TraversalController, TraversalContext())
    view = AutomatonObject("view", TraversalView, TraversalViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, TraversalView.start), (controller, TraversalController.start)),
            Connection((view, TraversalView.next_step), (controller, TraversalController.next_step)),
            Connection((controller, TraversalController.draw), (view, TraversalView.draw)),
            Connection((controller, TraversalController.complete), (view, TraversalView.complete)),
            Connection((view, TraversalView.draw_completed), (controller, TraversalController.draw_completed)),
            Connection((controller, TraversalController.restart_ready), (view, TraversalView.restart_ready)),
            Connection((controller, TraversalController.step_ready), (view, TraversalView.step_ready)),
            Connection((controller, TraversalController.continue_run), (controller, TraversalController.tick)),
            Connection((view, TraversalView.continue_render), (view, TraversalView.tick)),
        ),
    )
    return TraversalProgram(program, controller, view)
