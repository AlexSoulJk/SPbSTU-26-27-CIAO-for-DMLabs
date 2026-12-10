"""Запуск веб-интерфейса с собственным Runtime на сессию браузера."""
import sys
from pathlib import Path
from time import monotonic

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st
from labs.machnev.euclidean_algorithm.contracts import parse_input
from labs.machnev.euclidean_algorithm.session import LabSession
from labs.machnev.euclidean_algorithm.ui.web_window import render


def main() -> None:
    st.set_page_config(page_title="CIAO — алгоритм Евклида", layout="centered")
    st.title("Алгоритм Евклида")
    st.caption("Визуализатор CIAO · деление с остатком")
    state = st.session_state
    if "lab_session" not in state:
        state.lab_session = LabSession()
        state.automatic = False
        state.last_tick_at = 0.0
        state.input_a = "252"
        state.input_b = "105"
        state.error = ""

    @st.fragment(run_every=0.2 if state.automatic else None)
    def panel() -> None:
        session = state.lab_session
        p = session.presentation

        def load_example() -> None:
            state.input_a, state.input_b = "252", "105"
            state.error = ""

        left, right = st.columns(2)
        left.text_input("Число a", key="input_a", disabled=not p.can_start)
        right.text_input("Число b", key="input_b", disabled=not p.can_start)
        st.button("Пример", on_click=load_example, disabled=not p.can_start)
        delay = st.slider("Задержка между шагами, мс", 200, 1500, 700, 100)
        buttons = st.columns(5)
        start = buttons[0].button("Начать", disabled=not p.can_start)
        step = buttons[1].button("Шаг", disabled=not p.can_step or state.automatic)
        auto = buttons[2].button("Авто", disabled=not p.can_step or state.automatic)
        pause = buttons[3].button("Пауза", disabled=not state.automatic)
        reset = buttons[4].button("Сброс", disabled=not p.can_reset)
        if start:
            try:
                request = parse_input(state.input_a, state.input_b)
            except ValueError as exc:
                state.error = str(exc)
            else:
                state.error = ""
                session.start(request)
                st.rerun()
        if reset:
            state.automatic = False
            state.error = ""
            session.reset()
            st.rerun()
        if step:
            session.step()
            st.rerun()
        if auto:
            state.automatic = True
            state.last_tick_at = monotonic()
            st.rerun()
        if pause:
            state.automatic = False
            st.rerun()
        if state.automatic and session.presentation.can_step and monotonic() - state.last_tick_at >= delay / 1000:
            session.step()
            state.last_tick_at = monotonic()
            if not session.presentation.can_step:
                state.automatic = False
                st.rerun()
        if state.error:
            st.error(state.error)
        render(session.presentation)

    panel()


if __name__ == "__main__":
    main()
