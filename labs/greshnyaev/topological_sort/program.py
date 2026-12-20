"""Единая сборка CIAO-программы топологической сортировки."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    TopologicalController,
    TopologicalControllerContext,
    TopologicalView,
    TopologicalViewContext,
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
        TopologicalController,
        TopologicalControllerContext(),
    )
    view = AutomatonObject("view", TopologicalView, TopologicalViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, TopologicalView.start), (controller, TopologicalController.start)),
            Connection((view, TopologicalView.step), (controller, TopologicalController.tick)),
            Connection((view, TopologicalView.ret_comp), (controller, TopologicalController.ret_comp)),
            Connection((view, TopologicalView.reset), (controller, TopologicalController.reset)),
            Connection((view, TopologicalView.finish), (controller, TopologicalController.finish)),
            Connection((controller, TopologicalController.draw), (view, TopologicalView.draw)),
            Connection(
                (controller, TopologicalController.continue_run),
                (controller, TopologicalController.tick),
            ),
            Connection(
                (view, TopologicalView.continue_view),
                (view, TopologicalView.tick),
            ),
        ),
    )
    return Sample(program=program, controller=controller, view=view)


__all__ = ["Sample", "build_sample"]

