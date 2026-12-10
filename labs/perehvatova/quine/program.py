from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.controller import Controller, Context
from .automatos.view import View, ViewContext


@dataclass(frozen=True)
class Demo:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> Demo:
    c = AutomatonObject("controller", Controller, Context())
    v = AutomatonObject("view", View, ViewContext())
    program = Program(objects=(c, v), connections=(
        Connection((v, View.start), (c, Controller.start)),
        Connection((v, View.ret_comp), (c, Controller.ret_comp)),
        Connection((c, Controller.draw), (v, View.draw)),
        Connection((c, Controller.next_tick), (c, Controller.tick)),
    ))
    return Demo(program, c, v)
