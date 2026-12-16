"""Tkinter-окно визуализатора вычитания, не связанное с Runtime."""
from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk
from ciao.visualization import BaseWindow, UIErrorInfo
from ..contracts import ControlsPresentation, DataPresentation, Mode, Phase, StartInput, StatusPresentation
class Window(ttk.Frame, BaseWindow):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self.columnconfigure(0, weight=1); self.rowconfigure(3, weight=1)
        self._a=tk.StringVar(value="1, 2, 3"); self._b=tk.StringVar(value="2, 4")
        self._mode=tk.StringVar(value=Mode.STEP_BY_STEP.value)
        inputs=ttk.LabelFrame(self,text="Исходные множества",padding=10);inputs.grid(row=0,column=0,sticky="ew")
        inputs.columnconfigure(1,weight=1)
        ttk.Label(inputs,text="A:").grid(row=0,column=0,sticky="w",padx=(0,8),pady=4)
        self.a_entry=ttk.Entry(inputs,textvariable=self._a);self.a_entry.grid(row=0,column=1,sticky="ew",pady=4)
        ttk.Label(inputs,text="B:").grid(row=1,column=0,sticky="w",padx=(0,8),pady=4)
        self.b_entry=ttk.Entry(inputs,textvariable=self._b);self.b_entry.grid(row=1,column=1,sticky="ew",pady=4)
        ttk.Label(inputs,text="Целые числа через запятую, без повторов").grid(row=2,column=1,sticky="w")
        ttk.Label(inputs,text="Режим:").grid(row=3,column=0,sticky="w",padx=(0,8),pady=(8,0))
        self.mode_box=ttk.Combobox(inputs,textvariable=self._mode,state="readonly",values=(Mode.STEP_BY_STEP.value,Mode.RUN_TO_COMPLETION.value),width=24)
        self.mode_box.grid(row=3,column=1,sticky="w",pady=(8,0))
        metrics=ttk.LabelFrame(self,text="Текущее состояние",padding=10);metrics.grid(row=1,column=0,sticky="ew",pady=(10,0))
        for c in range(4):metrics.columnconfigure(c,weight=1)
        self._i=ttk.Label(metrics,font=("Segoe UI",10,"bold"));self._j=ttk.Label(metrics,font=("Segoe UI",10,"bold"));self._cmp=ttk.Label(metrics);self._match=ttk.Label(metrics,font=("Segoe UI",10,"bold"))
        for c,w in enumerate((self._i,self._j,self._cmp,self._match)):w.grid(row=0,column=c,sticky="w",padx=5)
        visual=ttk.LabelFrame(self,text="Проверяемая пара и результат",padding=10);visual.grid(row=2,column=0,sticky="ew",pady=(10,0))
        self._a_view=ttk.Label(visual,font=("Consolas",12,"bold"));self._b_view=ttk.Label(visual,font=("Consolas",12,"bold"));self._result=ttk.Label(visual,font=("Segoe UI",13,"bold"),foreground="#176b45")
        self._a_view.grid(row=0,column=0,sticky="w",pady=3);self._b_view.grid(row=1,column=0,sticky="w",pady=3);self._result.grid(row=2,column=0,sticky="w",pady=(8,0))
        history=ttk.LabelFrame(self,text="История сравнений",padding=8);history.grid(row=3,column=0,sticky="nsew",pady=(10,0));history.columnconfigure(0,weight=1);history.rowconfigure(0,weight=1)
        self.log=tk.Listbox(history,height=8,font=("Consolas",10),activestyle="none");self.log.grid(row=0,column=0,sticky="nsew")
        scroll=ttk.Scrollbar(history,orient="vertical",command=self.log.yview);scroll.grid(row=0,column=1,sticky="ns");self.log.configure(yscrollcommand=scroll.set)
        footer=ttk.Frame(self);footer.grid(row=4,column=0,sticky="ew",pady=(9,0));footer.columnconfigure(0,weight=1)
        self.status=ttk.Label(footer,anchor="center");self.status.grid(row=0,column=0,sticky="ew",pady=(0,7))
        bar=ttk.Frame(footer);bar.grid(row=1,column=0)
        self.init_button=ttk.Button(bar,text="Начать");self.next_button=ttk.Button(bar,text="Следующий шаг");self.reset_button=ttk.Button(bar,text="Сброс");self.finish_button=ttk.Button(bar,text="Завершить")
        for col,button in enumerate((self.init_button,self.next_button,self.reset_button,self.finish_button)):button.grid(row=0,column=col,padx=4)
        self.render_data(DataPresentation((),(),0,0,None,None,(),0,False,Phase.IDLE));self.render_controls(ControlsPresentation(True,True,False,False,False,False));self.render_status(StatusPresentation("Введите множества и нажмите «Начать»"))
    @staticmethod
    def _parse(raw:str)->tuple[int,...]:
        values=tuple(int(x) for x in raw.replace(";",",").split(",") if x.strip())
        if len(values)!=len(set(values)):raise ValueError("В множестве не должно быть повторяющихся элементов.")
        return values
    def read_start_input(self)->StartInput:
        try:a=self._parse(self._a.get());b=self._parse(self._b.get())
        except ValueError as exc:raise ValueError("Введите целые числа через запятую. "+str(exc)) from exc
        return StartInput(a,b,Mode(self._mode.get()))
    def render_data(self,p:DataPresentation)->None:
        if p.phase is Phase.IDLE or p.comparisons == 0:
            self.log.delete(0, tk.END)
        self._i.configure(text=f"Индекс A: {p.last_i+1 if p.last_i is not None else '—'}")
        self._j.configure(text=f"Индекс B: {p.last_j+1 if p.last_j is not None else '—'}")
        self._cmp.configure(text=f"Сравнений: {p.comparisons}")
        self._match.configure(text="Совпадение" if p.matched else ("Нет совпадения" if p.comparisons else "Ожидание"))

        def fmt(values: tuple[int, ...], selected: int | None) -> str:
            return "[" + ", ".join(
                f"⟦{value}⟧" if index == selected and p.phase is Phase.RUNNING else str(value)
                for index, value in enumerate(values)
            ) + "]"

        self._a_view.configure(text="A  " + fmt(p.a, p.last_i))
        self._b_view.configure(text="B  " + fmt(p.b, p.last_j))
        self._result.configure(text="A ∖ B = {" + ", ".join(map(str, p.result)) + "}")
        if p.comparisons > self.log.size():
            x = p.a[p.last_i] if p.last_i is not None else "—"
            y = p.b[p.last_j] if p.last_j is not None else "—"
            if p.matched:
                verdict = "найдено в B, элемент исключён"
            elif p.last_j == len(p.b) - 1:
                verdict = "не найдено в B, S(x)"
            else:
                verdict = "не совпадают, продолжаем поиск"
            self.log.insert(tk.END, f"#{p.comparisons}: {x} = {y}  →  {verdict}")
            self.log.see(tk.END)
    def render_controls(self,p:ControlsPresentation)->None:
        for button,visible,enabled in ((self.init_button,p.show_start,True),(self.next_button,p.show_next,p.next_enabled),(self.reset_button,p.show_reset,True),(self.finish_button,p.show_finish,True)):
            if visible:button.grid()
            else:button.grid_remove()
            button.state(["!disabled"] if enabled else ["disabled"])
        state="normal" if p.inputs_enabled else "disabled";self.a_entry.configure(state=state);self.b_entry.configure(state=state);self.mode_box.configure(state="readonly" if p.inputs_enabled else "disabled")
    def render_status(self,p:StatusPresentation)->None:self.status.configure(text=p.text)
    def show_error(self,error:UIErrorInfo)->None:messagebox.showerror(error.title,error.message,parent=self)





