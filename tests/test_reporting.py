"""Тести звіту: повний текст, порожній набір, порядок рядків і запис файла."""

from pathlib import Path

from kzp_parcels.analysis import build_summary
from kzp_parcels.models import Parcel
from kzp_parcels.reporting import format_report, write_report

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
    "Середня вартість доставлення за містами:\n"
    "  Київ: 97.50 грн (посилок: 2)\n"
    "  Львів: 115.00 грн (посилок: 2)\n"
    "  Одеса: 180.00 грн (посилок: 1)\n"
)
EXPECTED_EMPTY = (
    "Звіт: доставлення посилок\n"
    "Записів: 0\n"
    "У дорозі: 0\n"
    "Середня вага: немає даних\n"
    "Найдовша доставка: немає даних\n"
    "Унікальних міст: 0\n"
    "Кількість за містами: немає даних\n"
    "Середня вартість доставлення за містами: немає даних\n"
)


def test_format_report_full(parcels: list[Parcel]) -> None:
    """Повний звіт має сталий порядок рядків, два десяткові знаки й блок вартості в кінці."""
    assert format_report(build_summary(parcels)) == EXPECTED_FULL


def test_format_report_empty() -> None:
    """Порожній набір дає звіт із нулями й позначками «немає даних»."""
    assert format_report(build_summary([])) == EXPECTED_EMPTY


def test_report_does_not_depend_on_row_order(parcels: list[Parcel]) -> None:
    """Показники й блоки міст не залежать від порядку рядків; номери в дорозі – за файлом."""
    shuffled = [parcels[3], parcels[0], parcels[4], parcels[1], parcels[2]]

    original = format_report(build_summary(parcels)).splitlines()
    reordered = format_report(build_summary(shuffled)).splitlines()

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
