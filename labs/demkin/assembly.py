from ciao import AutomatonObject, Connection, Program


def assemble(C, cc, V, vc):
    ctrl = AutomatonObject("controller", C, cc)
    view = AutomatonObject("view", V, vc)
    links = (
        (view, V.start, ctrl, C.start),
        (view, V.advance, ctrl, C.tick),
        (ctrl, C.draw, view, V.draw),
        (view, V.ret_comp, ctrl, C.ret_comp),
        (view, V.paint_tick, view, V.tick),
    )
    if hasattr(C, "again"):
        links += ((ctrl, C.again, ctrl, C.tick),)
    program = Program(
        objects=(ctrl, view),
        connections=tuple(Connection((a, b), (c, d)) for a, b, c, d in links),
    )
    return program, view
