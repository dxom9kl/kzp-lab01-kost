"""Python-застосунок варіанта 15 «Доставлення посилок».

Пакет описує посилки класами з властивостями й підтипами (``models``), читає CSV
в об'єкти (``loader``), обчислює показники через спільний протокол (``analysis``),
формує та записує текстовий звіт (``reporting``) і має командний рядок (``cli``).
Версія задана лише в ``pyproject.toml`` і читається з метаданих встановленого пакета.
"""

from importlib import metadata
from typing import Final

DISTRIBUTION: Final = "kzp-parcels"
"""Назва дистрибутива в ``pyproject.toml``."""

UNKNOWN_VERSION: Final = "0.0.0+unknown"
"""Версія, коли пакет імпортовано з ``src/`` без встановлення."""


def version() -> str:
    """Повертає версію встановленого пакета або ``UNKNOWN_VERSION``."""
    try:
        return metadata.version(DISTRIBUTION)
    except metadata.PackageNotFoundError:
        return UNKNOWN_VERSION
