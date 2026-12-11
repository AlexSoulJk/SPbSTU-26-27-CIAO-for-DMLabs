# -*- coding: cp1251 -*-

from __future__ import annotations

import math
import random
import base64

import streamlit as st

from labs.dejsner.independent_set.contracts import (
    CalculationMode,
)

from labs.dejsner.independent_set.headless_run import (
    example_graph,
    validate_matrix,
    run_calculation,
)


st.set_page_config(
    page_title="CIAO - Independent Set",
    layout="wide",
)


def matrix_to_text(matrix):

    return "\n".join(
        " ".join(map(str, row))
        for row in matrix
    )


def initialize_session():

    defaults = {
        "vertex_count": 4,
        "matrix_text": matrix_to_text(example_graph()),
        "frames": [],
        "current": 0,
        "running": False,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def load_example():

    st.session_state.vertex_count = 4

    st.session_state.matrix_text = matrix_to_text(
        example_graph()
    )


def random_graph():

    p = st.session_state.vertex_count

    matrix = [
        [0] * p
        for _ in range(p)
    ]

    for i in range(p):
        for j in range(i + 1, p):

            value = random.randint(0, 1)

            matrix[i][j] = value
            matrix[j][i] = value

    st.session_state.matrix_text = matrix_to_text(
        matrix
    )


def read_matrix():

    matrix = tuple(
        tuple(map(int, line.split()))
        for line in st.session_state.matrix_text.splitlines()
        if line.strip()
    )

    if len(matrix) != st.session_state.vertex_count:

        raise ValueError(
            "Размер матрицы не соответствует "
            "количеству вершин."
        )

    validate_matrix(matrix)

    return matrix


def start_calculation(mode):

    matrix = read_matrix()

    result, frames, ticks, view_ticks = run_calculation(
        matrix,
        mode,
    )

    st.session_state.frames = frames
    st.session_state.running = True

    if mode == CalculationMode.RUN_TO_COMPLETION:

        st.session_state.current = len(frames) - 1

    else:

        st.session_state.current = 0


def next_frame():

    if (
        st.session_state.current
        < len(st.session_state.frames) - 1
    ):

        st.session_state.current += 1


def reset_calculation():

    st.session_state.frames = []
    st.session_state.current = 0
    st.session_state.running = False


def draw_graph(frame):

    A = frame.A
    L = frame.L
    X = frame.X

    u = frame.u
    res = frame.res

    p = len(A) - 1

    width = 650
    height = 450

    cx = width / 2
    cy = height / 2

    radius = 175

    r = min(
        22,
        max(
            10,
            radius
            * math.sin(math.pi / max(p, 2))
            * 0.7,
        ),
    )

    positions = {}

    for i in range(1, p + 1):

        angle = (
            -math.pi / 2
            + 2 * math.pi * (i - 1) / p
        )

        if p == 1:

            positions[i] = (cx, cy)

        else:

            positions[i] = (
                cx + radius * math.cos(angle),
                cy + radius * math.sin(angle),
            )

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 650 450" width="100%">',

        '<rect width="650" height="450" '
        'fill="white" rx="8"/>',
    ]

    # Edges

    for i in range(1, p + 1):
        for j in range(i + 1, p + 1):

            if A[i][j] != 1:
                continue

            x1, y1 = positions[i]
            x2, y2 = positions[j]

            if L[i] and L[j]:

                color = "#334155"
                dash = ""

            else:

                color = "#cbd5e1"
                dash = 'stroke-dasharray="5 5"'

            parts.append(
                f'<line x1="{x1}" y1="{y1}" '
                f'x2="{x2}" y2="{y2}" '
                f'stroke="{color}" '
                f'stroke-width="2" {dash}/>'
            )

    # Vertices

    for i in range(1, p + 1):

        x, y = positions[i]

        color = "white"
        outline = "#334155"
        dash = ""

        if X[i]:

            color = "#93c5fd"
            outline = "#2563eb"

        elif not L[i]:

            color = "#e2e8f0"
            outline = "#94a3b8"
            dash = 'stroke-dasharray="4 3"'

        elif res == 1 and u and A[u][i]:

            color = "#fde68a"

        if res == 1 and u == i:

            parts.append(
                f'<circle cx="{x}" cy="{y}" '
                f'r="{r + 5}" '
                'fill="none" '
                'stroke="#2563eb" '
                'stroke-width="2"/>'
            )

        parts.append(
            f'<circle cx="{x}" cy="{y}" '
            f'r="{r}" fill="{color}" '
            f'stroke="{outline}" '
            f'stroke-width="2" {dash}/>'
        )

        parts.append(
            f'<text x="{x}" y="{y + 5}" '
            'text-anchor="middle" '
            'font-family="Arial" '
            'font-size="14" '
            'font-weight="bold" '
            f'fill="#1e293b">{i}</text>'
        )

    parts.append("</svg>")

    svg = "".join(parts)

    encoded = base64.b64encode(
        svg.encode("utf-8")
    ).decode("ascii")

    st.image(
        f"data:image/svg+xml;base64,{encoded}",
        width=650,
    )


