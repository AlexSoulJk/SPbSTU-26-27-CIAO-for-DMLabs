
"""Сборка программы алгоритма Евклида."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    EuclideanContext,
    EuclideanController,
    EuclideanView,
    ViewContext,
)


@dataclass(frozen=True, slots=True)
class Sample:
    """Собранная программа и её автоматные объекты."""

    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    """Создаёт программу и соединяет автоматные объекты."""

    controller = AutomatonObject(
        "controller",
        EuclideanController,
        EuclideanContext(),
    )

    view = AutomatonObject(
        "view",
        EuclideanView,
        ViewContext(),
    )

    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, EuclideanView.start),
                (controller, EuclideanController.start),
            ),
            Connection(
                (view, EuclideanView.tick),
                (controller, EuclideanController.tick),
            ),
            Connection(
                (view, EuclideanView.reset),
                (controller, EuclideanController.reset),
            ),
            Connection(
                (view, EuclideanView.finish),
                (controller, EuclideanController.finish),
            ),
            Connection(
                (controller, EuclideanController.draw),
                (view, EuclideanView.draw),
            ),
            Connection(
                (view, EuclideanView.draw_completed),
                (controller, EuclideanController.draw_completed),
            ),
            Connection(
                (controller, EuclideanController.continue_run),
                (controller, EuclideanController.tick),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        view=view,
    )
