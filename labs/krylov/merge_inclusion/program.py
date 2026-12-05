from ciao import AutomatonObject, Connection, Program
from .automatos.controller import InclusionController, SearchContext
from .automatos.view import Display, Screen


def build_program():
    controller = AutomatonObject('inclusion', InclusionController, SearchContext())
    view = AutomatonObject('display', Display, Screen())
    wires = (
        Connection((view, Display.submit), (controller, InclusionController.start)),
        Connection((view, Display.resume), (controller, InclusionController.ret_comp)),
        Connection((controller, InclusionController.next_tick), (controller, InclusionController.tick)),
        Connection((controller, InclusionController.draw), (view, Display.accept)),
    )
    return Program(objects=(controller, view), connections=wires), view
