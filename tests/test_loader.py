"""Тести читання CSV: коректні дані, порожній вхід, пошкоджені значення та файли."""

from collections.abc import Callable
from pathlib import Path

import pytest

from kzp_parcels.errors import DataError
from kzp_parcels.loader import FIELDS, load_records

HEADER = ",".join(FIELDS) + "\n"
DATA = Path(__file__).resolve().parents[1] / "data" / "parcels.csv"


def test_loads_typed_records(csv_file: Callable[..., Path]) -> None:
    """Рядки стають словниками з float, int і нормалізованим статусом; кома в лапках збережена."""
    path = csv_file(
        HEADER + "UA-1,2.50,Львів,delivered,1\n"
        'EX-2, 0.75 ,"Біла Церква, Київська обл.",IN_TRANSIT,0\n'
    )

    assert load_records(path) == [
        {"tracking": "UA-1", "weight": 2.5, "city": "Львів", "status": "delivered", "days": 1},
        {
            "tracking": "EX-2",
            "weight": 0.75,
            "city": "Біла Церква, Київська обл.",
            "status": "in_transit",
            "days": 0,
        },
    ]


def test_header_only_gives_empty_list(csv_file: Callable[..., Path]) -> None:
    """Файл лише із заголовком коректний і означає нуль записів."""
    assert load_records(csv_file(HEADER)) == []


def test_header_in_other_order_with_bom_and_spaces(csv_file: Callable[..., Path]) -> None:
    """DictReader зіставляє поля за назвою, тому порядок стовпців, BOM і пробіли не заважають."""
    path = csv_file("﻿days, city ,status,weight,tracking\n2,Київ,delivered,1.0,UA-1\n")

    assert load_records(path) == [
        {"tracking": "UA-1", "weight": 1.0, "city": "Київ", "status": "delivered", "days": 2}
    ]


def test_small_positive_weight_and_zero_days_are_accepted(csv_file: Callable[..., Path]) -> None:
    """Межі: будь-яка додатна вага та нульовий термін (доставлення в день відправлення)."""
    [parcel] = load_records(csv_file(HEADER + "UA-1,0.001,Київ,delivered,0\n"))

    assert parcel["weight"] == 0.001
    assert parcel["days"] == 0


def test_duplicate_rows_are_kept(csv_file: Callable[..., Path]) -> None:
    """Повтор рядка не є помилкою: обидва записи потрапляють у список, множину будує analysis."""
    line = "UA-1,1.0,Київ,delivered,1\n"

    assert len(load_records(csv_file(HEADER + line + line))) == 2


def test_sample_file_loads_nine_records() -> None:
    """Контрольний data/parcels.csv містить 9 записів, зокрема місто з комою."""
    records = load_records(DATA)

    assert len(records) == 9
    assert records[7]["city"] == "Біла Церква, Київська обл."


def test_empty_file_is_error(csv_file: Callable[..., Path]) -> None:
    """Порожній файл без заголовка відхиляється явно."""
    with pytest.raises(DataError, match="немає рядка заголовка"):
        load_records(csv_file(""))


def test_missing_column_is_error(csv_file: Callable[..., Path]) -> None:
    """Заголовок без стовпця days називає відсутній стовпець."""
    path = csv_file("tracking,weight,city,status\nUA-1,1.0,Київ,delivered\n")

    with pytest.raises(DataError, match="відсутні стовпці: days"):
        load_records(path)


def test_extra_column_is_error(csv_file: Callable[..., Path]) -> None:
    """Зайвий стовпець відхиляється, щоб звіт не ігнорував дані мовчки."""
    with pytest.raises(DataError, match="зайві стовпці: price"):
        load_records(csv_file(HEADER.rstrip("\n") + ",price\n"))


def test_duplicate_column_is_error(csv_file: Callable[..., Path]) -> None:
    """Повторна назва стовпця робить зіставлення за назвою неоднозначним."""
    with pytest.raises(DataError, match="повторні стовпці"):
        load_records(csv_file("tracking,weight,city,status,days,days\n"))


