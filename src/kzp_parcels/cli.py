"""Командний рядок: вхідний CSV, файл звіту, повідомлення про помилки й коди завершення.

Це єдина межа, де помилка даних перетворюється на текст для користувача;
модулі ``loader``, ``analysis`` і ``reporting`` не друкують нічого.
"""

import argparse
import contextlib
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from kzp_parcels import version
from kzp_parcels.analysis import build_summary
from kzp_parcels.errors import DataError
from kzp_parcels.loader import load_parcels
from kzp_parcels.reporting import format_report, write_report

PROGRAM: Final = "kzp-parcels"

EXIT_OK: Final = 0
"""Звіт сформовано й записано."""

EXIT_FAILURE: Final = 1
"""Помилка вхідних даних або файлів."""

EXIT_USAGE: Final = 2
"""Помилка аргументів командного рядка; цей код задає ``argparse``."""


def build_parser() -> argparse.ArgumentParser:
    """Описує аргументи: шлях до CSV, шлях до звіту та ``--version``."""
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Читає CSV про доставлення посилок і записує текстовий звіт.",
    )
    parser.add_argument(
        "input_csv",
        type=Path,
        help="вхідний CSV у UTF-8 із заголовком tracking,weight,city,status,days",
    )
    parser.add_argument(
        "output_report",
        type=Path,
        help="файл текстового звіту; каталог створюється за потреби",
    )
    parser.add_argument("--version", action="version", version=f"{PROGRAM} {version()}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Виконує програму й повертає код завершення.

    ``argv`` передається явно в тестах; ``None`` означає ``sys.argv[1:]``.
    """
    configure_streams()
    parser = build_parser()
    args = parser.parse_args(argv)
    if is_same_file(args.input_csv, args.output_report):
        parser.error("вхідний CSV і файл звіту мають бути різними файлами")
    try:
        parcels = load_parcels(args.input_csv)
        text = format_report(build_summary(parcels))
        write_report(args.output_report, text)
    except DataError as error:
        print_error("Помилка даних", error)
        return EXIT_FAILURE
    except OSError as error:
        print_error("Помилка запису звіту", error)
        return EXIT_FAILURE
    print(text, end="")
    print(f"Звіт записано у файл: {args.output_report}")
    return EXIT_OK


def is_same_file(first: Path, second: Path) -> bool:
    """Чи вказують два шляхи на один файл: звіт не повинен перезаписати вхідний CSV."""
    try:
        return first.resolve() == second.resolve() or (second.exists() and first.samefile(second))
    except OSError:
        return False


def configure_streams() -> None:
    """Перемикає stdout і stderr на UTF-8: консоль Windows може мати інше кодування."""
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8")


def print_error(prefix: str, error: Exception) -> None:
    """Виводить повідомлення й першопричину в stderr без traceback."""
    print(f"{prefix}: {error}", file=sys.stderr)
    cause = error.__cause__
    if cause is not None:
        print(f"  причина: {type(cause).__name__}: {cause}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
