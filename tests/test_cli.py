"""Тести командного рядка: успіх, помилка даних, однакові файли, --version і запуск модулем."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from kzp_parcels import version
from kzp_parcels.cli import EXIT_FAILURE, EXIT_OK, EXIT_USAGE, main

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "parcels.csv"
BROKEN = ROOT / "tests" / "data" / "broken.csv"
EXPECTED = ROOT / "tests" / "data" / "parcels-report.txt"


def test_success_writes_report_and_prints_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Успішний запуск записує звіт, дублює його в stdout і повертає 0."""
    report = tmp_path / "out" / "report.txt"

    assert main([str(DATA), str(report)]) == EXIT_OK

    expected = EXPECTED.read_text(encoding="utf-8")
    assert report.read_text(encoding="utf-8") == expected
    captured = capsys.readouterr()
    assert captured.out == expected + f"Звіт записано у файл: {report}\n"
    assert captured.err == ""


def test_data_error_gives_code_1_and_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Пошкоджений CSV дає код 1, повідомлення з номером рядка й причиною та жодного звіту."""
    report = tmp_path / "report.txt"

    assert main([str(BROKEN), str(report)]) == EXIT_FAILURE

    captured = capsys.readouterr()
    assert "Помилка даних: рядок 2: поле weight має бути числом, отримано 'важка'" in captured.err
    assert "причина: ValueError" in captured.err
    assert captured.out == ""
    assert not report.exists()


def test_missing_input_gives_code_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Відсутній вхідний файл – очікувана помилка з кодом 1, а не traceback."""
    assert main([str(tmp_path / "absent.csv"), str(tmp_path / "report.txt")]) == EXIT_FAILURE

    assert "причина: FileNotFoundError" in capsys.readouterr().err


def test_report_write_error_gives_code_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Каталог замість файла звіту – помилка запису з кодом 1."""
    output_dir = tmp_path / "dir"
    output_dir.mkdir()

    assert main([str(DATA), str(output_dir)]) == EXIT_FAILURE

    assert "Помилка запису звіту" in capsys.readouterr().err


def test_same_input_and_output_is_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    """Звіт не може перезаписати вхідний CSV: код 2 і незмінений файл."""
    before = DATA.read_bytes()

    with pytest.raises(SystemExit) as info:
        main([str(DATA), str(DATA)])

    assert info.value.code == EXIT_USAGE
    assert "мають бути різними файлами" in capsys.readouterr().err
    assert DATA.read_bytes() == before


def test_missing_arguments_is_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    """Без аргументів argparse друкує usage і завершує роботу з кодом 2."""
    with pytest.raises(SystemExit) as info:
        main([])

    assert info.value.code == EXIT_USAGE
    assert "usage:" in capsys.readouterr().err


def test_version_option(capsys: pytest.CaptureFixture[str]) -> None:
    """--version друкує назву програми й версію з метаданих пакета."""
    with pytest.raises(SystemExit) as info:
        main(["--version"])

    assert info.value.code == 0
    assert capsys.readouterr().out.strip() == f"kzp-parcels {version()}"


def run_python(*args: str) -> subprocess.CompletedProcess[str]:
    """Запускає інтерпретатор тестів із пакетом у PYTHONPATH і виводом у UTF-8."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


def test_module_entry_point_success(tmp_path: Path) -> None:
    """Python -m kzp_parcels обробляє контрольний CSV і записує еталонний звіт."""
    report = tmp_path / "report.txt"

    result = run_python("-m", "kzp_parcels", str(DATA), str(report))

    assert result.returncode == EXIT_OK, result.stderr
    assert report.read_text(encoding="utf-8") == EXPECTED.read_text(encoding="utf-8")


def test_module_entry_point_failure(tmp_path: Path) -> None:
    """Python -m kzp_parcels повертає 1 і повідомлення для пошкодженого CSV."""
    result = run_python("-m", "kzp_parcels", str(BROKEN), str(tmp_path / "report.txt"))

    assert result.returncode == EXIT_FAILURE
    assert "Помилка даних: рядок 2" in result.stderr


def test_import_does_not_run_cli() -> None:
    """Імпорт модулів не виконує програму: захист if __name__ == "__main__"."""
    result = run_python("-c", "import kzp_parcels.cli, kzp_parcels.__main__")

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
