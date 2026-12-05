from dataclasses import dataclass

from ciao import (
    AutomatonObject,
    Connection,
    Program,
)

from .automatos.controller import (
    BinaryController,
    ControllerContext,
)

from .automatos.view import (
    BinaryView,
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
        BinaryController,
        ControllerContext(),
    )

    view = AutomatonObject(
        "view",
        BinaryView,
        ViewContext(),
    )

    program = Program(
        objects=(controller, view),

        connections=(
            Connection(
                (view, BinaryView.start),
                (controller, BinaryController.start),
            ),

            Connection(
                (controller, BinaryController.next_tick),
                (controller, BinaryController.tick),
            ),

            Connection(
                (controller, BinaryController.draw),
                (view, BinaryView.draw),
            ),

            Connection(
                (view, BinaryView.ret_comp),
                (controller, BinaryController.ret_comp),
            ),

            Connection(
                (view, BinaryView.next_tick),
                (view, BinaryView.tick),
            ),

            Connection(
                (controller, BinaryController.done),
                (view, BinaryView.done),
            ),

            Connection(
                (view, BinaryView.reset),
                (controller, BinaryController.reset),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        view=view,
    )