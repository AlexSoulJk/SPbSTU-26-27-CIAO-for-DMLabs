"""Освобождение привязок кнопок при перезапуске визуализатора."""

from tkinter import ttk

from ciao.visualization.tkinter_connection import TkConnection


def dispose_connection(connection: TkConnection, *buttons: ttk.Button) -> None:
    commands = tuple(str(button.cget("command")) for button in buttons)
    connection.dispose()
    for button, command in zip(buttons, commands):
        # Tcl может вернуть скомпилированный скрипт вместо строки после нажатия.
        button.configure(command="")
        button.deletecommand(command)
