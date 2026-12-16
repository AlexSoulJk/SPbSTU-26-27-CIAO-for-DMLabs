
from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Controller, ControllerContext
from .automatos.med import FanoMed, MedContext
from .automatos.view import FanoView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    med: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject(
        "controller",
        Controller,
        ControllerContext(),
    )
    med = AutomatonObject(
        "med",
        FanoMed,
        MedContext(),
    )
    view = AutomatonObject(
        "view",
        FanoView,
        ViewContext(),
    )

    program = Program(
        objects=(controller, med, view),
        connections=(
            Connection(
                (view, FanoView.start),
                (controller, Controller.start),
            ),
            Connection(
                (view, FanoView.tick),
                (controller, Controller.tick),
            ),
            Connection(
                (controller, Controller.calculate_split),
                (med, FanoMed.calculate),
            ),
            Connection(
                (med, FanoMed.result),
                (controller, Controller.split_result),
            ),
            Connection(
                (controller, Controller.draw),
                (view, FanoView.draw),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        med=med,
        view=view,
    )


__all__ = ["Sample", "build_sample"]
