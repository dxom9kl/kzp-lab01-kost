"""Спільні фікстури тестів: контрольні посилки та запис CSV у тимчасовий каталог."""

from collections.abc import Callable
from pathlib import Path

import pytest

from kzp_parcels.models import ExpressParcel, Parcel, RegularParcel


def parcel(
    tracking: str = "UA-1",
    weight: float = 1.0,
    city: str = "Київ",
    status: str = "delivered",
    days: int = 1,
) -> Parcel:
    """Створює посилку з типовими значеннями; номер ``EX-`` дає експрес, інший – звичайну."""
    parcel_type = ExpressParcel if tracking.startswith("EX-") else RegularParcel
    return parcel_type(tracking, weight, city, status, days)


@pytest.fixture
def make_parcel() -> Callable[..., Parcel]:
    """Фабрика посилок для тестів, яким потрібні окремі значення полів."""
    return parcel


@pytest.fixture
def parcels() -> list[Parcel]:
    """П'ять посилок обох підтипів: два міста повторюються, дві в дорозі, термін 0 як межа."""
    return [
        parcel("UA-1", 2.0, "Львів", "delivered", 1),
        parcel("UA-2", 4.0, "Київ", "in_transit", 3),
        parcel("UA-3", 6.0, "Київ", "delivered", 0),
        parcel("EX-4", 8.0, "Одеса", "in_transit", 5),
        parcel("UA-5", 10.0, "Львів", "delivered", 5),
    ]


@pytest.fixture
def csv_file(tmp_path: Path) -> Callable[..., Path]:
    """Записує текст CSV у тимчасовий файл UTF-8 і повертає шлях до нього."""

    def write(text: str, name: str = "input.csv") -> Path:
        path = tmp_path / name
        path.write_text(text, encoding="utf-8", newline="")
        return path

    return write
