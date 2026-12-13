from __future__ import annotations
from ciao.visualization import UIErrorInfo
import tkinter as tk
from tkinter import messagebox

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    StartInput,
    StatusPresentation,
)


class TreeDeleteWindow(tk.Frame):
    def __init__(self, master: tk.Misc):
        super().__init__(master)

        self._build_ui()

    def _build_ui(self) -> None:
        controls = tk.Frame(self, padx=10, pady=10)
        controls.pack(fill=tk.X)

        tk.Label(controls, text="Значения дерева:").pack(side=tk.LEFT)

        self.values_entry = tk.Entry(controls, width=35)
        self.values_entry.insert(0, "50, 30, 70, 20, 40, 60, 80")
        self.values_entry.pack(side=tk.LEFT, padx=5)

        tk.Label(controls, text="Удалить:").pack(side=tk.LEFT)

        self.key_entry = tk.Entry(controls, width=7)
        self.key_entry.insert(0, "30")
        self.key_entry.pack(side=tk.LEFT, padx=5)

        self.start_button = tk.Button(
            controls,
            text="Построить и начать",
        )
        self.start_button.pack(side=tk.LEFT, padx=5)

        buttons = tk.Frame(self, padx=10, pady=5)
        buttons.pack(fill=tk.X)

        self.next_button = tk.Button(
            buttons,
            text="Следующий шаг",
            state=tk.DISABLED,
        )
        self.next_button.pack(side=tk.LEFT, padx=5)

        self.run_button = tk.Button(
            buttons,
            text="Выполнить до конца",
            state=tk.DISABLED,
        )
        self.run_button.pack(side=tk.LEFT, padx=5)

        self.status = tk.Label(
            self,
            text="Введите данные и нажмите «Построить и начать»",
            anchor="w",
            padx=10,
        )
        self.status.pack(fill=tk.X)

        self.ticks_label = tk.Label(
            self,
            text="Вычислительные такты: 0",
            anchor="w",
            padx=10,
        )
        self.ticks_label.pack(fill=tk.X)

        self.canvas = tk.Canvas(
            self,
            background="white",
            highlightthickness=0,
        )
        self.canvas.pack(
            fill=tk.BOTH,
            expand=True,
            padx=10,
            pady=10,
        )

    def read_start_input(self, mode: CalculationMode) -> StartInput:
        raw_values = self.values_entry.get().strip()
        raw_key = self.key_entry.get().strip()

        try:
            values = tuple(
                int(value.strip())
                for value in raw_values.split(",")
                if value.strip()
            )
        except ValueError:
            raise ValueError(
                "Значения дерева должны быть целыми числами, "
                "разделёнными запятыми."
            ) from None

        try:
            key = int(raw_key)
        except ValueError:
            raise ValueError(
                "Ключ для удаления должен быть целым числом."
            ) from None

        if not values:
            raise ValueError("Введите хотя бы одно значение для дерева.")

        if len(set(values)) != len(values):
            raise ValueError("Значения дерева не должны повторяться.")

        return StartInput(
            values=values,
            key=key,
            mode=mode,
        )

    def render_data(self, presentation: DataPresentation) -> None:
        snapshot = presentation.snapshot
        self.draw(snapshot)
        self.ticks_label.config(
            text=f"Вычислительные такты: {snapshot.ticks}"
        )

    def render_status(self, presentation: StatusPresentation) -> None:
        self.status.config(text=presentation.text)

    def render_controls(
        self,
        presentation: ControlsPresentation,
    ) -> None:
        self.start_button.config(
            state=tk.NORMAL if presentation.init_enabled else tk.DISABLED
        )
        self.run_button.config(
            state=tk.NORMAL if presentation.run_enabled else tk.DISABLED
        )
        self.next_button.config(
            state=tk.NORMAL if presentation.next_enabled else tk.DISABLED
        )

        input_state = (
            tk.NORMAL if presentation.inputs_enabled else tk.DISABLED
        )
        self.values_entry.config(state=input_state)
        self.key_entry.config(state=input_state)

    def draw(self, snapshot) -> None:
        self.canvas.delete("all")

        if not snapshot.nodes:
            self.canvas.create_text(
                400,
                100,
                text="Дерево пустое",
                font=("Arial", 16),
            )
            return

        nodes = {
            node[0]: {
                "left": node[1],
                "right": node[2],
                "parent": node[3],
            }
            for node in snapshot.nodes
        }

        positions = {}
        counter = [0]

        def assign_positions(key, depth=0):
            if key is None or key not in nodes:
                return

            node = nodes[key]

            assign_positions(node["left"], depth + 1)

            positions[key] = (
                80 + counter[0] * 90,
                70 + depth * 100,
            )
            counter[0] += 1

            assign_positions(node["right"], depth + 1)

        assign_positions(snapshot.root)

        for key, node in nodes.items():
            if key not in positions:
                continue

            x, y = positions[key]

            for child in (node["left"], node["right"]):
                if child is not None and child in positions:
                    cx, cy = positions[child]
                    self.canvas.create_line(
                        x,
                        y,
                        cx,
                        cy,
                        width=2,
                        fill="black",
                    )

        for key, (x, y) in positions.items():
            highlighted = key == snapshot.current
            fill = "#ffcc66" if highlighted else "#b8dcff"

            self.canvas.create_oval(
                x - 25,
                y - 25,
                x + 25,
                y + 25,
                fill=fill,
                outline="black",
                width=2,
            )

            self.canvas.create_text(
                x,
                y,
                text=str(key),
                font=("Arial", 12, "bold"),
            )

    def show_error(self, error: UIErrorInfo) -> None:
        messagebox.showerror(
            error.title,
            error.message,
            parent=self,
        )
