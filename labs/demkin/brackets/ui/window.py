from ...desktop import Window
from ..contracts import Frame, Request


class DemoWindow(Window):
    def __init__(self, root):
        super().__init__(root, "Проверка скобочной структуры", ("Строка",), ("(a))(",))

    def read(self, auto):
        text = self.entries[0].get()
        if len(text) > 160:
            raise ValueError(
                "Для показа по ячейкам введите строку длиной до 160 символов."
            )
        return Request(text, auto)

    def show_row(self, frame: Frame) -> None:
        self.canvas.delete("all")
        self.label(22, 32, "Позиции символов (с единицы)")
        for i, char in enumerate((*frame.text, "∎"), 1):
            x = 22 + 54 * (i - 1)
            self.label(x + 10, 72, str(i), 10)
            self.cell(x, 94, char, end=i > len(frame.text))

    def render(self, frame: Frame) -> None:
        if frame.index:
            x = 22 + 54 * (frame.index - 1)
            end = frame.index > len(frame.text)
            char = "∎" if end else frame.text[frame.index - 1]
            self.cell(x, 94, char, active=True, end=end)
            self.label(x + 15, 155, "↑", 17)
        self.ticks.set(
            f"Баланс: {frame.balance}      Вычислительные тики: {frame.ticks}"
        )
        if frame.done:
            if frame.answer == 0:
                status = "Ответ 0. Скобки расставлены правильно."
            elif frame.answer > len(frame.text):
                status = f"Ответ {frame.answer} (конец строки). Осталось открытых скобок: {frame.balance}."
            else:
                status = (
                    f"Ответ {frame.answer}. Лишняя закрывающая скобка на этой позиции."
                )
        elif frame.index == 0:
            status = (
                "Баланс начинается с нуля. Пунктирная ячейка обозначает конец строки."
            )
        elif char == "(":
            status = "Открывающая скобка увеличила баланс на 1."
        elif char == ")":
            status = "Закрывающая скобка уменьшила баланс на 1."
        else:
            status = "Этот символ занимает позицию и сохраняет баланс."
        self.status.set(status)
        self.viewport(22 + 54 * max(frame.index - 1, 0))
