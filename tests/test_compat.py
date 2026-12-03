"""Сумісність зі звітом ЛР № 6: об'єктна модель дає той самий текст, що й словникова."""

import hashlib
from pathlib import Path

from kzp_parcels.analysis import build_summary
from kzp_parcels.loader import load_parcels
from kzp_parcels.reporting import format_report

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "parcels.csv"
BASELINE = ROOT / "tests" / "data" / "lab06-report.txt"
EXPECTED = ROOT / "tests" / "data" / "parcels-report.txt"
BASELINE_SHA256 = "652f3accb9af5a7488e289ff0d54e7ac581fbf3e6d7bff5b088071a98c90fa20"


def current_report() -> str:
    """Звіт об'єктної моделі для контрольного CSV."""
    return format_report(build_summary(load_parcels(DATA)))


def test_baseline_file_is_the_untouched_lab06_report() -> None:
    """Еталон ЛР № 6 збережено байт у байт: той самий SHA-256, що й у звіті попередньої роботи."""
    assert hashlib.sha256(BASELINE.read_bytes()).hexdigest() == BASELINE_SHA256


def test_report_starts_with_lab06_text() -> None:
    """Перші 15 рядків нового звіту збігаються зі словниковим звітом ЛР № 6 байт у байт."""
    assert current_report().startswith(BASELINE.read_text(encoding="utf-8"))


def test_only_city_cost_block_is_added() -> None:
    """Після тексту ЛР № 6 іде лише блок вартості: заголовок і рядок для кожного з 8 міст."""
    added = current_report()[len(BASELINE.read_text(encoding="utf-8")) :].splitlines()

    assert added[0] == "Середня вартість доставлення за містами:"
    assert len(added) == 1 + 8
    assert added[1] == "  Івано-Франківськ: 72.50 грн (посилок: 1)"
    assert added[4] == "  Київ: 52.25 грн (посилок: 2)"


def test_full_report_matches_expected_file() -> None:
    """Повний звіт для data/parcels.csv збігається з еталоном tests/data/parcels-report.txt."""
    assert current_report() == EXPECTED.read_text(encoding="utf-8")
