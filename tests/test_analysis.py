"""Тести обчислень: відбір, множина, словник, середнє, найдовша доставка та summarize."""

from collections.abc import Callable

import pytest

from kzp_parcels.analysis import (
    analyze,
    average_weight,
    cities,
    count_by_city,
    in_transit,
    longest_delivery,
    numeric_value,
    summarize,
)
from kzp_parcels.loader import ParcelRecord


def test_in_transit_keeps_only_status_and_order(records: list[ParcelRecord]) -> None:
    """Відбір залишає лише in_transit у порядку файла."""
    assert [record["tracking"] for record in in_transit(records)] == ["UA-2", "EX-4"]


def test_in_transit_is_empty_when_everything_delivered(
    make_record: Callable[..., ParcelRecord],
) -> None:
    """Порожній результат відбору – коректний випадок, а не помилка."""
    assert in_transit([make_record(status="delivered")]) == []


def test_cities_collapse_duplicates(records: list[ParcelRecord]) -> None:
    """Множина містить кожне місто один раз."""
    assert cities(records) == {"Київ", "Львів", "Одеса"}


def test_count_by_city_counts_duplicates_in_sorted_order(records: list[ParcelRecord]) -> None:
    """Словник рахує повтори, а ключі впорядковано."""
    result = count_by_city(records)

    assert result == {"Київ": 2, "Львів": 2, "Одеса": 1}
    assert list(result) == ["Київ", "Львів", "Одеса"]


def test_count_by_city_does_not_depend_on_input_order(records: list[ParcelRecord]) -> None:
    """Той самий словник для оберненого порядку рядків."""
    assert count_by_city(list(reversed(records))) == count_by_city(records)


def test_average_weight(records: list[ParcelRecord]) -> None:
    """Середня вага п'яти записів."""
    assert average_weight(records) == 6.0


def test_average_weight_of_empty_is_none() -> None:
    """Порожній набір не ділиться на нуль: результат None."""
    assert average_weight([]) is None


def test_longest_delivery_returns_first_maximum(records: list[ParcelRecord]) -> None:
    """За однакового терміну повертається перша посилка у файлі."""
    longest = longest_delivery(records)

    assert longest is not None
    assert longest["tracking"] == "EX-4"


def test_longest_delivery_of_empty_is_none() -> None:
    """Порожній набір не має найдовшої доставки."""
    assert longest_delivery([]) is None


def test_summarize_without_metrics_counts_records(records: list[ParcelRecord]) -> None:
    """Без позиційних метрик результат містить лише кількість."""
    assert summarize(records) == {"count": 5}


def test_summarize_metrics_and_labels(records: list[ParcelRecord]) -> None:
    """*metrics задають суми, **labels перейменовують ключі, типовий поріг нічого не відсіює."""
    result = summarize(records, "weight", "days", weight="total_weight")

    assert result == {"count": 5, "total_weight": 30.0, "days": 14.0}


def test_summarize_minimum_weight_filters(records: list[ParcelRecord]) -> None:
    """Іменований параметр відбирає записи з вагою не менше порога."""
    assert summarize(records, "weight", minimum_weight=6.0) == {"count": 3, "weight": 24.0}


def test_summarize_empty_after_filter_keeps_zero_sums(records: list[ParcelRecord]) -> None:
    """Якщо поріг відсіяв усе, метрики лишаються в результаті зі значенням 0.0."""
    assert summarize(records, "weight", minimum_weight=100.0) == {"count": 0, "weight": 0.0}


def test_summarize_rejects_unknown_metric(records: list[ParcelRecord]) -> None:
    """Невідома назва поля – явна помилка, а не неповний звіт."""
    with pytest.raises(ValueError, match="невідомі метрики: city"):
        summarize(records, "city")


def test_summarize_rejects_label_without_metric(records: list[ParcelRecord]) -> None:
    """Підпис для метрики, якої не запитували, відхиляється."""
    with pytest.raises(ValueError, match="підписи без метрик: days"):
        summarize(records, "weight", days="Дні")


def test_numeric_value_rejects_text_field(make_record: Callable[..., ParcelRecord]) -> None:
    """Текстове поле не можна підсумовувати."""
    with pytest.raises(ValueError, match="поле city не є числовим"):
        numeric_value(make_record(), "city")


def test_analyze_collects_everything(records: list[ParcelRecord]) -> None:
    """Analyze збирає всі показники звіту в один словник."""
    data = analyze(records)

    assert data["count"] == 5
    assert data["in_transit"] == ["UA-2", "EX-4"]
    assert data["average_weight"] == 6.0
    assert data["longest"] == records[3]
    assert data["cities"] == {"Київ", "Львів", "Одеса"}
    assert data["count_by_city"] == {"Київ": 2, "Львів": 2, "Одеса": 1}
