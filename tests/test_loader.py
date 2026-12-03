"""Тести читання CSV в об'єкти: підтипи, порожній вхід, пошкоджені значення та файли."""

from collections.abc import Callable
from pathlib import Path

import pytest

from kzp_parcels.errors import DataError
from kzp_parcels.loader import FIELDS, load_parcels, parcel_type_for
from kzp_parcels.models import ExpressParcel, Parcel, RegularParcel

HEADER = ",".join(FIELDS) + "\n"
DATA = Path(__file__).resolve().parents[1] / "data" / "parcels.csv"


def test_rows_become_parcels_of_both_subtypes(csv_file: Callable[..., Path]) -> None:
    """Рядки стають об'єктами з float, int і нормалізованим статусом; кома в лапках збережена."""
    path = csv_file(
        HEADER + "UA-1,2.50,Львів,delivered,1\n"
        'EX-2, 0.75 ,"Біла Церква, Київська обл.",IN_TRANSIT,0\n'
    )

    parcels = load_parcels(path)

    assert parcels == [
        RegularParcel("UA-1", 2.5, "Львів", "delivered", 1),
        ExpressParcel("EX-2", 0.75, "Біла Церква, Київська обл.", "in_transit", 0),
    ]
    assert [type(parcel) for parcel in parcels] == [RegularParcel, ExpressParcel]


@pytest.mark.parametrize(
    ("tracking", "expected"),
    [
        ("UA-1", RegularParcel),
        ("EX-1", ExpressParcel),
        ("NP-1", RegularParcel),
        ("ex-1", RegularParcel),
    ],
)
def test_parcel_type_is_chosen_by_service_code(tracking: str, expected: type[Parcel]) -> None:
    """Підтип обирає лише код EX- на початку номера відстеження."""
    assert parcel_type_for(tracking) is expected


def test_header_only_gives_empty_list(csv_file: Callable[..., Path]) -> None:
    """Файл лише із заголовком коректний і означає нуль посилок."""
    assert load_parcels(csv_file(HEADER)) == []


def test_header_in_other_order_with_bom_and_spaces(csv_file: Callable[..., Path]) -> None:
    """DictReader зіставляє поля за назвою, тому порядок стовпців, BOM і пробіли не заважають."""
    path = csv_file("\ufeffdays, city ,status,weight,tracking\n2,Київ,delivered,1.0,UA-1\n")

    assert load_parcels(path) == [RegularParcel("UA-1", 1.0, "Київ", "delivered", 2)]


def test_small_positive_weight_and_zero_days_are_accepted(csv_file: Callable[..., Path]) -> None:
    """Межі setter-ів: будь-яка додатна вага та нульовий термін."""
    [parcel] = load_parcels(csv_file(HEADER + "UA-1,0.001,Київ,delivered,0\n"))

    assert parcel.weight == 0.001
    assert parcel.days == 0


def test_duplicate_rows_give_equal_distinct_objects(csv_file: Callable[..., Path]) -> None:
    """Повтор рядка не є помилкою: два різні об'єкти з однаковим станом рівні."""
    line = "UA-1,1.0,Київ,delivered,1\n"

    first, second = load_parcels(csv_file(HEADER + line + line))

    assert first == second
    assert first is not second


def test_sample_file_loads_nine_parcels_with_four_express() -> None:
    """Контрольний data/parcels.csv містить 9 посилок обох підтипів, зокрема місто з комою."""
    parcels = load_parcels(DATA)

    assert len(parcels) == 9
    assert sum(isinstance(parcel, ExpressParcel) for parcel in parcels) == 4
    assert parcels[7].city == "Біла Церква, Київська обл."


def test_empty_file_is_error(csv_file: Callable[..., Path]) -> None:
    """Порожній файл без заголовка відхиляється явно."""
    with pytest.raises(DataError, match="немає рядка заголовка"):
        load_parcels(csv_file(""))


def test_missing_column_is_error(csv_file: Callable[..., Path]) -> None:
    """Заголовок без стовпця days називає відсутній стовпець."""
    path = csv_file("tracking,weight,city,status\nUA-1,1.0,Київ,delivered\n")

    with pytest.raises(DataError, match="відсутні стовпці: days"):
        load_parcels(path)


def test_extra_column_is_error(csv_file: Callable[..., Path]) -> None:
    """Зайвий стовпець відхиляється, щоб звіт не ігнорував дані мовчки."""
    with pytest.raises(DataError, match="зайві стовпці: price"):
        load_parcels(csv_file(HEADER.rstrip("\n") + ",price\n"))


def test_duplicate_column_is_error(csv_file: Callable[..., Path]) -> None:
    """Повторна назва стовпця робить зіставлення за назвою неоднозначним."""
    with pytest.raises(DataError, match="повторні стовпці"):
        load_parcels(csv_file("tracking,weight,city,status,days,days\n"))


