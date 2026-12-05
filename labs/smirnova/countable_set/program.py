"""Сборка CIAO-программы для алгоритма перечисления подмножеств N."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    CountableSetContext,
    CountableSetController,
    CountableSetView,
    ViewContext,
)


@dataclass(frozen=True)
class CountableSetProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> CountableSetProgram:
    """Создаёт объекты Controller/View и соединяет их команды."""

    controller = AutomatonObject(
        "controller",
        CountableSetController,
        CountableSetContext(),
    )
    view = AutomatonObject("view", CountableSetView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, CountableSetView.start),
                (controller, CountableSetController.start),
            ),
            Connection(
                (view, CountableSetView.tick),
                (controller, CountableSetController.tick),
            ),
            Connection(
                (view, CountableSetView.reset),
                (controller, CountableSetController.reset),
            ),
            Connection(
                (view, CountableSetView.finish),
                (controller, CountableSetController.finish),
            ),
            Connection(
                (controller, CountableSetController.draw),
                (view, CountableSetView.draw),
            ),
            Connection(
                (view, CountableSetView.ret_comp),
                (controller, CountableSetController.ret_comp),
            ),
            Connection(
                (controller, CountableSetController.continue_run),
                (controller, CountableSetController.tick),
            ),
        ),
    )
    return CountableSetProgram(program, controller, view)


__all__ = ["CountableSetProgram", "build_program"]