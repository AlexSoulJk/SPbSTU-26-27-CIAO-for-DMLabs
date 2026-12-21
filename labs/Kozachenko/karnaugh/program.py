"""Сборка программы визуализатора Карты Карно."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos import (
    KarnaughController, KarnaughContext,
    KarnaughView, KarnaughViewContext,
)


@dataclass(frozen=True)
class KarnaughApp:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject


def build_program() -> KarnaughApp:
    ctrl = AutomatonObject("controller", KarnaughController, KarnaughContext())
    view = AutomatonObject("view", KarnaughView, KarnaughViewContext())
    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, KarnaughView.start), (ctrl, KarnaughController.start)),
            Connection((view, KarnaughView.tick), (ctrl, KarnaughController.tick)),
            Connection((view, KarnaughView.reset), (ctrl, KarnaughController.reset)),
            Connection((view, KarnaughView.finish), (ctrl, KarnaughController.finish)),
            Connection((ctrl, KarnaughController.draw), (view, KarnaughView.draw)),
            Connection((view, KarnaughView.ret_comp), (ctrl, KarnaughController.ret_comp)),
            Connection((ctrl, KarnaughController.continue_run), (ctrl, KarnaughController.tick)),
        ),
    )
    return KarnaughApp(program, ctrl, view)