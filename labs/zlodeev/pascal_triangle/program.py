from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.bounds import Bounds, BoundsContext
from .automatos.rows import Rows, RowsContext
from .automatos.view import View, ViewContext

@dataclass(frozen=True)
class Sample:
    program: Program
    bounds: AutomatonObject
    rows: AutomatonObject
    view: AutomatonObject

def build_sample() -> Sample:
    bounds = AutomatonObject("b", Bounds, BoundsContext())
    rows = AutomatonObject("rows", Rows, RowsContext())
    screen = AutomatonObject("screen", View, ViewContext())

    program = Program(
        objects=(bounds, rows, screen),
                connections=(
            Connection((bounds, Bounds.tick_self), (bounds, Bounds.tick)),
            Connection((rows, Rows.tick_self), (rows, Rows.tick)),
            Connection((bounds, Bounds.build_rows), (rows, Rows.build_rows)),
            Connection((rows, Rows.ret_rows), (bounds, Bounds.ret_rows)),
            Connection((rows, Rows.draw_base), (screen, View.draw_base)),
            Connection((rows, Rows.draw_step), (screen, View.draw_step)),
            Connection((screen, View.ret_row), (rows, Rows.ret_row)),
            Connection((bounds, Bounds.draw_result), (screen, View.draw_result)),
            Connection((screen, View.ret_result), (bounds, Bounds.ret_result)),
        ),
    )
    return Sample(program, bounds, rows, screen)

__all__ = ["Sample", "build_sample"]