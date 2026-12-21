"""Сборка программы визуализатора Кода Грея."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos import (
    GrayController, GrayContext,
    GrayView, GrayViewContext,
)


@dataclass(frozen=True)
class GrayApp:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject


def build_program() -> GrayApp:
    ctrl = AutomatonObject("controller", GrayController, GrayContext())
    view = AutomatonObject("view", GrayView, GrayViewContext())
    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, GrayView.start), (ctrl, GrayController.start)),
            Connection((view, GrayView.tick), (ctrl, GrayController.tick)),
            Connection((view, GrayView.reset), (ctrl, GrayController.reset)),
            Connection((view, GrayView.finish), (ctrl, GrayController.finish)),
            Connection((ctrl, GrayController.draw), (view, GrayView.draw)),
            Connection((view, GrayView.ret_comp), (ctrl, GrayController.ret_comp)),
            Connection((ctrl, GrayController.continue_run), (ctrl, GrayController.tick)),
        ),
    )
    return GrayApp(program, ctrl, view)