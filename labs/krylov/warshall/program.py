from ciao import AutomatonObject, Connection, Program
from .automatos.controller import ClosureController, Work
from .automatos.view import Display, Screen


def build_program():
    calc = AutomatonObject('warshall', ClosureController, Work())
    view = AutomatonObject('display', Display, Screen())
    wires = (Connection((view, Display.submit), (calc, ClosureController.load)),
             Connection((view, Display.resume), (calc, ClosureController.ret_comp)),
             Connection((calc, ClosureController.request_tick), (calc, ClosureController.tick)),
             Connection((calc, ClosureController.output), (view, Display.accept)))
    return Program(objects=(calc, view), connections=wires), view
