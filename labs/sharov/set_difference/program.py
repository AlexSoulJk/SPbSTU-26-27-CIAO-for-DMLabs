"""Сборка автоматной программы SetDifference."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import DifferenceContext, DifferenceController, DifferenceView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("controller", DifferenceController, DifferenceContext())
    view = AutomatonObject("view", DifferenceView, ViewContext())

    connections = (
        Connection(
            (view, DifferenceView.start),
            (controller, DifferenceController.start),
        ),
        Connection(
            (view, DifferenceView.tick),
            (controller, DifferenceController.tick),
        ),
        Connection(
            (view, DifferenceView.reset),
            (controller, DifferenceController.reset),
        ),
        Connection(
            (view, DifferenceView.finish),
            (controller, DifferenceController.finish),
        ),
        Connection(
            (controller, DifferenceController.draw),
            (view, DifferenceView.draw),
        ),
        Connection(
            (view, DifferenceView.draw_completed),
            (controller, DifferenceController.draw_completed),
        ),
        Connection(
            (controller, DifferenceController.continue_run),
            (controller, DifferenceController.tick),
        ),
    )
    program = Program(objects=(controller, view), connections=connections)
    return Sample(program, controller, view)
