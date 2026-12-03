"""Детермінований текстовий звіт і його запис у файл UTF-8.

Модуль не читає CSV і не обчислює показників: він перетворює ``ReportSummary`` на
текст зі сталим порядком рядків і записує його через ``with`` і ``Path.open``.
Текст звіту попередньої роботи збережено байт у байт; підсумок варіанта ЛР № 7 –
середня вартість доставлення за містами – додано окремим блоком у кінці.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from kzp_parcels.models import CityCost, Parcel, ReportSummary

TITLE: Final = "Звіт: доставлення посилок"
NO_DATA: Final = "немає даних"


def format_report(summary: ReportSummary) -> str:
    """Форматує показники: сталий порядок рядків, два десяткові знаки, LF між рядками."""
    lines = [
        TITLE,
        f"Записів: {summary.count}",
        format_in_transit(summary.in_transit),
        format_average(summary.average_weight),
        format_longest(summary.longest),
        f"Унікальних міст: {len(summary.cities)}",
        *format_counts(summary.count_by_city),
        *format_city_costs(summary.city_costs),
    ]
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


def format_longest(parcel: Parcel | None) -> str:
    """Рядок про посилку з найбільшим терміном доставлення."""
    if parcel is None:
        return f"Найдовша доставка: {NO_DATA}"
    return f"Найдовша доставка: {parcel.days} дн. ({parcel.tracking}, {parcel.city})"


def format_counts(counts: Mapping[str, int]) -> list[str]:
    """Блок «кількість за містами» у порядку назв міст."""
    if not counts:
        return [f"Кількість за містами: {NO_DATA}"]
    return [
        "Кількість за містами:",
        *(f"  {city}: {count}" for city, count in sorted(counts.items())),
    ]


def format_city_costs(city_costs: Sequence[CityCost]) -> list[str]:
    """Блок «середня вартість доставлення за містами» – новий підсумок ЛР № 7."""
    if not city_costs:
        return [f"Середня вартість доставлення за містами: {NO_DATA}"]
    return [
        "Середня вартість доставлення за містами:",
        *(
            f"  {item.city}: {item.average_cost:.2f} грн (посилок: {item.parcels})"
            for item in city_costs
        ),
    ]


def write_report(path: Path, text: str) -> None:
    """Створює каталог за потреби й записує звіт у UTF-8 із роздільником рядків LF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # with гарантує закриття файла навіть у разі помилки запису.
    with path.open("w", encoding="utf-8", newline="\n") as target:
        target.write(text)
