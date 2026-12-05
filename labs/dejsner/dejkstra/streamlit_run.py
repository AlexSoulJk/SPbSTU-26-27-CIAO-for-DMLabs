import base64
import math
import random

import streamlit as st

from labs.dejsner.dejkstra.contracts import (
    INF,
    CalculationMode,
    example_graph,
    validate_matrix,
    format_weight,
)

from labs.dejsner.dejkstra.headless_run import (
    run_calculation,
    restore_path,
)


st.set_page_config(
    page_title="CIAO — алгоритм Дейкстры",
    layout="wide",
)


def matrix_to_text(matrix):
    return "\n".join(
        " ".join(
            "inf" if value == INF
            else f"{value:g}"
            for value in row
        )
        for row in matrix
    )


def initialize_state():
    defaults = {
        "vertex_count": 5,
        "source": 1,
        "matrix_text": matrix_to_text(
            example_graph()
        ),
        "directed": False,
        "frames": [],
        "current": 0,
        "result": None,
        "running": False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_calculation():
    st.session_state.frames = []
    st.session_state.current = 0
    st.session_state.result = None
    st.session_state.running = False


def load_example():
    reset_calculation()

    st.session_state.vertex_count = 5
    st.session_state.source = 1
    st.session_state.directed = False

    st.session_state.matrix_text = (
        matrix_to_text(example_graph())
    )


def random_graph():
    reset_calculation()

    p = st.session_state.vertex_count

    directed = st.session_state.directed

    matrix = [
        [INF] * p
        for _ in range(p)
    ]

    for i in range(p):
        for j in range(p):
            if i == j:
                continue

            if not directed and j < i:
                continue

            if random.random() < 0.45:
                weight = random.randint(0, 15)

                matrix[i][j] = weight

                if not directed:
                    matrix[j][i] = weight

    st.session_state.matrix_text = (
        matrix_to_text(matrix)
    )


def read_matrix():
    matrix = []

    text = st.session_state.matrix_text

    for line in text.strip().splitlines():
        row = []

        for token in line.split():
            if token.lower() in (
                "inf",
                "infinity",
                "∞",
                "-",
            ):
                row.append(INF)
            else:
                row.append(float(token))

        matrix.append(row)

    if len(matrix) != st.session_state.vertex_count:
        raise ValueError(
            "Размер матрицы не соответствует p."
        )

    return validate_matrix(
        matrix,
        st.session_state.source,
    )


def start_calculation(mode):
    matrix = read_matrix()

    result = run_calculation(
        matrix,
        st.session_state.source,
        mode,
    )

    st.session_state.result = result
    st.session_state.frames = result.frames

    if mode == CalculationMode.RUN_TO_COMPLETION:
        st.session_state.current = len(result.frames) - 1
        st.session_state.running = False

    else:
        st.session_state.current = 0
        st.session_state.running = True


def next_step():
    frames = st.session_state.frames

    if st.session_state.current < len(frames) - 1:
        st.session_state.current += 1
    else:
        st.session_state.running = False


def draw_graph(frame):
    width = 700
    height = 460

    cx = width / 2
    cy = height / 2

    radius = 175
    node_radius = 21

    positions = {}

    for i in range(frame.p):
        angle = (
            2 * math.pi * i / frame.p
            - math.pi / 2
        )

        positions[i] = (
            cx + radius * math.cos(angle),
            cy + radius * math.sin(angle),
        )

    if frame.p == 1:
        positions[0] = (cx, cy)

    directed = any(
        frame.W[i][j] != frame.W[j][i]
        for i in range(frame.p)
        for j in range(frame.p)
    )

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="700" height="460" '
        'viewBox="0 0 700 460">',

        '<rect width="700" height="460" fill="white"/>',

        '<defs>'
        '<marker id="arrow" markerWidth="8" '
        'markerHeight="8" refX="7" refY="3" '
        'orient="auto">'
        '<path d="M0,0 L7,3 L0,6 Z" fill="#64748b"/>'
        '</marker>'
        '</defs>',
    ]

    for i in range(frame.p):
        for j in range(frame.p):
            weight = frame.W[i][j]

            if i == j or weight == INF:
                continue

            if not directed and j < i:
                continue

            x1, y1 = positions[i]
            x2, y2 = positions[j]

            dx = x2 - x1
            dy = y2 - y1

            length = math.hypot(dx, dy)

            ux = dx / length
            uy = dy / length

            offset = 0

            if (
                directed
                and frame.W[j][i] != INF
            ):
                offset = 8

            x1 -= uy * offset
            y1 += ux * offset

            x2 -= uy * offset
            y2 += ux * offset

            selected = (
                frame.Pi[j] == i + 1
                or (
                    not directed
                    and frame.Pi[i] == j + 1
                )
            )

            color = (
                "#2563eb"
                if selected
                else "#9ca3af"
            )

            arrow = (
                'marker-end="url(#arrow)"'
                if directed
                else ""
            )

            parts.append(
                f'<line '
                f'x1="{x1 + ux * node_radius}" '
                f'y1="{y1 + uy * node_radius}" '
                f'x2="{x2 - ux * node_radius}" '
                f'y2="{y2 - uy * node_radius}" '
                f'stroke="{color}" '
                f'stroke-width="{3 if selected else 2}" '
                f'{arrow}/>'
            )

            mx = (x1 + x2) / 2 - uy * 13
            my = (y1 + y2) / 2 + ux * 13

            parts.append(
                f'<text x="{mx}" y="{my}" '
                f'font-size="15" '
                f'font-weight="bold" '
                f'text-anchor="middle" '
                f'fill="#111827">'
                f'{format_weight(weight)}'
                f'</text>'
            )

    for i in range(frame.p):
        x, y = positions[i]

        if frame.u == i + 1:
            color = "#facc15"
        elif frame.inQ[i] == 0:
            color = "#60a5fa"
        else:
            color = "#ffffff"

        parts.append(
            f'<circle cx="{x}" cy="{y}" '
            f'r="{node_radius}" '
            f'fill="{color}" '
            f'stroke="#334155" stroke-width="2"/>'
        )

        parts.append(
            f'<text x="{x}" y="{y + 5}" '
            f'font-size="16" '
            f'font-weight="bold" '
            f'text-anchor="middle" '
            f'fill="#111827">'
            f'{i + 1}</text>'
        )

        if i + 1 == frame.s:
            parts.append(
                f'<text x="{x}" y="{y - 30}" '
                f'font-size="15" '
                f'text-anchor="middle" '
                f'fill="#2563eb">s</text>'
            )

    parts.append("</svg>")

    svg = "".join(parts)

    encoded = base64.b64encode(
        svg.encode("utf-8")
    ).decode("ascii")

    st.image(
        f"data:image/svg+xml;base64,{encoded}",
        width=700,
    )


