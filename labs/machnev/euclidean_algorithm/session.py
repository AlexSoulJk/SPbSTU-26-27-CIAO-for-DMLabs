"""Неблокирующие короткие команды Runtime для веба и headless-проверок."""
from ciao import Runtime
from .automatos.view import EuclidView
from .contracts import Presentation, StartInput
from .program import build_program


class LabSession:
    def __init__(self) -> None:
        self.lab = build_program()
        self.runtime = Runtime(self.lab.program)
        self.presentation = Presentation()
        self._binding = self.runtime.bind_external((self.lab.view, EuclidView.render), self._render)

    def _render(self, presentation: Presentation) -> None:
        self.presentation = presentation

    def _send(self, operation, *args) -> Presentation:
        self.runtime.send(self.lab.view, operation, *args)
        self.runtime.run()
        return self.presentation

    def start(self, request: StartInput) -> Presentation:
        if not self.presentation.can_start:
            raise ValueError("Сначала сбросьте предыдущий запуск.")
        return self._send(EuclidView.init_clicked, request)

    def step(self) -> Presentation:
        if self.presentation.can_step:
            return self._send(EuclidView.next_clicked)
        return self.presentation

    def reset(self) -> Presentation:
        if self.presentation.can_reset:
            return self._send(EuclidView.reset_clicked)
        return self.presentation
