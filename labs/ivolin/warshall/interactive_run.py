"""Connect actual CIAO Runtime with Tkinter using TkConnection."""
from __future__ import annotations

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos.view import WarshallView
from .contracts import MatrixPresentation, StartInput
from .program import build_program
from .ui.window import WarshallWindow


def main() -> None:
    """Создаёт Runtime и запускает приложение или контрольный пример."""
    built = build_program()
    runtime = Runtime(built.program)
    root = tk.Tk()
    root.title("Уоршалл — CIAO")
    root.geometry("900x660")
    window = WarshallWindow(root)
    window.pack(fill="both", expand=True)
    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (built.view, WarshallView.start_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (built.view, WarshallView.next_clicked))
    def show_frame(presentation: MatrixPresentation) -> None:
        # Window видит только типизированные presentation-команды, не Runtime.
        """Передаёт кадр окну и планирует подтверждение после выбранной задержки."""
        window.render_data(presentation)
        # CIAO ждёт реального подтверждения кадра, а не мгновенного ACK.
        # Все вызовы выполняются в главном потоке Tk, без sleep().
        def acknowledge_frame() -> None:
            """Подтверждает кадр Controller только после ответа окна."""
            if root.winfo_exists():
                runtime.send(built.view, WarshallView.frame_presented)

        root.after(window.frame_delay_ms(), acknowledge_frame)

    connection.bind_command((built.view, WarshallView.render_data), show_frame)
    connection.bind_command((built.view, WarshallView.allow_restart), window.allow_restart)
    connection.bind_command((built.view, WarshallView.allow_step), window.allow_step)
    root.mainloop()


if __name__ == "__main__":
    main()
