"""Единственная сборка CIAO для Tkinter, веба и тестов."""
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.controller import EuclidContext, EuclidController
from .automatos.view import EuclidView, ViewContext


@dataclass(frozen=True)
class Lab:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> Lab:
    controller = AutomatonObject("controller", EuclidController, EuclidContext())
    view = AutomatonObject("view", EuclidView, ViewContext())
    program = Program(objects=(controller, view), connections=(
        Connection((view, EuclidView.start), (controller, EuclidController.start)),
        Connection((view, EuclidView.request_step), (controller, EuclidController.request_step)),
        Connection((controller, EuclidController.continue_run), (controller, EuclidController.tick)),
        Connection((view, EuclidView.reset), (controller, EuclidController.reset)),
        Connection((controller, EuclidController.draw), (view, EuclidView.draw)),
        Connection((view, EuclidView.draw_completed), (controller, EuclidController.draw_completed)),
    ))
    return Lab(program, controller, view)
