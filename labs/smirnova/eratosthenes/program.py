"""Сборка CIAO-программы для алгоритма «Решето Эратосфена»."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    EratosthenesContext,
    EratosthenesController,
    EratosthenesView,
    ViewContext,
)


@dataclass(frozen=True)
class EratosthenesProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> EratosthenesProgram:
    """Создаёт объекты Controller/View и соединяет их команды."""

    controller = AutomatonObject(
        "controller",
        EratosthenesController,
        EratosthenesContext(),
    )
    view = AutomatonObject("view", EratosthenesView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, EratosthenesView.start),
                (controller, EratosthenesController.start),
            ),
            Connection(
                (view, EratosthenesView.tick),
                (controller, EratosthenesController.tick),
            ),
            Connection(
                (view, EratosthenesView.reset),
                (controller, EratosthenesController.reset),
            ),
            Connection(
                (view, EratosthenesView.finish),
                (controller, EratosthenesController.finish),
            ),
            Connection(
                (controller, EratosthenesController.draw),
                (view, EratosthenesView.draw),
            ),
            Connection(
                (view, EratosthenesView.ret_comp),
                (controller, EratosthenesController.ret_comp),
            ),
            Connection(
                (controller, EratosthenesController.continue_run),
                (controller, EratosthenesController.tick),
            ),
        ),
    )
    return EratosthenesProgram(program, controller, view)


__all__ = ["EratosthenesProgram", "build_program"]