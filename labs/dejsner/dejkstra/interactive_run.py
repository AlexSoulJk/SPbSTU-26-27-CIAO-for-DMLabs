import tkinter as tk

from ciao import (
    FactoryPayloadSource,
    Runtime,
)

from ciao.visualization.tkinter_connection import (
    TkConnection,
)

from .contracts import StartInput

from .program import build_sample

from .automatos.view import DijkstraView

from .ui.window import DijkstraWindow


def main():
    sample = build_sample()

    runtime = Runtime(
        sample.program
    )

    root = tk.Tk()

    root.title(
        "CIAO — алгоритм Дейкстры"
    )

    root.geometry("1150x750")
    root.minsize(950, 650)

    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    window = DijkstraWindow(root)

    window.grid(
        row=0,
        column=0,
        sticky="nsew",
    )

    connection = TkConnection(
        root,
        runtime,
        window,
    )

    connection.bind_event(
        window.init_button,
        (
            sample.view,
            DijkstraView.init_clicked,
        ),
        payload_source=FactoryPayloadSource(
            StartInput,
            window.read_start_input,
        ),
    )

    connection.bind_event(
        window.next_button,
        (
            sample.view,
            DijkstraView.next_clicked,
        ),
    )

    connection.bind_event(
        window.reset_button,
        (
            sample.view,
            DijkstraView.reset_clicked,
        ),
    )

    connection.bind_command(
        (
            sample.view,
            DijkstraView.render_graph,
        ),
        window.render_graph,
    )

    connection.bind_command(
        (
            sample.view,
            DijkstraView.render_table,
        ),
        window.render_table,
    )

    connection.bind_command(
        (
            sample.view,
            DijkstraView.render_controls,
        ),
        window.render_controls,
    )

    connection.bind_command(
        (
            sample.view,
            DijkstraView.render_status,
        ),
        window.render_status,
    )

    connection.bind_command(
        (
            sample.view,
            DijkstraView.clear_window,
        ),
        window.clear_window,
    )

    root.mainloop()


if __name__ == "__main__":
    main()