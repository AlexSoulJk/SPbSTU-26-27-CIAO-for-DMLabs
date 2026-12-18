"""Сборка программы сортировки пузырьком."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import BubbleContext, BubbleController, BubbleView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("controller", BubbleController, BubbleContext())
    view = AutomatonObject("view", BubbleView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, BubbleView.start), (controller, BubbleController.start)),
            Connection((view, BubbleView.tick), (controller, BubbleController.tick)),
            Connection((view, BubbleView.reset), (controller, BubbleController.reset)),
            Connection(
                (view, BubbleView.finish), (controller, BubbleController.finish)
            ),
            Connection((controller, BubbleController.draw), (view, BubbleView.draw)),
            Connection(
                (view, BubbleView.draw_completed),
                (controller, BubbleController.draw_completed),
            ),
            Connection(
                (controller, BubbleController.continue_run),
                (controller, BubbleController.tick),
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]
