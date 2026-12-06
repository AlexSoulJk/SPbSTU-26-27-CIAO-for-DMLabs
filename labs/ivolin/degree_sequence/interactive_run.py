"""Подключение Tkinter к Runtime без чтения контекстов автоматов в Window."""
from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .automatos.view import DegreeView
from .contracts import DegreePresentation, StartInput
from .program import build_program
from .ui.window import DegreeWindow


def main() -> None:
    """Создаёт Runtime и запускает приложение или контрольный пример."""
    sample = build_program()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("Критерий степенной последовательности — CIAO")
    root.geometry("1090x770")
    root.minsize(890, 650)
    window = DegreeWindow(root)
    window.pack(fill="both", expand=True)
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (sample.view, DegreeView.start_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (sample.view, DegreeView.next_clicked))

    def show_frame(data: DegreePresentation) -> None:
        """Передаёт кадр окну и планирует подтверждение после выбранной задержки."""
        window.render_data(data)
        delay = 0 if data.snapshot.finished else window.frame_delay_ms()
        root.after(delay,
                   lambda: runtime.send(sample.view, DegreeView.frame_presented) if root.winfo_exists() else None)

    connection.bind_command((sample.view, DegreeView.render_data), show_frame)
    connection.bind_command((sample.view, DegreeView.allow_restart), window.allow_restart)
    connection.bind_command((sample.view, DegreeView.allow_step), window.allow_step)
    root.mainloop()


if __name__ == "__main__":
    main()
