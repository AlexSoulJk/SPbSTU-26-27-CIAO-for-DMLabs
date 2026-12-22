from ...desktop import OUTLINE, SELECTED, Window, number
from ..contracts import Frame, Request


class DemoWindow(Window):
    def __init__(self, root):
        super().__init__(
            root, "Алгоритм Евклида", ("Первое число a", "Второе число b"), ("48", "18")
        )

    def read(self, auto):
        a, b = (number(entry.get(), 1) for entry in self.entries)
        return Request(a, b, auto)

    def render(self, frame: Frame) -> None:
        self.canvas.delete("all")
        self.label(22, 32, "Текущая пара")
        self.cell(22, 57, f"a = {frame.a}", max(150, 16 * len(str(frame.a)) + 75))
        x = max(198, 16 * len(str(frame.a)) + 120)
        self.cell(
            x, 57, f"b = {frame.b}", max(150, 16 * len(str(frame.b)) + 75), active=True
        )
        if frame.previous:
            a, b = frame.previous
            q, r = divmod(a, b)
            self.label(22, 135, f"{a} = {q} × {b} + {r}", 16)
            width = max(300, self.canvas.winfo_width() - 60)
            cut = 22 + width * (a - r) / a
            self.canvas.create_rectangle(
                22, 167, 22 + width, 199, fill=SELECTED, outline=OUTLINE
            )
            self.canvas.create_rectangle(
                22, 167, cut, 199, fill="#eeeeee", outline=OUTLINE
            )
            if 1 < q <= 24:
                for i in range(1, q):
                    at = 22 + (cut - 22) * i / q
                    self.canvas.create_line(at, 167, at, 199, fill=OUTLINE, width=1)
            self.label(22, 224, f"Частное: {q}     Остаток: {r}")
        if frame.done:
            status = f"Второе число равно нулю. НОД = {frame.a}."
        elif frame.previous:
            status = "Новую пару образуют прежний делитель и остаток."
        else:
            status = "Начальная пара. Следующий шаг проверит b и выполнит деление."
        self.status.set(status)
        self.ticks.set(f"Вычислительные тики: {frame.ticks}")
        self.viewport()
