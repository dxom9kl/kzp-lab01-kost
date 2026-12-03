"""Тести моделі: властивості, підтипи, спеціальні методи, ключ сортування та незмінні підсумки."""

import dataclasses
import math

import pytest

from kzp_parcels.models import (
    CityCost,
    ExpressParcel,
    Parcel,
    RegularParcel,
    ReportSummary,
    by_days,
)


def test_parcel_is_abstract() -> None:
    """«Просто посилку» створити не можна: формулу delivery_cost визначає підтип."""
    with pytest.raises(TypeError):
        Parcel("UA-1", 1.0, "Київ", "delivered", 1)  # type: ignore[abstract]


def test_constructor_stores_validated_state() -> None:
    """Конструктор обрізає текст, нормалізує статус і зберігає вагу як float."""
    parcel = RegularParcel(" UA-1 ", 2, " Львів ", " IN_TRANSIT ", 3)

    assert parcel.tracking == "UA-1"
    assert parcel.city == "Львів"
    assert parcel.weight == 2.0
    assert isinstance(parcel.weight, float)
    assert parcel.status == "in_transit"
    assert parcel.days == 3


def test_weight_setter_accepts_valid_and_boundary_values() -> None:
    """Setter приймає нове значення, зокрема дуже малу додатну вагу."""
    parcel = RegularParcel("UA-1", 1.0, "Київ", "delivered", 1)

    parcel.weight = 3.5
    assert parcel.weight == 3.5
    parcel.weight = 0.001
    assert parcel.weight == 0.001


@pytest.mark.parametrize("weight", [0, -1.5, math.nan, math.inf])
def test_weight_setter_rejects_non_positive_or_non_finite(weight: float) -> None:
    """Нуль, від'ємне, NaN і нескінченність порушують інваріант ваги, а стан не змінюється."""
    parcel = RegularParcel("UA-1", 1.0, "Київ", "delivered", 1)

    with pytest.raises(ValueError, match="вага має бути додатним скінченним числом"):
        parcel.weight = weight

    assert parcel.weight == 1.0


@pytest.mark.parametrize("weight", ["2.5", True, None])
def test_weight_setter_rejects_wrong_types(weight: object) -> None:
    """Рядок, bool і None – не число: TypeError замість тихого перетворення."""
    parcel = RegularParcel("UA-1", 1.0, "Київ", "delivered", 1)

    with pytest.raises(TypeError, match="вага має бути числом"):
        parcel.weight = weight  # type: ignore[assignment]


def test_days_setter_boundary_and_errors() -> None:
    """Термін 0 допустимий; від'ємний – ValueError, дробовий чи bool – TypeError."""
    parcel = RegularParcel("UA-1", 1.0, "Київ", "delivered", 1)

    parcel.days = 0
    assert parcel.days == 0
    with pytest.raises(ValueError, match="термін не може бути від'ємним"):
        parcel.days = -1
    with pytest.raises(TypeError, match="термін має бути цілим числом"):
        parcel.days = 2.5  # type: ignore[assignment]
    with pytest.raises(TypeError, match="термін має бути цілим числом"):
        parcel.days = True


def test_status_setter_normalizes_and_rejects_unknown() -> None:
    """Статус зводиться до нижнього регістру; невідомий – ValueError, не рядок – TypeError."""
    parcel = RegularParcel("UA-1", 1.0, "Київ", "delivered", 1)

    parcel.status = " In_Transit "
    assert parcel.status == "in_transit"
    with pytest.raises(
        ValueError, match="невідомий статус 'lost'; допустимі: delivered, in_transit"
    ):
        parcel.status = "lost"
    with pytest.raises(TypeError, match="статус має бути рядком"):
        parcel.status = 1  # type: ignore[assignment]


@pytest.mark.parametrize(
    ("tracking", "city"),
    [("", "Київ"), ("   ", "Київ"), ("UA-1", ""), ("UA-1", "  ")],
)
def test_empty_tracking_or_city_is_rejected(tracking: str, city: str) -> None:
    """Номер відстеження й місто не можуть бути порожніми чи пробільними."""
    with pytest.raises(ValueError, match="не може бути порожнім"):
        RegularParcel(tracking, 1.0, city, "delivered", 1)


def test_tracking_and_city_are_read_only() -> None:
    """Номер і місто не мають setter-ів: їх не можна змінити після створення."""
    parcel = RegularParcel("UA-1", 1.0, "Київ", "delivered", 1)

    with pytest.raises(AttributeError):
        parcel.tracking = "UA-2"  # type: ignore[misc]
    with pytest.raises(AttributeError):
        parcel.city = "Львів"  # type: ignore[misc]


