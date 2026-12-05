
from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import (
    Controller,
    ControllerContext,
)

from .automatos.selector import (
    Selector,
    SelectorContext,
)

from .automatos.remover import (
    Remover,
    RemoverContext,
)

from .automatos.view import (
    View,
    ViewContext,
)


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    selector: AutomatonObject
    remover: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:

    controller = AutomatonObject(
        "controller",
        Controller,
        ControllerContext(),
    )

    selector = AutomatonObject(
        "selector",
        Selector,
        SelectorContext(),
    )

    remover = AutomatonObject(
        "remover",
        Remover,
        RemoverContext(),
    )

    view = AutomatonObject(
        "view",
        View,
        ViewContext(),
    )

    program = Program(
        objects=(
            controller,
            selector,
            remover,
            view,
        ),

        connections=(

            # View -> Controller

            Connection(
                (view, View.start),
                (controller, Controller.init),
            ),

            Connection(
                (view, View.next_step),
                (controller, Controller.next_step),
            ),

            Connection(
                (view, View.reset),
                (controller, Controller.reset),
            ),

            # Controller <-> Selector

            Connection(
                (controller, Controller.select),
                (selector, Selector.select),
            ),

            Connection(
                (selector, Selector.ret_select),
                (controller, Controller.ret_select),
            ),

            # Controller <-> Remover

            Connection(
                (controller, Controller.remove),
                (remover, Remover.remove),
            ),

            Connection(
                (remover, Remover.ret_remove),
                (controller, Controller.ret_remove),
            ),

            # Controller <-> View

            Connection(
                (controller, Controller.draw),
                (view, View.draw),
            ),

            Connection(
                (view, View.ret_comp),
                (controller, Controller.ret_comp),
            ),

            # Self-connections

            Connection(
                (controller, Controller.next_tick),
                (controller, Controller.tick),
            ),

            Connection(
                (selector, Selector.next_tick),
                (selector, Selector.tick),
            ),

            Connection(
                (remover, Remover.next_tick),
                (remover, Remover.tick),
            ),

            Connection(
                (view, View.next_tick),
                (view, View.tick),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        selector=selector,
        remover=remover,
        view=view,
    )


__all__ = ["Sample", "build_sample"]
