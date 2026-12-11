import streamlit as st

from labs.dejsner.binary_code.contracts import (
    CalculationMode,
    validate_number,
)

from labs.dejsner.binary_code.headless_run import (
    run_calculation,
)


st.set_page_config(
    page_title="CIAO — Binary Code",
    layout="wide",
)


def initialize_session():
    defaults = {
        "number": "6",
        "mode": "Пошаговый",
        "calculation": None,
        "current": 0,
        "completed": False,
        "error": "",
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def load_example():
    st.session_state.number = "6"


def reset_calculation():
    st.session_state.calculation = None
    st.session_state.current = 0
    st.session_state.completed = False
    st.session_state.error = ""


def start_calculation():
    reset_calculation()

    try:
        number = validate_number(
            st.session_state.number
        )

        if st.session_state.mode == "Пошаговый":
            mode = CalculationMode.STEP_BY_STEP

        else:
            mode = CalculationMode.RUN_TO_COMPLETION

        calculation = run_calculation(
            number,
            mode,
        )

        st.session_state.calculation = calculation

        count = len(calculation.frames)

        if mode == CalculationMode.RUN_TO_COMPLETION:
            st.session_state.current = count
            st.session_state.completed = True

        elif count == 0:
            st.session_state.completed = True

        else:
            st.session_state.current = 1

    except ValueError as error:
        st.session_state.error = str(error)


def next_step():
    calculation = st.session_state.calculation

    if calculation is None:
        return

    count = len(calculation.frames)

    if st.session_state.current < count:
        st.session_state.current += 1

    else:
        st.session_state.completed = True


def draw_bits(bits):
    st.subheader("Массив bits")

    if not bits:
        st.info("Массив пуст.")
        return

    for offset in range(0, len(bits), 12):
        part = bits[offset:offset + 12]

        columns = st.columns(len(part))

        for index, bit in enumerate(part):
            with columns[index]:
                st.metric(
                    label=f"bits[{offset + index}]",
                    value=str(bit),
                )


def draw_table(number, frames):
    st.subheader("Последовательное деление на 2")

    rows = []

    previous = number

    for frame in frames:
        rows.append({
            "Итерация": frame.idx,
            "N": previous,
            "N div 2": frame.N,
            "N mod 2": frame.bits[-1],
        })

        previous = frame.N

    if rows:
        st.table(rows)

    else:
        st.caption(
            "Итерации отсутствуют."
        )


def draw_calculation():
    calculation = st.session_state.calculation

    if calculation is None:
        st.info(
            "Введите число и нажмите «Запуск»."
        )

        return

    count = len(calculation.frames)

    current = st.session_state.current

    completed = st.session_state.completed

    frames = calculation.frames[:current]

    number = calculation.result.N0

    if frames:
        frame = frames[-1]

        current_number = frame.N
        bits = frame.bits
        idx = frame.idx

        controller_ticks = frame.tick_count
        view_ticks = frame.view_tick_count

        binary = frame.binary

    else:
        current_number = number

        bits = ()
        idx = 0

        controller_ticks = 0
        view_ticks = 0

        binary = "—"

    if completed:
        current_number = 0

        binary = calculation.binary

        controller_ticks = calculation.tick_count

        view_ticks = calculation.view_tick_count

    # ---------- Variables ----------

    col1, col2, col3 = st.columns(3)

    col1.metric("Исходное N", number)
    col2.metric("Текущее N", current_number)
    col3.metric("Индекс idx", idx)

    st.caption(
        f"Кадр {current} из {count}"
    )

    if count > 0:
        st.progress(current / count)

    # ---------- Visualization ----------

    draw_bits(bits)

    draw_table(number, frames)

    st.subheader("Двоичный код")

    st.code(binary, language=None)

    # ---------- Tick counters ----------

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Controller Tick",
        controller_ticks,
    )

    col2.metric(
        "View Tick",
        view_ticks,
    )

    col3.metric(
        "Всего Tick",
        controller_ticks + view_ticks,
    )

    if completed:
        st.success(
            f"Алгоритм завершён: "
            f"{number} = {binary}₂"
        )

    else:
        st.info(
            f"Выполнено итераций: {current}."
        )


def main():
    initialize_session()

    st.title(
        "Построение двоичного кода числа"
    )

    st.caption(
        "Эвристика не используется. "
        "Алгоритм последовательного деления на 2."
    )

    active = (
        st.session_state.calculation is not None
    )

    with st.sidebar:
        st.header("Управление")

        st.text_input(
            "Исходное число N",
            key="number",
            disabled=active,
        )

        st.selectbox(
            "Режим работы",
            options=(
                "Пошаговый",
                "Автоматический",
            ),
            key="mode",
            disabled=active,
        )

        st.button(
            "Пример из отчёта",
            on_click=load_example,
            disabled=active,
            use_container_width=True,
        )

        st.button(
            "Запуск",
            on_click=start_calculation,
            disabled=active,
            use_container_width=True,
        )

        st.button(
            "Следующий шаг",
            on_click=next_step,
            disabled=(
                not active
                or st.session_state.completed
            ),
            use_container_width=True,
        )

        st.button(
            "Сброс",
            on_click=reset_calculation,
            use_container_width=True,
        )

    if st.session_state.error:
        st.error(st.session_state.error)

    draw_calculation()


if __name__ == "__main__":
    main()