def test_short_row_reports_missing_value(csv_file: Callable[..., Path]) -> None:
    """Рядок без останнього поля повідомляє номер рядка й назву поля."""
    path = csv_file(HEADER + "UA-1,1.0,Київ,delivered,1\nUA-2,1.0,Київ,delivered\n")

    with pytest.raises(DataError, match="рядок 3: відсутнє значення поля days"):
        load_records(path)


def test_extra_values_in_row_are_error(csv_file: Callable[..., Path]) -> None:
    """Шосте значення в рядку відхиляється."""
    with pytest.raises(DataError, match="рядок 2: зайві значення"):
        load_records(csv_file(HEADER + "UA-1,1.0,Київ,delivered,1,зайве\n"))


@pytest.mark.parametrize(
    ("field", "line"),
    [
        ("tracking", " ,1.0,Київ,delivered,1"),
        ("weight", "UA-1,,Київ,delivered,1"),
        ("city", "UA-1,1.0,,delivered,1"),
    ],
)
def test_empty_field_is_error(csv_file: Callable[..., Path], field: str, line: str) -> None:
    """Порожнє або пробільне значення обов'язкового поля відхиляється з назвою поля."""
    with pytest.raises(DataError, match=f"рядок 2: поле {field} порожнє"):
        load_records(csv_file(HEADER + line + "\n"))


def test_bad_number_keeps_cause(csv_file: Callable[..., Path]) -> None:
    """Нечислова вага дає DataError з номером рядка, а ValueError лишається першопричиною."""
    with pytest.raises(DataError, match="рядок 2: поле weight має бути числом") as info:
        load_records(csv_file(HEADER + "UA-1,важка,Київ,delivered,1\n"))

    assert isinstance(info.value.__cause__, ValueError)


@pytest.mark.parametrize("weight", ["0", "-3.00", "nan", "inf", "２.５", '"2,50"'])
def test_non_positive_or_non_finite_weight_is_error(
    csv_file: Callable[..., Path], weight: str
) -> None:
    """Нуль, від'ємне, NaN, нескінченність, не-ASCII цифри й кома відхиляються."""
    with pytest.raises(DataError, match="рядок 2: поле weight"):
        load_records(csv_file(HEADER + f"UA-1,{weight},Київ,delivered,1\n"))


@pytest.mark.parametrize("days", ["-1", "2.5", "два", "٣"])
def test_bad_days_is_error(csv_file: Callable[..., Path], days: str) -> None:
    """Термін має бути цілим невід'ємним числом з цифр ASCII."""
    with pytest.raises(DataError, match="рядок 2: поле days"):
        load_records(csv_file(HEADER + f"UA-1,1.0,Київ,delivered,{days}\n"))


def test_unknown_status_is_error(csv_file: Callable[..., Path]) -> None:
    """Невідомий статус відхиляється з переліком допустимих."""
    expected = "рядок 2: невідомий статус 'lost'; допустимі: delivered, in_transit"

    with pytest.raises(DataError, match=expected):
        load_records(csv_file(HEADER + "UA-1,1.0,Київ,lost,1\n"))


def test_missing_file_is_data_error(tmp_path: Path) -> None:
    """Відсутній файл стає DataError, а FileNotFoundError лишається першопричиною."""
    with pytest.raises(DataError, match="не вдалося прочитати файл") as info:
        load_records(tmp_path / "absent.csv")

    assert isinstance(info.value.__cause__, FileNotFoundError)


def test_directory_instead_of_file_is_data_error(tmp_path: Path) -> None:
    """Каталог замість файла дає ту саму помилку читання."""
    with pytest.raises(DataError, match="не вдалося прочитати файл"):
        load_records(tmp_path)


def test_not_utf8_file_is_data_error(tmp_path: Path) -> None:
    """Файл у windows-1251 відхиляється з UnicodeDecodeError як першопричиною."""
    path = tmp_path / "cp1251.csv"
    path.write_bytes((HEADER + "UA-1,1.0,Київ,delivered,1\n").encode("cp1251"))

    with pytest.raises(DataError, match="не в кодуванні UTF-8") as info:
        load_records(path)

    assert isinstance(info.value.__cause__, UnicodeDecodeError)
