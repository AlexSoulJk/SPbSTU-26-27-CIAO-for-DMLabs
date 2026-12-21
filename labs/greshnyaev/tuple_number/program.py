"""Единая сборка CIAO-программы для вычисления номера кортежа."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    TupleControllerContext,
    TupleNumberController,
    TupleNumberView,
    TupleViewContext,
)


@dataclass(frozen=True, slots=True)
class Sample:
    """Готовая программа и ссылки на два её автоматных объекта."""

    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject(
        "controller",
        TupleNumberController,
        TupleControllerContext(),
    )
    view = AutomatonObject("view", TupleNumberView, TupleViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, TupleNumberView.start), (controller, TupleNumberController.start)),
            Connection((view, TupleNumberView.step), (controller, TupleNumberController.tick)),
            Connection((view, TupleNumberView.ret_comp), (controller, TupleNumberController.ret_comp)),
            Connection((view, TupleNumberView.reset), (controller, TupleNumberController.reset)),
            Connection((view, TupleNumberView.finish), (controller, TupleNumberController.finish)),
            Connection((controller, TupleNumberController.draw), (view, TupleNumberView.draw)),
            Connection(
                (controller, TupleNumberController.continue_run),
                (controller, TupleNumberController.tick),
            ),
            Connection(
                (view, TupleNumberView.continue_view),
                (view, TupleNumberView.tick),
            ),
        ),
    )
    return Sample(program=program, controller=controller, view=view)


__all__ = ["Sample", "build_sample"]

