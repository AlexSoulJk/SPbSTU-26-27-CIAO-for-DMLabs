from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Context as ControllerContext, Controller
from .automatos.view import Context as ViewContext, View


def build_program():
    c = AutomatonObject("controller", Controller, ControllerContext())
    v = AutomatonObject("view", View, ViewContext())
    links = (
        Connection((v, View.start), (c, Controller.start)),
        Connection((v, View.ret_comp), (c, Controller.ret_comp)),
        Connection((c, Controller.draw), (v, View.draw)),
        Connection((c, Controller.again), (c, Controller.tick)),
        Connection((v, View.again), (v, View.tick)),
    )
    return Program(objects=(c, v), connections=links), v
