"""Сборка программы построения двоичного кода числа."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import BinaryContext, BinaryController, BinaryView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("controller", BinaryController, BinaryContext())
    view = AutomatonObject("view", BinaryView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, BinaryView.start), (controller, BinaryController.start)),
            Connection((view, BinaryView.tick), (controller, BinaryController.tick)),
            Connection((view, BinaryView.reset), (controller, BinaryController.reset)),
            Connection(
                (view, BinaryView.finish), (controller, BinaryController.finish)
            ),
            Connection((controller, BinaryController.draw), (view, BinaryView.draw)),
            Connection(
                (view, BinaryView.draw_completed),
                (controller, BinaryController.draw_completed),
            ),
            Connection(
                (controller, BinaryController.continue_run),
                (controller, BinaryController.tick),
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]
