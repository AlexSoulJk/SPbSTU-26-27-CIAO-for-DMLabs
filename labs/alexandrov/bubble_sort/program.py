
"""Сборка программы Bubble Sort."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    SortContext,
    SortController,
    SortView,
    ViewContext,
)


@dataclass(frozen=True, slots=True)
class Sample:
    """Собранная программа и её автоматные объекты."""

    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    """Создаёт программу Bubble Sort и соединяет автоматы."""

    controller = AutomatonObject(
        "controller",
        SortController,
        SortContext(),
    )

    view = AutomatonObject(
        "view",
        SortView,
        ViewContext(),
    )

    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, SortView.start),
                (controller, SortController.start),
            ),
            Connection(
                (view, SortView.tick),
                (controller, SortController.tick),
            ),
            Connection(
                (view, SortView.reset),
                (controller, SortController.reset),
            ),
            Connection(
                (view, SortView.finish),
                (controller, SortController.finish),
            ),
            Connection(
                (controller, SortController.draw),
                (view, SortView.draw),
            ),
            Connection(
                (view, SortView.draw_completed),
                (controller, SortController.draw_completed),
            ),
            Connection(
                (controller, SortController.continue_run),
                (controller, SortController.tick),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        view=view,
    )
