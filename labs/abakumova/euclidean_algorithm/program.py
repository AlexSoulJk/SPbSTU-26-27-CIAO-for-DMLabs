"""Сборка программы алгоритма Евклида."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import EuclidContext, EuclidController, EuclidView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("controller", EuclidController, EuclidContext())
    view = AutomatonObject("view", EuclidView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, EuclidView.start), (controller, EuclidController.start)),
            Connection((view, EuclidView.tick), (controller, EuclidController.tick)),
            Connection((view, EuclidView.reset), (controller, EuclidController.reset)),
            Connection(
                (view, EuclidView.finish), (controller, EuclidController.finish)
            ),
            Connection((controller, EuclidController.draw), (view, EuclidView.draw)),
            Connection(
                (view, EuclidView.draw_completed),
                (controller, EuclidController.draw_completed),
            ),
            Connection(
                (controller, EuclidController.continue_run),
                (controller, EuclidController.tick),
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]
