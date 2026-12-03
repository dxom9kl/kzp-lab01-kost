"""Спільні фікстури тестів: контрольні записи та запис CSV у тимчасовий каталог."""

from collections.abc import Callable
from pathlib import Path

import pytest

from kzp_parcels.loader import ParcelRecord


def record(
    tracking: str = "UA-1",
    weight: float = 1.0,
    city: str = "Київ",
    status: str = "delivered",
    days: int = 1,
) -> ParcelRecord:
    """Створює запис із типовими значеннями, щоб тест задавав лише важливі поля."""
    return ParcelRecord(tracking=tracking, weight=weight, city=city, status=status, days=days)


@pytest.fixture
def make_record() -> Callable[..., ParcelRecord]:
    """Фабрика записів для тестів, яким потрібні окремі значення полів."""
    return record


@pytest.fixture
def records() -> list[ParcelRecord]:
    """П'ять записів: два міста повторюються, дві посилки в дорозі, термін 0 як межа."""
    return [
        record("UA-1", 2.0, "Львів", "delivered", 1),
        record("UA-2", 4.0, "Київ", "in_transit", 3),
        record("UA-3", 6.0, "Київ", "delivered", 0),
        record("EX-4", 8.0, "Одеса", "in_transit", 5),
        record("UA-5", 10.0, "Львів", "delivered", 5),
    ]


@pytest.fixture
def csv_file(tmp_path: Path) -> Callable[..., Path]:
    """Записує текст CSV у тимчасовий файл UTF-8 і повертає шлях до нього."""

    def write(text: str, name: str = "input.csv") -> Path:
        path = tmp_path / name
        path.write_text(text, encoding="utf-8", newline="")
        return path

    return write
