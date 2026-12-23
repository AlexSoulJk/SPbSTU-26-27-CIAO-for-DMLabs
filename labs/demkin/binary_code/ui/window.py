from ...desktop import Window, number
from ..contracts import Frame, Request


class DemoWindow(Window):
    def __init__(self, root):
        super().__init__(
            root, "Построение двоичного кода", ("Неотрицательное целое N",), ("6",)
        )

    def read(self, auto):
        return Request(number(self.entries[0].get(), 0), auto)

    def show_number(self, frame: Frame) -> None:
        self.canvas.delete("all")
        self.label(22, 35, f"Текущее N = {frame.n}", 17)
        if frame.previous is not None:
            self.label(
                22, 76, f"{frame.previous} ÷ 2 = {frame.n}, остаток {frame.bits[-1]}"
            )

    def render(self, frame: Frame) -> None:
        self.label(22, 122, "Остатки в порядке записи  →")
        for i, bit in enumerate(frame.bits):
            self.cell(22 + 52 * i, 150, str(bit), active=i == len(frame.bits) - 1)
        if not frame.bits:
            self.label(22, 173, "Пока пусто")
        if frame.done:
            result = "".join(str(bit) for bit in reversed(frame.bits)) or "0"
            self.status.set(f"Двоичный код: {result}")
            self.label(
                22,
                224,
                "Читаем биты справа налево  ←"
                if frame.bits
                else "Двоичная запись нуля: 0",
            )
        else:
            self.status.set("Записываем остатки от младшего бита к старшему.")
        self.ticks.set(f"Вычислительные тики: {frame.ticks}")
        self.viewport(22 + 52 * len(frame.bits))