def draw_table(frame):
    data = {
        "Переменная": [
            "T",
            "Pi",
            "inQ",
        ],
    }

    for i in range(frame.p):
        data[str(i + 1)] = [
            format_weight(frame.T[i]),
            str(frame.Pi[i]),
            str(frame.inQ[i]),
        ]

    st.table(data)


def draw_result(frame):
    distances = ", ".join(
        format_weight(value)
        for value in frame.T
    )

    queue = ", ".join(
        str(i + 1)
        for i, value in enumerate(frame.inQ)
        if value == 1
    )

    st.write(f"**T = ({distances})**")
    st.write(f"**Pi = {frame.Pi}**")
    st.write(f"**Q = {{{queue}}}**")

    result = st.session_state.result

    completed = not st.session_state.running

    if completed:
        controller_ticks = result.tick_count
        view_ticks = result.view_tick_count
    else:
        controller_ticks = frame.tick_count
        view_ticks = frame.view_tick_count

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Controller tick",
        controller_ticks,
    )

    c2.metric(
        "View tick",
        view_ticks,
    )

    c3.metric(
        "Всего tick",
        controller_ticks + view_ticks,
    )

    if completed:
        st.success("Алгоритм завершён.")

        st.subheader("Кратчайшие пути")

        for target in range(1, frame.p + 1):
            path = restore_path(
                result.Pi,
                frame.s,
                target,
            )

            if not path:
                st.write(
                    f"Вершина {target}: недостижима"
                )
            else:
                path_text = " → ".join(
                    map(str, path)
                )

                distance = format_weight(
                    result.T[target - 1]
                )

                st.write(
                    f"{path_text}; длина: {distance}"
                )

    elif frame.u == 0:
        st.info("Начальное состояние.")

    else:
        st.info(
            f"Обработана вершина {frame.u}."
        )


def main():
    initialize_state()

    st.title("Алгоритм Дейкстры")

    st.caption(
        "Визуализатор кратчайших путей на CIAO"
    )

    with st.sidebar:
        st.header("Исходные данные")

        st.number_input(
            "Количество вершин",
            min_value=1,
            max_value=12,
            key="vertex_count",
            disabled=st.session_state.running,
        )

        st.number_input(
            "Исходная вершина s",
            min_value=1,
            max_value=12,
            key="source",
            disabled=st.session_state.running,
        )

        st.checkbox(
            "Ориентированный граф",
            key="directed",
            disabled=st.session_state.running,
        )

        st.text_area(
            "Матрица весов W",
            key="matrix_text",
            height=220,
            disabled=st.session_state.running,
        )

        st.caption(
            "inf — отсутствие дуги"
        )

        st.button(
            "Пример из отчёта",
            on_click=load_example,
            disabled=st.session_state.running,
        )

        st.button(
            "Случайный граф",
            on_click=random_graph,
            disabled=st.session_state.running,
        )

        mode_name = st.selectbox(
            "Режим выполнения",
            (
                "Пошаговый",
                "Автоматический",
            ),
            disabled=st.session_state.running,
        )

        mode = (
            CalculationMode.STEP_BY_STEP
            if mode_name == "Пошаговый"
            else CalculationMode.RUN_TO_COMPLETION
        )

        if st.button(
            "Запустить",
            disabled=st.session_state.running,
        ):
            try:
                start_calculation(mode)
                st.rerun()

            except ValueError as error:
                st.error(str(error))

        st.button(
            "Следующий шаг",
            on_click=next_step,
            disabled=not st.session_state.running,
        )

        st.button(
            "Сброс",
            on_click=reset_calculation,
        )

    frames = st.session_state.frames

    if not frames:
        st.info(
            "Введите данные и запустите алгоритм."
        )

        return

    index = st.session_state.current

    frame = frames[index]

    st.caption(
        f"Кадр {index + 1} из {len(frames)}"
    )

    st.progress(
        (index + 1) / len(frames)
    )

    st.subheader("Граф")

    draw_graph(frame)

    st.markdown(
        "⚪ Не обработана · "
        "🟡 Текущая · "
        "🔵 Обработана"
    )

    st.subheader("Таблица состояний")

    draw_table(frame)

    st.subheader("Результат")

    draw_result(frame)


if __name__ == "__main__":
    main()