# Числа Стирлинга второго рода

Визуализатор алгоритма вычисления чисел Стирлинга второго рода `S(m, n)` с линейной памятью `d = min(n, m − n + 1)` на фреймворке CIAO. Поддерживаются граничные проверки и оба режима пересчёта рабочего массива `D[1..d]` (диагональный и столбцовый).

Запуск графического интерфейса (Tkinter) из корня репозитория:

```powershell
python -m labs.khaimin.stirling_numbers.interactive_run
```

Запуск веб-версии (Streamlit):

```powershell
streamlit run labs/khaimin/stirling_numbers/web_run.py
```

Запуск без GUI:

```powershell
python -m labs.khaimin.stirling_numbers.headless_run
```
