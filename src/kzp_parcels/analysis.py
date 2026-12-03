"""Обчислення над посилками: відбір, множина, словник, підсумки та вартість за містами.

Функції повертають дані, а не текст: форматування виконує ``reporting``. Модуль не
відкриває файлів і не перевіряє конкретний підтип посилки: вартість обчислює сам
об'єкт через спільний метод ``delivery_cost``.
"""

from collections.abc import Iterable, Sequence
from typing import Final

from kzp_parcels.models import IN_TRANSIT, CityCost, Parcel, Priced, ReportSummary, by_days

NUMERIC_FIELDS: Final[frozenset[str]] = frozenset({"weight", "days"})
"""Властивості посилки, які можна підсумовувати в ``summarize``."""


def in_transit(parcels: Iterable[Parcel]) -> list[Parcel]:
    """Відбирає посилки зі статусом ``in_transit``, зберігаючи порядок файла."""
    return [parcel for parcel in parcels if parcel.status == IN_TRANSIT]


def cities(parcels: Iterable[Parcel]) -> set[str]:
    """Повертає множину унікальних міст: повтори зникають, порядок не гарантується."""
    return {parcel.city for parcel in parcels}


def count_by_city(parcels: Sequence[Parcel]) -> dict[str, int]:
    """Рахує посилки за містом; ключі відсортовано, тому звіт не залежить від порядку рядків."""
    return {
        city: sum(1 for parcel in parcels if parcel.city == city)
        for city in sorted(cities(parcels))
    }


def average_weight(parcels: Sequence[Parcel]) -> float | None:
    """Повертає середню вагу або ``None`` для порожнього набору замість ділення на нуль."""
    totals = summarize(parcels, "weight")
    count = totals["count"]
    return totals["weight"] / count if count else None


def longest_delivery(parcels: Iterable[Parcel]) -> Parcel | None:
    """Повертає першу посилку з найбільшим терміном або ``None`` для порожнього набору."""
    return max(parcels, key=by_days, default=None)


def summarize(
    parcels: Iterable[Parcel],
    *metrics: str,
    minimum_weight: float = 0.0,
    **labels: str,
) -> dict[str, float]:
    """Рахує кількість посилок із вагою не менше ``minimum_weight`` і суми вибраних властивостей.

    Позиційні ``metrics`` називають числові властивості (``weight``, ``days``), а іменовані
    ``labels`` перейменовують ключі результату: ``summarize(parcels, "weight", weight="total")``.
    Невідома метрика або підпис без метрики відхиляється ``ValueError``, щоб помилка не
    маскувалася неповним підсумком. Якщо після відбору посилок не лишилося, суми дорівнюють 0.0.
    """
    unknown = [metric for metric in metrics if metric not in NUMERIC_FIELDS]
    if unknown:
        raise ValueError("невідомі метрики: " + ", ".join(unknown))
    stray = [label for label in labels if label not in metrics]
    if stray:
        raise ValueError("підписи без метрик: " + ", ".join(stray))
    selected = [parcel for parcel in parcels if parcel.weight >= minimum_weight]
    result: dict[str, float] = {"count": len(selected)}
    for metric in metrics:
        total = sum(numeric_value(parcel, metric) for parcel in selected)
        result[labels.get(metric, metric)] = total
    return result


def numeric_value(parcel: Parcel, field: str) -> float:
    """Повертає числову властивість посилки за назвою як ``float`` для підсумовування."""
    if field not in NUMERIC_FIELDS:
        raise ValueError(f"поле {field} не є числовим")
    return float(getattr(parcel, field))


def total_cost(items: Iterable[Priced]) -> float:
    """Сумарна вартість доставлення для будь-яких об'єктів із методом ``delivery_cost()``.

    Функція не перевіряє клас елементів: достатньо, щоб кожен умів обчислити власну
    вартість (качина типізація). Новий підтип посилки не потребує змін тут.
    """
    return sum(item.delivery_cost() for item in items)


def average_cost_by_city(parcels: Sequence[Parcel]) -> tuple[CityCost, ...]:
    """Середня вартість доставлення за містами у сталому порядку міст – підсумок варіанта."""
    groups = {
        city: [parcel for parcel in parcels if parcel.city == city]
        for city in sorted(cities(parcels))
    }
    return tuple(
        CityCost(city, len(group), total_cost(group) / len(group)) for city, group in groups.items()
    )


def build_summary(parcels: Sequence[Parcel]) -> ReportSummary:
    """Збирає всі показники звіту для одного набору посилок у незмінний підсумок."""
    return ReportSummary(
        count=len(parcels),
        in_transit=tuple(parcel.tracking for parcel in in_transit(parcels)),
        average_weight=average_weight(parcels),
        longest=longest_delivery(parcels),
        cities=frozenset(cities(parcels)),
        count_by_city=count_by_city(parcels),
        city_costs=average_cost_by_city(parcels),
    )
