from dataclasses import dataclass

from ciao import (
    AutomatonObject,
    Connection,
    Program,
)

from .automatos.controller import (
    DijkstraController,
    ControllerContext,
)

from .automatos.view import (
    DijkstraView,
    ViewContext,
)


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample():
    controller = AutomatonObject(
        "controller",
        DijkstraController,
        ControllerContext(),
    )

    view = AutomatonObject(
        "view",
        DijkstraView,
        ViewContext(),
    )

    program = Program(
        objects=(controller, view),

        connections=(
            Connection(
                (view, DijkstraView.start),
                (controller, DijkstraController.start),
            ),

            Connection(
                (controller, DijkstraController.next_tick),
                (controller, DijkstraController.tick),
            ),

            Connection(
                (controller, DijkstraController.draw),
                (view, DijkstraView.draw),
            ),

            Connection(
                (view, DijkstraView.ret_comp),
                (controller, DijkstraController.ret_comp),
            ),

            Connection(
                (view, DijkstraView.next_tick),
                (view, DijkstraView.tick),
            ),

            Connection(
                (controller, DijkstraController.done),
                (view, DijkstraView.done),
            ),

            Connection(
                (view, DijkstraView.reset),
                (controller, DijkstraController.reset),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        view=view,
    )