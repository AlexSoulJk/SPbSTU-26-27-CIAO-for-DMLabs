"""Единая сборка CIAO-программы для построения двоичного кода."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    BinaryCodeController,
    BinaryCodeView,
    BinaryControllerContext,
    BinaryViewContext,
)


@dataclass(frozen=True, slots=True)
class Sample:
    """Готовая программа и ссылки на два её автоматных объекта."""

    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    """Создаёт Controller/View и все соединения, включая self-loop ``tick``."""

    controller = AutomatonObject(
        "controller",
        BinaryCodeController,
        BinaryControllerContext(),
    )
    view = AutomatonObject("view", BinaryCodeView, BinaryViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, BinaryCodeView.start), (controller, BinaryCodeController.start)),
            Connection((view, BinaryCodeView.step), (controller, BinaryCodeController.tick)),
            Connection((view, BinaryCodeView.ret_comp), (controller, BinaryCodeController.ret_comp)),
            Connection((view, BinaryCodeView.reset), (controller, BinaryCodeController.reset)),
            Connection((view, BinaryCodeView.finish), (controller, BinaryCodeController.finish)),
            Connection((controller, BinaryCodeController.draw), (view, BinaryCodeView.draw)),
            Connection(
                (controller, BinaryCodeController.continue_run),
                (controller, BinaryCodeController.tick),
            ),
            Connection(
                (view, BinaryCodeView.continue_view),
                (view, BinaryCodeView.tick),
            ),
        ),
    )
    return Sample(program=program, controller=controller, view=view)


__all__ = ["Sample", "build_sample"]

