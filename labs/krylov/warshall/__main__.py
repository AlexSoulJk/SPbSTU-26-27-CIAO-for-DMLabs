import argparse
from pathlib import Path
from . import parsing as model
from .headless_run import frames


def main():
    parser = argparse.ArgumentParser(description=model.title)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--console', action='store_true', help='вывести шаги в терминал')
    mode.add_argument('--drawio', type=Path, help='экспортировать граф автоматов')
    parser.add_argument('--input', nargs='+', help='значения полей для консольного режима')
    args = parser.parse_args()
    if args.input and not args.console:
        parser.error('--input используется вместе с --console')
    if args.drawio:
        from ciao.visualization.drawio import export_program_drawio
        from .program import build_program
        export_program_drawio(build_program()[0], args.drawio)
    elif args.console:
        values = args.input or model.example
        if len(values) != len(model.fields):
            parser.error('Ожидаются поля: ' + ', '.join(model.fields))
        try:
            task = model.prepare(*values)
        except ValueError as exc:
            parser.error(str(exc))
        for index, frame in enumerate(frames(task), 1):
            print(f'{index}. {frame.note}')
        print(frame.rows)
    else:
        from .interactive_run import main as launch
        launch()


if __name__ == '__main__':
    main()
