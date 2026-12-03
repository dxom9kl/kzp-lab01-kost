"""Тести звіту: повний текст, порожній набір, порядок рядків, запис файла та еталон."""

from pathlib import Path

from kzp_parcels.analysis import analyze
from kzp_parcels.loader import ParcelRecord, load_records
from kzp_parcels.reporting import format_report, write_report

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_FULL = (
    "Звіт: доставлення посилок\n"
    "Записів: 5\n"
    "У дорозі: 2 (UA-2, EX-4)\n"
    "Середня вага: 6.00 кг\n"
    "Найдовша доставка: 5 дн. (EX-4, Одеса)\n"
    "Унікальних міст: 3\n"
    "Кількість за містами:\n"
    "  Київ: 2\n"
    "  Львів: 2\n"
    "  Одеса: 1\n"
)
EXPECTED_EMPTY = (
    "Звіт: доставлення посилок\n"
    "Записів: 0\n"
    "У дорозі: 0\n"
    "Середня вага: немає даних\n"
    "Найдовша доставка: немає даних\n"
    "Унікальних міст: 0\n"
    "Кількість за містами: немає даних\n"
)


def test_format_report_full(records: list[ParcelRecord]) -> None:
    """Повний звіт має сталий порядок рядків і два десяткові знаки."""
    assert format_report(analyze(records)) == EXPECTED_FULL


def test_format_report_empty() -> None:
    """Порожній набір дає звіт із нулями й позначками «немає даних»."""
    assert format_report(analyze([])) == EXPECTED_EMPTY


def test_report_does_not_depend_on_row_order(records: list[ParcelRecord]) -> None:
    """Показники й словник міст не залежать від порядку рядків; номери в дорозі йдуть за файлом."""
    shuffled = [records[3], records[0], records[4], records[1], records[2]]

    original = format_report(analyze(records)).splitlines()
    reordered = format_report(analyze(shuffled)).splitlines()

    assert reordered[2] == "У дорозі: 2 (EX-4, UA-2)"
    assert reordered[:2] == original[:2]
    assert reordered[3:] == original[3:]


def test_write_report_creates_directory_utf8_lf(tmp_path: Path) -> None:
    """Запис створює каталоги, кодує UTF-8 і не замінює LF на CRLF у Windows."""
    path = tmp_path / "out" / "nested" / "report.txt"

    write_report(path, "Готово\nДруге\n")

    assert path.read_bytes() == "Готово\nДруге\n".encode()


def test_write_report_overwrites_previous_text(tmp_path: Path) -> None:
    """Повторний запис замінює старий звіт повністю."""
    path = tmp_path / "report.txt"
    write_report(path, "старий довгий текст\n")

    write_report(path, "новий\n")

    assert path.read_text(encoding="utf-8") == "новий\n"


def test_sample_data_matches_expected_report() -> None:
    """Звіт для data/parcels.csv збігається з еталоном tests/data/parcels-report.txt."""
    text = format_report(analyze(load_records(ROOT / "data" / "parcels.csv")))

    expected = (ROOT / "tests" / "data" / "parcels-report.txt").read_text(encoding="utf-8")
    assert text == expected
