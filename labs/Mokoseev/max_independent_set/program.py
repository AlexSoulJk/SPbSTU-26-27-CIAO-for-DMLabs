from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import MaxSetContext, MaxSetController, MaxSetView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:

    controller = AutomatonObject("controller", MaxSetController, MaxSetContext())
    view = AutomatonObject("view", MaxSetView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, MaxSetView.start), (controller, MaxSetController.start)),
            Connection((view, MaxSetView.tick), (controller, MaxSetController.tick)),
            Connection((view, MaxSetView.reset), (controller, MaxSetController.reset)),
            Connection((view, MaxSetView.finish), (controller, MaxSetController.finish)),
            Connection((controller, MaxSetController.draw), (view, MaxSetView.draw)),
            Connection(
                (view, MaxSetView.draw_completed),
                (controller, MaxSetController.draw_completed),
            ),
            Connection(
                (controller, MaxSetController.continue_run),
                (controller, MaxSetController.tick),
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]