def test_regular_cost_grows_with_days() -> None:
    """Звичайна посилка: 40 + 10·вага + 5·дні."""
    assert RegularParcel("UA-1", 2.5, "Львів", "delivered", 1).delivery_cost() == 70.0
    assert RegularParcel("UA-1", 2.5, "Львів", "delivered", 4).delivery_cost() == 85.0


def test_express_cost_has_factor_and_rush_fee() -> None:
    """Експрес: (40 + 10·вага)·1.5 + 25·max(0, 3 − дні); від трьох днів надбавки немає."""
    assert ExpressParcel("EX-1", 2.5, "Львів", "delivered", 1).delivery_cost() == 147.5
    assert ExpressParcel("EX-1", 2.5, "Львів", "delivered", 0).delivery_cost() == 172.5
    assert ExpressParcel("EX-1", 2.5, "Львів", "delivered", 3).delivery_cost() == 97.5
    assert ExpressParcel("EX-1", 2.5, "Львів", "delivered", 6).delivery_cost() == 97.5


def test_subtypes_share_base_cost_but_differ_in_formula() -> None:
    """Однаковий стан, різні підтипи: спільний base_cost, різна вартість доставлення."""
    regular = RegularParcel("UA-1", 2.5, "Львів", "delivered", 1)
    express = ExpressParcel("UA-1", 2.5, "Львів", "delivered", 1)

    assert regular.base_cost() == express.base_cost() == 65.0
    assert regular.delivery_cost() != express.delivery_cost()


def test_str_is_for_readers_and_repr_for_developers() -> None:
    """__str__ дає короткий текст із видом посилки, __repr__ – клас і всі поля."""
    parcel = ExpressParcel("EX-7", 3.1, "Одеса", "in_transit", 6)

    assert str(parcel) == "експрес EX-7: 3.10 кг, Одеса, 6 дн., in_transit"
    assert repr(parcel) == (
        "ExpressParcel(tracking='EX-7', weight=3.1, city='Одеса', status='in_transit', days=6)"
    )
    assert str(RegularParcel("UA-1", 2, "Львів", "delivered", 1)).startswith(
        "звичайна UA-1: 2.00 кг"
    )


def test_equality_requires_same_subtype_and_state() -> None:
    """Рівні лише посилки одного підтипу з однаковим станом; інший тип дає NotImplemented."""
    first = RegularParcel("UA-1", 2.0, "Львів", "delivered", 1)

    assert first == RegularParcel("UA-1", 2.0, "Львів", "DELIVERED", 1)
    assert first != RegularParcel("UA-1", 2.0, "Львів", "delivered", 2)
    assert first != ExpressParcel("UA-1", 2.0, "Львів", "delivered", 1)
    assert first.__eq__("UA-1") is NotImplemented
    assert (first == "UA-1") is False


def test_parcel_is_unhashable() -> None:
    """Змінюваний об'єкт із setter-ами не може бути ключем словника чи елементом множини."""
    with pytest.raises(TypeError):
        hash(RegularParcel("UA-1", 2.0, "Львів", "delivered", 1))


def test_sorting_uses_key_by_days(parcels: list[Parcel]) -> None:
    """Порядок за терміном задає ключ, а не __lt__; за однакового терміну sorted стабільний."""
    ordered = sorted(parcels, key=by_days)

    assert [parcel.tracking for parcel in ordered] == ["UA-3", "UA-1", "UA-2", "EX-4", "UA-5"]
    assert max(parcels, key=by_days).tracking == "EX-4"


def test_city_cost_is_frozen_value() -> None:
    """CityCost порівнюється за полями, має згенерований repr і не змінюється."""
    cost = CityCost("Київ", 2, 97.5)

    assert cost == CityCost("Київ", 2, 97.5)
    assert repr(cost) == "CityCost(city='Київ', parcels=2, average_cost=97.5)"
    with pytest.raises(dataclasses.FrozenInstanceError):
        cost.parcels = 3  # type: ignore[misc]


def test_report_summary_is_frozen() -> None:
    """ReportSummary створюється, порівнюється й не дозволяє присвоєння полям."""
    summary = ReportSummary(
        count=0,
        in_transit=(),
        average_weight=None,
        longest=None,
        cities=frozenset(),
        count_by_city={},
        city_costs=(),
    )

    assert summary == ReportSummary(0, (), None, None, frozenset(), {}, ())
    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.count = 1  # type: ignore[misc]
