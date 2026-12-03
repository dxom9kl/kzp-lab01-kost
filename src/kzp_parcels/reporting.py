"""Детермінований текстовий звіт і його запис у файл UTF-8.

Модуль не читає CSV і не обчислює показників: він лише перетворює ``ReportData``
на текст зі сталим порядком рядків і записує його через ``with`` і ``Path.open``.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Final

from kzp_parcels.analysis import ReportData
from kzp_parcels.loader import ParcelRecord

TITLE: Final = "Звіт: доставлення посилок"
NO_DATA: Final = "немає даних"


def format_report(data: ReportData) -> str:
    """Форматує показники: сталий порядок рядків, два десяткові знаки, LF між рядками."""
    lines = [
        TITLE,
        f"Записів: {data['count']}",
        format_in_transit(data["in_transit"]),
        format_average(data["average_weight"]),
        format_longest(data["longest"]),
        f"Унікальних міст: {len(data['cities'])}",
    ]
    counts = data["count_by_city"]
    if counts:
        lines.append("Кількість за містами:")
        lines.extend(f"  {city}: {count}" for city, count in sorted(counts.items()))
    else:
        lines.append(f"Кількість за містами: {NO_DATA}")
    return "\n".join(lines) + "\n"


def format_in_transit(tracking_numbers: Sequence[str]) -> str:
    """Рядок про відібрані посилки: кількість і номери в порядку файла."""
    if not tracking_numbers:
        return "У дорозі: 0"
    return f"У дорозі: {len(tracking_numbers)} ({', '.join(tracking_numbers)})"


def format_average(value: float | None) -> str:
    """Рядок середньої ваги; ``None`` означає порожній набір."""
    if value is None:
        return f"Середня вага: {NO_DATA}"
    return f"Середня вага: {value:.2f} кг"


def format_longest(record: ParcelRecord | None) -> str:
    """Рядок про посилку з найбільшим терміном доставлення."""
    if record is None:
        return f"Найдовша доставка: {NO_DATA}"
    return f"Найдовша доставка: {record['days']} дн. ({record['tracking']}, {record['city']})"


def write_report(path: Path, text: str) -> None:
    """Створює каталог за потреби й записує звіт у UTF-8 із роздільником рядків LF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # with гарантує закриття файла навіть у разі помилки запису.
    with path.open("w", encoding="utf-8", newline="\n") as target:
        target.write(text)
