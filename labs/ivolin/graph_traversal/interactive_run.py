"""Tkinter - только подключение к настоящему CIAO Runtime."""
from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .automatos.view import TraversalView
from .contracts import StartInput, TraversalPresentation
from .program import build_program
from .ui.window import TraversalWindow


def main() -> None:
    """Запускает демонстрацию алгоритма."""
    sample = build_program()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("BFS / DFS — CIAO")
    root.geometry("1040x750")
    root.minsize(890, 650)
    window = TraversalWindow(root)
    window.pack(fill="both", expand=True)
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (sample.view, TraversalView.start_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (sample.view, TraversalView.next_clicked))

    def show_frame(data: TraversalPresentation) -> None:
        """Показывает промежуточный кадр и подтверждает его после выбранной задержки."""
        window.render_data(data)
        root.after(window.frame_delay_ms(),
                   lambda: runtime.send(sample.view, TraversalView.frame_presented) if root.winfo_exists() else None)

    connection.bind_command((sample.view, TraversalView.render_data), show_frame)
    # Final completion is a separate CIAO effect; no frame_presented ACK here.
    connection.bind_command((sample.view, TraversalView.render_final), window.render_data)
    connection.bind_command((sample.view, TraversalView.allow_restart), window.allow_restart)
    connection.bind_command((sample.view, TraversalView.allow_step), window.allow_step)
    root.mainloop()


if __name__ == "__main__":
    main()
