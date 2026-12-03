"""Тести обчислень над об'єктами: відбір, множина, словник, підсумки, протокол і вартість."""

from collections.abc import Callable

import pytest

from kzp_parcels.analysis import (
    average_cost_by_city,
    average_weight,
    build_summary,
    cities,
    count_by_city,
    in_transit,
    longest_delivery,
    numeric_value,
    summarize,
    total_cost,
)
from kzp_parcels.models import CityCost, Parcel


class FixedPrice:
    """Сторонній об'єкт із delivery_cost(): качина типізація без спадкування від Parcel."""

    def __init__(self, cost: float) -> None:
        """Запам'ятовує сталу вартість."""
        self.cost = cost

    def delivery_cost(self) -> float:
        """Повертає сталу вартість."""
        return self.cost


def test_in_transit_keeps_only_status_and_order(parcels: list[Parcel]) -> None:
    """Відбір залишає лише in_transit у порядку файла."""
    assert [parcel.tracking for parcel in in_transit(parcels)] == ["UA-2", "EX-4"]


def test_in_transit_is_empty_when_everything_delivered(make_parcel: Callable[..., Parcel]) -> None:
    """Порожній результат відбору – коректний випадок, а не помилка."""
    assert in_transit([make_parcel(status="delivered")]) == []


def test_cities_collapse_duplicates(parcels: list[Parcel]) -> None:
    """Множина містить кожне місто один раз."""
    assert cities(parcels) == {"Київ", "Львів", "Одеса"}


def test_count_by_city_counts_duplicates_in_sorted_order(parcels: list[Parcel]) -> None:
    """Словник рахує повтори, а ключі впорядковано."""
    result = count_by_city(parcels)

    assert result == {"Київ": 2, "Львів": 2, "Одеса": 1}
    assert list(result) == ["Київ", "Львів", "Одеса"]


def test_count_by_city_does_not_depend_on_input_order(parcels: list[Parcel]) -> None:
    """Той самий словник для оберненого порядку посилок."""
    assert count_by_city(list(reversed(parcels))) == count_by_city(parcels)


def test_average_weight(parcels: list[Parcel]) -> None:
    """Середня вага п'яти посилок."""
    assert average_weight(parcels) == 6.0


def test_average_weight_of_empty_is_none() -> None:
    """Порожній набір не ділиться на нуль: результат None."""
    assert average_weight([]) is None


def test_longest_delivery_returns_first_maximum(parcels: list[Parcel]) -> None:
    """За однакового терміну повертається перша посилка у файлі."""
    longest = longest_delivery(parcels)

    assert longest is not None
    assert longest.tracking == "EX-4"


def test_longest_delivery_of_empty_is_none() -> None:
    """Порожній набір не має найдовшої доставки."""
    assert longest_delivery([]) is None


def test_summarize_without_metrics_counts_parcels(parcels: list[Parcel]) -> None:
    """Без позиційних метрик результат містить лише кількість."""
    assert summarize(parcels) == {"count": 5}


def test_summarize_metrics_and_labels(parcels: list[Parcel]) -> None:
    """*metrics задають суми, **labels перейменовують ключі, типовий поріг нічого не відсіює."""
    result = summarize(parcels, "weight", "days", weight="total_weight")

    assert result == {"count": 5, "total_weight": 30.0, "days": 14.0}


def test_summarize_minimum_weight_filters(parcels: list[Parcel]) -> None:
    """Іменований параметр відбирає посилки з вагою не менше порога."""
    assert summarize(parcels, "weight", minimum_weight=6.0) == {"count": 3, "weight": 24.0}


def test_summarize_empty_after_filter_keeps_zero_sums(parcels: list[Parcel]) -> None:
    """Якщо поріг відсіяв усе, метрики лишаються в результаті зі значенням 0.0."""
    assert summarize(parcels, "weight", minimum_weight=100.0) == {"count": 0, "weight": 0.0}


def test_summarize_rejects_unknown_metric(parcels: list[Parcel]) -> None:
    """Невідома назва властивості – явна помилка, а не неповний звіт."""
    with pytest.raises(ValueError, match="невідомі метрики: city"):
        summarize(parcels, "city")


def test_summarize_rejects_label_without_metric(parcels: list[Parcel]) -> None:
    """Підпис для метрики, якої не запитували, відхиляється."""
    with pytest.raises(ValueError, match="підписи без метрик: days"):
        summarize(parcels, "weight", days="Дні")


def test_numeric_value_rejects_text_property(make_parcel: Callable[..., Parcel]) -> None:
    """Текстову властивість не можна підсумовувати."""
    with pytest.raises(ValueError, match="поле city не є числовим"):
        numeric_value(make_parcel(), "city")


def test_total_cost_uses_each_parcels_own_formula(parcels: list[Parcel]) -> None:
    """Сума вартостей: чотири звичайні за своєю формулою й одна експрес за своєю."""
    assert total_cost(parcels) == 65.0 + 95.0 + 100.0 + 180.0 + 165.0


def test_total_cost_accepts_any_object_with_delivery_cost(parcels: list[Parcel]) -> None:
    """Функція працює через протокол: сторонній об'єкт без спадкування теж підходить."""
    assert total_cost([*parcels, FixedPrice(10.0)]) == 615.0
    assert total_cost([]) == 0


def test_average_cost_by_city(parcels: list[Parcel]) -> None:
    """Середня вартість за містами – незмінні CityCost у порядку назв міст."""
    assert average_cost_by_city(parcels) == (
        CityCost("Київ", 2, 97.5),
        CityCost("Львів", 2, 115.0),
        CityCost("Одеса", 1, 180.0),
    )


def test_average_cost_by_city_of_empty_is_empty() -> None:
    """Порожній набір дає порожній кортеж без ділення на нуль."""
    assert average_cost_by_city([]) == ()


def test_build_summary_collects_everything(parcels: list[Parcel]) -> None:
    """build_summary збирає всі показники звіту в незмінний ReportSummary."""
    summary = build_summary(parcels)

    assert summary.count == 5
    assert summary.in_transit == ("UA-2", "EX-4")
    assert summary.average_weight == 6.0
    assert summary.longest == parcels[3]
    assert summary.cities == frozenset({"Київ", "Львів", "Одеса"})
    assert summary.count_by_city == {"Київ": 2, "Львів": 2, "Одеса": 1}
    assert summary.city_costs == average_cost_by_city(parcels)
