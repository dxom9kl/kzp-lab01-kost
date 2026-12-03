"""Обчислення над записами про посилки: відбір, множина, словник і підсумки.

Функції повертають дані, а не текст: форматування виконує ``reporting``.
Модуль не відкриває файлів, тому його можна тестувати на списках словників.
"""

from collections.abc import Iterable, Mapping, Sequence
from typing import Final, TypedDict

from kzp_parcels.loader import ParcelRecord

IN_TRANSIT: Final = "in_transit"
"""Статус посилок, які відбирає варіант 15."""

NUMERIC_FIELDS: Final[frozenset[str]] = frozenset({"weight", "days"})
"""Поля, які можна підсумовувати в ``summarize``."""


class ReportData(TypedDict):
    """Усі показники звіту, обчислені один раз для одного набору записів."""

    count: int
    in_transit: list[str]
    average_weight: float | None
    longest: ParcelRecord | None
    cities: set[str]
    count_by_city: dict[str, int]


def in_transit(records: Iterable[ParcelRecord]) -> list[ParcelRecord]:
    """Відбирає посилки зі статусом ``in_transit``, зберігаючи порядок файла."""
    return [record for record in records if record["status"] == IN_TRANSIT]


def cities(records: Iterable[ParcelRecord]) -> set[str]:
    """Повертає множину унікальних міст: повтори зникають, порядок не гарантується."""
    return {record["city"] for record in records}


def count_by_city(records: Sequence[ParcelRecord]) -> dict[str, int]:
    """Рахує посилки за містом; ключі відсортовано, тому звіт не залежить від порядку рядків."""
    return {
        city: sum(1 for record in records if record["city"] == city)
        for city in sorted(cities(records))
    }


def average_weight(records: Sequence[ParcelRecord]) -> float | None:
    """Повертає середню вагу або ``None`` для порожнього набору замість ділення на нуль."""
    totals = summarize(records, "weight")
    count = totals["count"]
    return totals["weight"] / count if count else None


def longest_delivery(records: Iterable[ParcelRecord]) -> ParcelRecord | None:
    """Повертає першу посилку з найбільшим терміном або ``None`` для порожнього набору."""
    return max(records, key=lambda record: record["days"], default=None)


def summarize(
    records: Iterable[ParcelRecord],
    *metrics: str,
    minimum_weight: float = 0.0,
    **labels: str,
) -> dict[str, float]:
    """Рахує кількість записів із вагою не менше ``minimum_weight`` і суми вибраних полів.

    Позиційні ``metrics`` називають числові поля (``weight``, ``days``), а іменовані
    ``labels`` перейменовують ключі результату: ``summarize(records, "weight", weight="total")``.
    Невідома метрика або підпис без метрики відхиляється ``ValueError``, щоб помилка не
    маскувалася неповним підсумком. Якщо після відбору записів не лишилося, суми дорівнюють 0.0.
    """
    unknown = [metric for metric in metrics if metric not in NUMERIC_FIELDS]
    if unknown:
        raise ValueError("невідомі метрики: " + ", ".join(unknown))
    stray = [label for label in labels if label not in metrics]
    if stray:
        raise ValueError("підписи без метрик: " + ", ".join(stray))
    selected = [record for record in records if record["weight"] >= minimum_weight]
    result: dict[str, float] = {"count": len(selected)}
    for metric in metrics:
        total = sum(numeric_value(record, metric) for record in selected)
        result[labels.get(metric, metric)] = total
    return result


def numeric_value(record: ParcelRecord, field: str) -> float:
    """Повертає числове поле запису за назвою як ``float`` для підсумовування."""
    values: Mapping[str, object] = record
    value = values[field]
    if not isinstance(value, int | float):
        raise ValueError(f"поле {field} не є числовим")
    return float(value)


def analyze(records: Sequence[ParcelRecord]) -> ReportData:
    """Збирає всі показники звіту для одного набору записів."""
    return ReportData(
        count=len(records),
        in_transit=[record["tracking"] for record in in_transit(records)],
        average_weight=average_weight(records),
        longest=longest_delivery(records),
        cities=cities(records),
        count_by_city=count_by_city(records),
    )
