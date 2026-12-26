from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Context, KnuthBendixController
from .automatos.view import KnuthBendixView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program():
    controller = AutomatonObject('controller', KnuthBendixController, Context())
    view = AutomatonObject('view', KnuthBendixView, ViewContext())
    program = Program(objects=(controller, view), connections=(
        Connection((view, KnuthBendixView.start), (controller, KnuthBendixController.start)),
        Connection((view, KnuthBendixView.request_step), (controller, KnuthBendixController.request_step)),
        Connection((controller, KnuthBendixController.continue_run), (controller, KnuthBendixController.tick)),
        Connection((view, KnuthBendixView.reset), (controller, KnuthBendixController.reset)),
        Connection((controller, KnuthBendixController.draw), (view, KnuthBendixView.draw)),
        Connection((view, KnuthBendixView.draw_completed), (controller, KnuthBendixController.draw_completed))))
    return Sample(program, controller, view)


if __name__ == '__main__':
    from .interactive_run import main
    main()
