"""Сборка программы визуализатора Окучивания."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos import (
    HeapController, HeapContext,
    HeapView, HeapViewContext,
)


@dataclass(frozen=True)
class HeapApp:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject


def build_program() -> HeapApp:
    ctrl = AutomatonObject("controller", HeapController, HeapContext())
    view = AutomatonObject("view", HeapView, HeapViewContext())
    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, HeapView.start), (ctrl, HeapController.start)),
            Connection((view, HeapView.tick), (ctrl, HeapController.tick)),
            Connection((view, HeapView.reset), (ctrl, HeapController.reset)),
            Connection((view, HeapView.finish), (ctrl, HeapController.finish)),
            Connection((ctrl, HeapController.draw), (view, HeapView.draw)),
            Connection((view, HeapView.ret_comp), (ctrl, HeapController.ret_comp)),
            Connection((ctrl, HeapController.continue_run), (ctrl, HeapController.tick)),
        ),
    )
    return HeapApp(program, ctrl, view)