"""Streamlit-представление, не знающее о Runtime."""
import streamlit as st
from ..contracts import Phase, Presentation


def render(presentation: Presentation) -> None:
    data = presentation.data
    if data.phase is Phase.IDLE:
        st.info("Введите два числа и нажмите «Начать».")
        return
    a, b, count = st.columns(3)
    a.metric("a", data.a)
    b.metric("b", data.b)
    count.metric("Итерации / tick", f"{len(data.history)} / {data.tick_count}")
    scale = max(data.initial_a, data.initial_b, 1)
    st.progress(data.a / scale, text=f"a = {data.a}")
    st.progress(data.b / scale, text=f"b = {data.b}")
    if data.history:
        row = data.history[-1]
        st.write(f"**Последняя операция:** {row.a} = {row.quotient} × {row.b} + {row.remainder}")
        st.caption(f"Новые значения: a = {data.a}, b = {data.b}.")
        st.dataframe([{"Шаг": r.number, "a": r.a, "b": r.b, "Частное": r.quotient, "Остаток": r.remainder} for r in data.history], hide_index=True)
    else:
        st.caption("Таблица заполняется после первого шага.")
    if data.phase is Phase.COMPLETED:
        st.success(presentation.status)
    else:
        st.caption(presentation.status)
