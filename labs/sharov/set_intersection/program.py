"""Сборка автоматной программы SetIntersection."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import IntersectionContext, IntersectionController, IntersectionView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("controller", IntersectionController, IntersectionContext())
    view = AutomatonObject("view", IntersectionView, ViewContext())

    connections = (
        Connection(
            (view, IntersectionView.start),
            (controller, IntersectionController.start),
        ),
        Connection(
            (view, IntersectionView.tick),
            (controller, IntersectionController.tick),
        ),
        Connection(
            (view, IntersectionView.reset),
            (controller, IntersectionController.reset),
        ),
        Connection(
            (view, IntersectionView.finish),
            (controller, IntersectionController.finish),
        ),
        Connection(
            (controller, IntersectionController.draw),
            (view, IntersectionView.draw),
        ),
        Connection(
            (view, IntersectionView.draw_completed),
            (controller, IntersectionController.draw_completed),
        ),
        Connection(
            (controller, IntersectionController.continue_run),
            (controller, IntersectionController.tick),
        ),
    )
    program = Program(objects=(controller, view), connections=connections)
    return Sample(program, controller, view)
