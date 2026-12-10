from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import KMapController, KMapCtx, KMapView, ViewCtx


@dataclass(frozen=True)
class KMapApp:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject

"""Собирает объекты Controller и View и настраивает связи между ними."""
def build_program() -> KMapApp:
    ctrl = AutomatonObject("controller", KMapController, KMapCtx())
    view = AutomatonObject("view", KMapView, ViewCtx())
    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, KMapView.start), (ctrl, KMapController.start)),
            Connection((view, KMapView.tick), (ctrl, KMapController.tick)),
            Connection((view, KMapView.reset), (ctrl, KMapController.reset)),
            Connection((view, KMapView.finish), (ctrl, KMapController.finish)),
            Connection((ctrl, KMapController.draw), (view, KMapView.draw)),
            Connection((view, KMapView.ret_comp), (ctrl, KMapController.ret_comp)),
        ),
    )
    return KMapApp(program, ctrl, view)


__all__ = ["KMapApp", "build_program"]