def test_short_row_reports_missing_value(csv_file: Callable[..., Path]) -> None:
    """Рядок без останнього поля повідомляє номер рядка й назву поля."""
    path = csv_file(HEADER + "UA-1,1.0,Київ,delivered,1\nUA-2,1.0,Київ,delivered\n")

    with pytest.raises(DataError, match="рядок 3: відсутнє значення поля days"):
        load_parcels(path)


def test_extra_values_in_row_are_error(csv_file: Callable[..., Path]) -> None:
    """Шосте значення в рядку відхиляється."""
    with pytest.raises(DataError, match="рядок 2: зайві значення"):
        load_parcels(csv_file(HEADER + "UA-1,1.0,Київ,delivered,1,зайве\n"))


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
        load_parcels(csv_file(HEADER + line + "\n"))


def test_bad_number_keeps_cause(csv_file: Callable[..., Path]) -> None:
    """Нечислова вага дає DataError з номером рядка, а ValueError лишається першопричиною."""
    with pytest.raises(DataError, match="рядок 2: поле weight має бути числом") as info:
        load_parcels(csv_file(HEADER + "UA-1,важка,Київ,delivered,1\n"))

    assert isinstance(info.value.__cause__, ValueError)


@pytest.mark.parametrize("weight", ["０.５", "２.５", '"2,50"'])
def test_non_ascii_or_comma_weight_is_text_error(
    csv_file: Callable[..., Path], weight: str
) -> None:
    """Цифри не з ASCII й кома замість крапки відхиляються ще на межі введення."""
    with pytest.raises(DataError, match="рядок 2: поле weight"):
        load_parcels(csv_file(HEADER + f"UA-1,{weight},Київ,delivered,1\n"))


@pytest.mark.parametrize("weight", ["0", "-3.00", "nan", "inf"])
def test_model_rejects_non_positive_weight_with_row_number(
    csv_file: Callable[..., Path], weight: str
) -> None:
    """Інваріант ваги перевіряє модель; loader додає номер рядка й зберігає першопричину."""
    with pytest.raises(
        DataError, match="рядок 2: вага має бути додатним скінченним числом"
    ) as info:
        load_parcels(csv_file(HEADER + f"UA-1,{weight},Київ,delivered,1\n"))

    assert isinstance(info.value.__cause__, ValueError)


@pytest.mark.parametrize("days", ["2.5", "два"])
def test_non_integer_days_is_text_error(csv_file: Callable[..., Path], days: str) -> None:
    """Термін має бути цілим числом."""
    with pytest.raises(DataError, match="рядок 2: поле days має бути цілим числом"):
        load_parcels(csv_file(HEADER + f"UA-1,1.0,Київ,delivered,{days}\n"))


def test_non_ascii_days_is_error(csv_file: Callable[..., Path]) -> None:
    """Арабо-індійська цифра відхиляється, хоча int() її приймає."""
    with pytest.raises(DataError, match="рядок 2: поле days містить не-ASCII цифри"):
        load_parcels(csv_file(HEADER + "UA-1,1.0,Київ,delivered,٣\n"))


def test_negative_days_is_model_error(csv_file: Callable[..., Path]) -> None:
    """Від'ємний термін відхиляє setter моделі з номером рядка."""
    with pytest.raises(DataError, match="рядок 2: термін не може бути від'ємним"):
        load_parcels(csv_file(HEADER + "UA-1,1.0,Київ,delivered,-1\n"))


def test_unknown_status_is_error(csv_file: Callable[..., Path]) -> None:
    """Невідомий статус відхиляється з переліком допустимих."""
    expected = "рядок 2: невідомий статус 'lost'; допустимі: delivered, in_transit"

    with pytest.raises(DataError, match=expected):
        load_parcels(csv_file(HEADER + "UA-1,1.0,Київ,lost,1\n"))


def test_missing_file_is_data_error(tmp_path: Path) -> None:
    """Відсутній файл стає DataError, а FileNotFoundError лишається першопричиною."""
    with pytest.raises(DataError, match="не вдалося прочитати файл") as info:
        load_parcels(tmp_path / "absent.csv")

    assert isinstance(info.value.__cause__, FileNotFoundError)


def test_directory_instead_of_file_is_data_error(tmp_path: Path) -> None:
    """Каталог замість файла дає ту саму помилку читання."""
    with pytest.raises(DataError, match="не вдалося прочитати файл"):
        load_parcels(tmp_path)


def test_not_utf8_file_is_data_error(tmp_path: Path) -> None:
    """Файл у windows-1251 відхиляється з UnicodeDecodeError як першопричиною."""
    path = tmp_path / "cp1251.csv"
    path.write_bytes((HEADER + "UA-1,1.0,Київ,delivered,1\n").encode("cp1251"))

    with pytest.raises(DataError, match="не в кодуванні UTF-8") as info:
        load_parcels(path)

    assert isinstance(info.value.__cause__, UnicodeDecodeError)
