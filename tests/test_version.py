"""Версія продукту: одне значення в pyproject.toml і pom.xml, доступне з метаданих пакета."""

import tomllib
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import pytest

from kzp_parcels import UNKNOWN_VERSION, version

ROOT = Path(__file__).resolve().parents[1]
POM_NAMESPACE = "{http://maven.apache.org/POM/4.0.0}"


def pyproject_version() -> str:
    """Читає версію Python-пакета з pyproject.toml."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)["project"]["version"]


def pom_version() -> str:
    """Читає версію Java-застосунку з pom.xml."""
    element = ElementTree.parse(ROOT / "pom.xml").getroot().find(f"{POM_NAMESPACE}version")
    assert element is not None and element.text is not None
    return element.text


def test_pyproject_and_pom_share_product_version() -> None:
    """Java і Python належать одному продукту, тому Git-тег відповідає обом версіям."""
    assert pyproject_version() == pom_version()


def test_metadata_version_matches_pyproject() -> None:
    """Встановлений пакет повідомляє версію з pyproject.toml без копій у коді."""
    installed = version()
    if installed == UNKNOWN_VERSION:
        pytest.skip("пакет не встановлено: версія недоступна з метаданих")

    assert installed == pyproject_version()
