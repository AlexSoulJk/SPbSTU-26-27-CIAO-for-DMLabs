from ..desktop import launch
from .automatos.view import View
from .contracts import Request
from .program import build_program
from .ui.window import DemoWindow

if __name__ == "__main__":
    launch(DemoWindow, build_program, View, Request)
