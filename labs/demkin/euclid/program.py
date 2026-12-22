from ..assembly import assemble
from .automatos.controller import Context, Controller
from .automatos.view import View, ViewContext


def build_program():
    return assemble(Controller, Context(), View, ViewContext())
