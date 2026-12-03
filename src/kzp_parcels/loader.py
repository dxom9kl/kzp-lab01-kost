"""Читання CSV про доставлення посилок і перетворення рядків на об'єкти ``Parcel``.

Модуль не друкує звіту й не обчислює показників: він читає файл через
``csv.DictReader`` з явним UTF-8, перевіряє заголовок, перетворює текст на числа
та створює підтип посилки за кодом служби в номері відстеження. Інваріанти
значень перевіряє сама модель; loader лише додає до її помилки номер рядка.
"""

import csv
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from kzp_parcels.errors import DataError
from kzp_parcels.models import ExpressParcel, Parcel, RegularParcel

FIELDS: Final[tuple[str, ...]] = ("tracking", "weight", "city", "status", "days")
"""Стовпці CSV варіанта 15; заголовок має містити рівно їх."""

EXPRESS_PREFIX: Final = "EX-"
"""Код служби в номері відстеження, за яким посилка стає ``ExpressParcel``."""

BOM: Final = "﻿"
"""Позначка порядку байтів, яку Excel і Блокнот додають на початок файла UTF-8."""


def load_parcels(path: Path) -> list[Parcel]:
    """Читає CSV-файл і повертає посилки в порядку рядків файла.

    Файл без рядка заголовка вважається помилкою, а файл лише із заголовком дає
    порожній список. Будь-яка помилка читання чи значення стає ``DataError`` з
    назвою файла або номером рядка; першопричина зберігається через ``raise ... from``.

    Raises:
        DataError: файл недоступний, не в UTF-8, має хибний заголовок або хибне значення.
    """
    try:
        with path.open("r", encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            reader.fieldnames = check_header(reader.fieldnames, path)
            return [build_parcel(row, number) for number, row in enumerate(reader, start=2)]
    except OSError as error:
        raise DataError(f"не вдалося прочитати файл {path}") from error
    except UnicodeDecodeError as error:
        raise DataError(f"файл {path} не в кодуванні UTF-8") from error
    except csv.Error as error:
        raise DataError(f"пошкоджений CSV у файлі {path}") from error


def check_header(fieldnames: Sequence[str] | None, path: Path) -> list[str]:
    """Перевіряє заголовок і повертає нормалізовані назви стовпців.

    Порядок стовпців не важливий, бо ``DictReader`` зіставляє значення за назвою;
    пробіли навколо назв і BOM перед першою назвою прибираються.
    """
    if fieldnames is None:
        raise DataError(f"файл {path} порожній: немає рядка заголовка")
    names = [name.strip() for name in fieldnames]
    if names:
        names[0] = names[0].removeprefix(BOM)
    problems = []
    missing = [field for field in FIELDS if field not in names]
    extra = [name for name in names if name not in FIELDS]
    if missing:
        problems.append("відсутні стовпці: " + ", ".join(missing))
    if extra:
        problems.append("зайві стовпці: " + ", ".join(extra))
    if not problems and len(names) != len(FIELDS):
        problems.append("повторні стовпці")
    if problems:
        raise DataError(f"файл {path}: неправильний заголовок CSV ({'; '.join(problems)})")
    return names


def build_parcel(row: Mapping[str | None, object], number: int) -> Parcel:
    """Фабрика: перетворює рядок ``DictReader`` на ``RegularParcel`` або ``ExpressParcel``.

    Текст перетворюється на числа тут, на межі введення. Інваріанти (додатна вага,
    невід'ємний термін, відомий статус) перевіряє конструктор моделі, а його
    ``TypeError`` чи ``ValueError`` стає ``DataError`` з номером рядка ``number``
    (заголовок має номер 1).
    """
    if row.get(None) is not None:
        raise DataError(f"рядок {number}: зайві значення після поля {FIELDS[-1]}")
    values = {field: required_value(row, field, number) for field in FIELDS}
    weight = parse_float(values["weight"], "weight", number)
    days = parse_int(values["days"], "days", number)
    parcel_type = parcel_type_for(values["tracking"])
    try:
        return parcel_type(values["tracking"], weight, values["city"], values["status"], days)
    except (TypeError, ValueError) as error:
        raise DataError(f"рядок {number}: {error}") from error


def parcel_type_for(tracking: str) -> type[Parcel]:
    """Обирає підтип за кодом служби: ``EX-`` – експрес, інакше звичайна посилка."""
    return ExpressParcel if tracking.startswith(EXPRESS_PREFIX) else RegularParcel


def required_value(row: Mapping[str | None, object], field: str, number: int) -> str:
    """Повертає непорожнє значення поля без пробілів навколо."""
    value = row.get(field)
    if not isinstance(value, str):
        # DictReader підставляє None для полів, яких у короткому рядку немає.
        raise DataError(f"рядок {number}: відсутнє значення поля {field}")
    text = value.strip()
    if not text:
        raise DataError(f"рядок {number}: поле {field} порожнє")
    return text


def parse_float(text: str, field: str, number: int) -> float:
    """Перетворює текст на число з плаваючою крапкою; дозволені лише цифри ASCII."""
    try:
        value = float(text)
    except ValueError as error:
        raise DataError(
            f"рядок {number}: поле {field} має бути числом, отримано {text!r}"
        ) from error
    if not text.isascii():
        # float() приймає цифри інших писемностей, наприклад повноширинні.
        raise DataError(f"рядок {number}: поле {field} містить не-ASCII цифри: {text!r}")
    return value


def parse_int(text: str, field: str, number: int) -> int:
    """Перетворює текст на ціле число; дозволені лише цифри ASCII."""
    try:
        value = int(text)
    except ValueError as error:
        raise DataError(
            f"рядок {number}: поле {field} має бути цілим числом, отримано {text!r}"
        ) from error
    if not text.isascii():
        raise DataError(f"рядок {number}: поле {field} містить не-ASCII цифри: {text!r}")
    return value
