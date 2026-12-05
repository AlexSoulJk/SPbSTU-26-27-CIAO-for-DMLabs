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

from .automatos.view import BinaryView

from .ui.window import BinaryWindow


def main():
    sample = build_sample()

    runtime = Runtime(sample.program)

    root = tk.Tk()

    root.title(
        "CIAO — построение двоичного кода числа"
    )

    root.geometry("1050x750")
    root.minsize(850, 650)

    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    window = BinaryWindow(root)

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
            BinaryView.init_clicked,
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
            BinaryView.next_clicked,
        ),
    )

    connection.bind_event(
        window.reset_button,
        (
            sample.view,
            BinaryView.reset_clicked,
        ),
    )

    connection.bind_command(
        (
            sample.view,
            BinaryView.render_initial,
        ),
        window.render_initial,
    )

    connection.bind_command(
        (
            sample.view,
            BinaryView.render_digit,
        ),
        window.render_digit,
    )

    connection.bind_command(
        (
            sample.view,
            BinaryView.render_result,
        ),
        window.render_result,
    )

    connection.bind_command(
        (
            sample.view,
            BinaryView.render_controls,
        ),
        window.render_controls,
    )

    connection.bind_command(
        (
            sample.view,
            BinaryView.render_completion,
        ),
        window.render_completion,
    )

    connection.bind_command(
        (
            sample.view,
            BinaryView.clear_window,
        ),
        window.clear_window,
    )

    root.mainloop()


if __name__ == "__main__":
    main()