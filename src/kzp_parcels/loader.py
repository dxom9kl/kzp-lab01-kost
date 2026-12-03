"""Читання CSV про доставлення посилок і перетворення рядків на типізовані записи.

Модуль не друкує звіту й не обчислює показників: він читає файл через
``csv.DictReader`` з явним UTF-8, перевіряє заголовок і кожне поле та повертає
список словників, у яких вага є ``float``, термін – ``int``, а статус нормалізовано.
"""

import csv
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final, TypedDict

from kzp_parcels.errors import DataError

FIELDS: Final[tuple[str, ...]] = ("tracking", "weight", "city", "status", "days")
"""Стовпці CSV варіанта 15; заголовок має містити рівно їх."""

STATUSES: Final[frozenset[str]] = frozenset({"delivered", "in_transit"})
"""Допустимі значення статусу після нормалізації до нижнього регістру."""

BOM: Final = "\ufeff"
"""Позначка порядку байтів, яку Excel і Блокнот додають на початок файла UTF-8."""


class ParcelRecord(TypedDict):
    """Типізований запис про посилку: звичайний ``dict`` із перевіреними значеннями."""

    tracking: str
    weight: float
    city: str
    status: str
    days: int


def load_records(path: Path) -> list[ParcelRecord]:
    """Читає CSV-файл і повертає записи в порядку рядків файла.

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
            return [parse_row(row, number) for number, row in enumerate(reader, start=2)]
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


def parse_row(row: Mapping[str | None, object], number: int) -> ParcelRecord:
    """Перетворює один рядок ``DictReader`` на типізований запис.

    ``number`` – номер фізичного рядка файла (заголовок має номер 1), він входить
    у кожне повідомлення про помилку.
    """
    if row.get(None) is not None:
        raise DataError(f"рядок {number}: зайві значення після поля {FIELDS[-1]}")
    values = {field: required_value(row, field, number) for field in FIELDS}
    return ParcelRecord(
        tracking=values["tracking"],
        weight=parse_weight(values["weight"], number),
        city=values["city"],
        status=parse_status(values["status"], number),
        days=parse_days(values["days"], number),
    )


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


def parse_weight(text: str, number: int) -> float:
    """Перетворює вагу в кілограмах: скінченне число, більше нуля."""
    try:
        weight = float(text)
    except ValueError as error:
        raise DataError(
            f"рядок {number}: поле weight має бути числом, отримано {text!r}"
        ) from error
    if not text.isascii():
        # float() приймає цифри інших писемностей, наприклад повноширинні.
        raise DataError(f"рядок {number}: поле weight містить не-ASCII цифри: {text!r}")
    if not math.isfinite(weight) or weight <= 0:
        raise DataError(
            f"рядок {number}: поле weight має бути додатним скінченним числом, отримано {text!r}"
        )
    return weight


def parse_days(text: str, number: int) -> int:
    """Перетворює термін доставлення в днях: ціле число, не менше нуля."""
    try:
        days = int(text)
    except ValueError as error:
        raise DataError(
            f"рядок {number}: поле days має бути цілим числом, отримано {text!r}"
        ) from error
    if not text.isascii():
        raise DataError(f"рядок {number}: поле days містить не-ASCII цифри: {text!r}")
    if days < 0:
        raise DataError(f"рядок {number}: поле days не може бути від'ємним, отримано {text!r}")
    return days


def parse_status(text: str, number: int) -> str:
    """Нормалізує статус до нижнього регістру й перевіряє його за ``STATUSES``."""
    status = text.lower()
    if status not in STATUSES:
        allowed = ", ".join(sorted(STATUSES))
        raise DataError(f"рядок {number}: невідомий статус {text!r}; допустимі: {allowed}")
    return status
