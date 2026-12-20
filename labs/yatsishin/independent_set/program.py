from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Context as ControllerContext, Controller
from .automatos.view import Context as ViewContext, View
from .automatos.selector import Context as SelectorContext, Selector
from .automatos.remover import Context as RemoverContext, Remover


def build_program():
    c = AutomatonObject("controller", Controller, ControllerContext())
    v = AutomatonObject("view", View, ViewContext())
    s = AutomatonObject("selector", Selector, SelectorContext())
    r = AutomatonObject("remover", Remover, RemoverContext())
    links = (
        Connection((v, View.start), (c, Controller.start)),
        Connection((v, View.ret_comp), (c, Controller.ret_comp)),
        Connection((c, Controller.draw), (v, View.draw)),
        Connection((c, Controller.again), (c, Controller.tick)),
        Connection((v, View.again), (v, View.tick)),
        Connection((c, Controller.select), (s, Selector.select)),
        Connection((s, Selector.selected), (c, Controller.selected)),
        Connection((c, Controller.remove), (r, Remover.remove)),
        Connection((r, Remover.removed), (c, Controller.removed)),
        Connection((s, Selector.again), (s, Selector.tick)),
        Connection((r, Remover.again), (r, Remover.tick)),
    )
    return Program(objects=(c, v, s, r), connections=links), v
