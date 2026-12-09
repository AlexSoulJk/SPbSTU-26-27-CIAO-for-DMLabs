"""Сборка CIAO-программы «Быстрая сортировка»."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    QuicksortContext,
    QuicksortController,
    QuicksortView,
    QuicksortViewContext,
)


@dataclass(frozen=True)
class QuicksortProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> QuicksortProgram:
    """Создаёт Controller, View и их связи."""

    controller = AutomatonObject(
        "controller",
        QuicksortController,
        QuicksortContext(),
    )
    view = AutomatonObject("view", QuicksortView, QuicksortViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, QuicksortView.start),
                (controller, QuicksortController.start),
            ),
            Connection(
                (view, QuicksortView.ret_comp),
                (controller, QuicksortController.ret_comp),
            ),
            Connection(
                (view, QuicksortView.reset),
                (controller, QuicksortController.reset),
            ),
            Connection(
                (view, QuicksortView.finish_cmd),
                (controller, QuicksortController.finish_cmd),
            ),
            Connection(
                (controller, QuicksortController.draw),
                (view, QuicksortView.draw),
            ),
            Connection(
                (controller, QuicksortController.emit_tick),
                (controller, QuicksortController.tick),
            ),
        ),
    )
    return QuicksortProgram(program, controller, view)


__all__ = ["QuicksortProgram", "build_program"]
