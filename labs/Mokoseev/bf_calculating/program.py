from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    BfCalcContext,
    BfCalcController,
    BfCalcView,
    ViewContext,
)


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:

    controller = AutomatonObject("controller", BfCalcController, BfCalcContext())
    view = AutomatonObject("view", BfCalcView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, BfCalcView.start), (controller, BfCalcController.start)
            ),
            Connection(
                (view, BfCalcView.tick), (controller, BfCalcController.tick)
            ),
            Connection(
                (view, BfCalcView.reset), (controller, BfCalcController.reset)
            ),
            Connection(
                (view, BfCalcView.finish), (controller, BfCalcController.finish)
            ),
            Connection(
                (controller, BfCalcController.draw), (view, BfCalcView.draw)
            ),
            Connection(
                (view, BfCalcView.draw_completed),
                (controller, BfCalcController.draw_completed),
            ),
            Connection(
                (controller, BfCalcController.continue_run),
                (controller, BfCalcController.tick),
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]