def draw_degrees(frame):

    p = len(frame.L) - 1

    data = {
        "Параметр": ["Степень"]
    }

    for i in range(1, p + 1):

        data[str(i)] = [
            str(frame.D[i])
            if frame.L[i]
            else "-"
        ]

    st.table(data)


def draw_result(frame):

    p = len(frame.X) - 1

    selected = [
        str(i)
        for i in range(1, p + 1)
        if frame.X[i]
    ]

    result = "{" + ", ".join(selected) + "}"

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Множество X", result)

    c2.metric("Мощность |X|", frame.s)

    c3.metric("Tick", frame.tick_count)

    c4.metric(
        "Tick с View",
        frame.view_tick_count,
    )


def draw_status(frame):

    if frame.res == 0:

        st.info("Исходный граф.")

    elif frame.res == 1:

        st.info(
            f"Выбрана вершина {frame.u} "
            "минимальной степени."
        )

    elif frame.res == 2:

        st.info(
            f"Вершина {frame.u} "
            "и ее соседи удалены."
        )

    else:

        st.success(
            "Алгоритм завершен. "
            "Независимое множество построено."
        )


def main():

    initialize_session()

    st.title("Независимое множество вершин")

    st.caption(
        "Эвристический алгоритм. Фреймворк CIAO."
    )

    running = st.session_state.running

    # Input panel

    with st.sidebar:

        st.header("Исходные данные")

        st.number_input(
            "Количество вершин",
            min_value=1,
            max_value=20,
            step=1,
            key="vertex_count",
            disabled=running,
        )

        st.text_area(
            "Матрица смежности",
            key="matrix_text",
            height=250,
            disabled=running,
        )

        st.button(
            "Пример G1",
            on_click=load_example,
            disabled=running,
            use_container_width=True,
        )

        st.button(
            "Случайный граф",
            on_click=random_graph,
            disabled=running,
            use_container_width=True,
        )

        mode_name = st.selectbox(
            "Режим выполнения",
            [
                "Пошаговый",
                "Автоматический",
            ],
            disabled=running,
        )

        if mode_name == "Пошаговый":

            mode = CalculationMode.STEP_BY_STEP

        else:

            mode = CalculationMode.RUN_TO_COMPLETION

        if st.button(
            "Начать",
            disabled=running,
            use_container_width=True,
        ):

            try:

                start_calculation(mode)
                st.rerun()

            except ValueError as error:

                st.error(str(error))

        finished = (
            not running
            or st.session_state.current
            >= len(st.session_state.frames) - 1
        )

        st.button(
            "Далее",
            on_click=next_frame,
            disabled=finished,
            use_container_width=True,
        )

        st.button(
            "Сброс",
            on_click=reset_calculation,
            disabled=not running,
            use_container_width=True,
        )

    # Visualization

    if not st.session_state.frames:

        st.info(
            "Введите матрицу смежности "
            "и нажмите Начать."
        )

        return

    frames = st.session_state.frames

    current = st.session_state.current

    frame = frames[current]

    st.caption(
        f"Кадр {current + 1} из {len(frames)}"
    )

    st.progress(
        (current + 1) / len(frames)
    )

    draw_graph(frame)

    st.caption(
        "Синий - выбранная вершина | "
        "Желтый - сосед | "
        "Серый - удаленная вершина"
    )

    draw_degrees(frame)

    draw_result(frame)

    draw_status(frame)


if __name__ == "__main__":
    main()
