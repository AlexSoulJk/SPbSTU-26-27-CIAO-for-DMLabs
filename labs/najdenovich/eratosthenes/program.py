"""Сборка CIAO-программы решета Эратосфена."""

from __future__ import annotations

from ciao import AutomatonObject, Connection, Program

from .automatos import Controller, ControllerContext, View, ViewContext


def build_program():
    c = AutomatonObject("c", Controller, ControllerContext())
    v = AutomatonObject("v", View, ViewContext())
    
    program = Program(
        objects=(c, v),
        connections=(
            Connection((v, View.start), (c, Controller.start)),
            Connection((v, View.start_auto), (c, Controller.start_auto)),
            Connection((v, View.tick), (c, Controller.tick)),
            Connection((v, View.reset), (c, Controller.reset)),
            Connection((v, View.ret_comp), (c, Controller.ret_comp)),
            Connection((c, Controller.draw), (v, View.draw)),
            Connection((c, Controller.tick_req), (c, Controller.tick)),
        ),
    )
    return program, c, v


__all__ = ["build_program"]