from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import KruskalController, KruskalCtx, KruskalView, ViewCtx


@dataclass(frozen=True)
class KruskalApp:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject

"""Собирает объекты Controller и View и настраивает связи между ними."""
def build_program() -> KruskalApp:
    ctrl = AutomatonObject("controller", KruskalController, KruskalCtx())
    view = AutomatonObject("view", KruskalView, ViewCtx())
    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, KruskalView.start), (ctrl, KruskalController.start)),
            Connection((view, KruskalView.tick), (ctrl, KruskalController.tick)),
            Connection((view, KruskalView.reset), (ctrl, KruskalController.reset)),
            Connection((view, KruskalView.finish), (ctrl, KruskalController.finish)),
            Connection((ctrl, KruskalController.draw), (view, KruskalView.draw)),
            Connection((view, KruskalView.ret_comp), (ctrl, KruskalController.ret_comp)),
        ),
    )
    return KruskalApp(program, ctrl, view)


__all__ = ["KruskalApp", "build_program"]