"""Сборка программы tree_insert из Controller и View."""

from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos import ControllerContext, TreeController, TreeView, ViewContext


@dataclass(frozen=True, slots=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("controller", TreeController, ControllerContext())
    view = AutomatonObject("view", TreeView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, TreeView.start_controller), (controller, TreeController.start)),
            Connection(
                (view, TreeView.next_controller_step),
                (controller, TreeController.tick),
            ),
            Connection(
                (view, TreeView.reset_controller),
                (controller, TreeController.reset),
            ),
            Connection((controller, TreeController.send_frame), (view, TreeView.frame_received)),
        ),
    )
    return Sample(program, controller, view)

__all__ = ["Sample", "build_sample"]
