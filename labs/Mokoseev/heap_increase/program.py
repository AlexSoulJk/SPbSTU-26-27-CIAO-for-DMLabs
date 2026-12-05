from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import HeapContext, HeapController, HeapView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:

    controller = AutomatonObject("controller", HeapController, HeapContext())
    view = AutomatonObject("view", HeapView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, HeapView.start), (controller, HeapController.start)),
            Connection((view, HeapView.tick), (controller, HeapController.tick)),
            Connection((view, HeapView.reset), (controller, HeapController.reset)),
            Connection((view, HeapView.finish), (controller, HeapController.finish)),
            Connection((controller, HeapController.draw), (view, HeapView.draw)),
            Connection(
                (view, HeapView.draw_completed),
                (controller, HeapController.draw_completed),
            ),
            Connection(
                (controller, HeapController.continue_run),
                (controller, HeapController.tick),
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]