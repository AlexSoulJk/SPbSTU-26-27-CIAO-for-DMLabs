"""Сборка автоматных объектов и маршрутов операций Bubble Sort."""

from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos import BubbleContext, BubbleController, BubbleView, BubbleViewContext


@dataclass(frozen=True, slots=True)
class BubbleSortProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> BubbleSortProgram:
    """Создаёт Controller и View, затем соединяет их операции."""

    controller = AutomatonObject("bubble_controller", BubbleController, BubbleContext())
    view = AutomatonObject("bubble_view", BubbleView, BubbleViewContext())

    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, BubbleView.start), (controller, BubbleController.start)),
            Connection((view, BubbleView.tick), (controller, BubbleController.tick)),
            Connection(
                (view, BubbleView.acknowledge),
                (controller, BubbleController.frame_acknowledged),
            ),
            Connection((view, BubbleView.reset), (controller, BubbleController.reset)),
            Connection(
                (controller, BubbleController.publish_frame),
                (view, BubbleView.draw),
            ),
            Connection(
                (controller, BubbleController.automatic_tick),
                (controller, BubbleController.tick),
            ),
        ),
    )
    return BubbleSortProgram(program, controller, view)


__all__ = ["BubbleSortProgram", "build_program"]
