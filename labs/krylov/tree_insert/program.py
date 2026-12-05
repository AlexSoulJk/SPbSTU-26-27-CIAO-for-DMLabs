from ciao import AutomatonObject, Connection, Program
from .automatos.controller import TreeController, Work
from .automatos.view import Display, Screen


def build_program():
    calc = AutomatonObject('tree_insert', TreeController, Work())
    view = AutomatonObject('display', Display, Screen())
    wires = (Connection((view, Display.submit), (calc, TreeController.load)),
             Connection((view, Display.resume), (calc, TreeController.tick)),
             Connection((calc, TreeController.output), (view, Display.accept)))
    return Program(objects=(calc, view), connections=wires), view
