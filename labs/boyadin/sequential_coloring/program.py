from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Context, SequentialColoringController
from .automatos.view import SequentialColoringView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program():
    controller = AutomatonObject('controller', SequentialColoringController, Context())
    view = AutomatonObject('view', SequentialColoringView, ViewContext())
    program = Program(objects=(controller, view), connections=(
        Connection((view, SequentialColoringView.start), (controller, SequentialColoringController.start)),
        Connection((view, SequentialColoringView.request_step), (controller, SequentialColoringController.request_step)),
        Connection((controller, SequentialColoringController.continue_run), (controller, SequentialColoringController.tick)),
        Connection((view, SequentialColoringView.reset), (controller, SequentialColoringController.reset)),
        Connection((controller, SequentialColoringController.draw), (view, SequentialColoringView.draw)),
        Connection((view, SequentialColoringView.draw_completed), (controller, SequentialColoringController.draw_completed))))
    return Sample(program, controller, view)


if __name__ == '__main__':
    from .interactive_run import run_gui
    run_gui()
