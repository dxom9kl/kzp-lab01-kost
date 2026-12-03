"""Модель предметної області: посилка, її підтипи, протокол вартості та незмінні підсумки.

Модуль не читає файлів і не формує звіту. Правила коректності стану належать
самим об'єктам: конструктор і setter-и властивостей відхиляють хибні значення,
тому ``analysis`` отримує лише коректні посилки. Формула вартості доставлення
обирається підтипом, а спільний код викликає її через протокол ``Priced``.
"""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar, Final, Protocol

STATUSES: Final[frozenset[str]] = frozenset({"delivered", "in_transit"})
"""Допустимі статуси після нормалізації до нижнього регістру."""

IN_TRANSIT: Final = "in_transit"
"""Статус посилок, які відбирає варіант 15."""

BASE_FEE: Final = 40.0
"""Базовий тариф, грн за посилку."""

FEE_PER_KG: Final = 10.0
"""Плата за кожний кілограм ваги, грн."""

HANDLING_FEE_PER_DAY: Final = 5.0
"""Звичайна посилка: плата за обробку за кожний день у дорозі, грн."""

EXPRESS_FACTOR: Final = 1.5
"""Експрес-посилка: коефіцієнт до базового тарифу."""

RUSH_FEE_PER_DAY: Final = 25.0
"""Експрес-посилка: надбавка за кожний день, швидший за стандартний термін, грн."""

STANDARD_DAYS: Final = 3
"""Стандартний термін доставлення, з яким порівнюється експрес-доставлення."""


def _required_text(value: object, name: str) -> str:
    """Перевіряє обов'язкове текстове поле: рядок, обрізаний по краях і не порожній."""
    if not isinstance(value, str):
        raise TypeError(f"{name} має бути рядком, отримано {type(value).__name__}")
    text = value.strip()
    if not text:
        raise ValueError(f"{name} не може бути порожнім")
    return text


class Priced(Protocol):
    """Протокол об'єкта, що вміє обчислити вартість свого доставлення."""

    def delivery_cost(self) -> float:
        """Повертає вартість доставлення у гривнях."""
        ...


class Parcel(ABC):
    """Посилка: спільний стан, перевірені властивості й контракт ``delivery_cost``.

    Клас абстрактний: кожна посилка є звичайною або експрес, тому «просто посилку»
    створити не можна. Номер відстеження та місто незмінні після створення; вага,
    статус і термін мають setter-и з перевіркою інваріантів.
    """

    kind: ClassVar[str] = "посилка"
    """Назва виду посилки для текстового подання; підтипи її уточнюють."""

    def __init__(self, tracking: str, weight: float, city: str, status: str, days: int) -> None:
        """Створює посилку й перевіряє всі поля; хибне значення дає TypeError або ValueError."""
        self._tracking = _required_text(tracking, "номер відстеження")
        self._city = _required_text(city, "місто")
        # Присвоєння властивостям викликає setter-и, тому перевірки записано один раз.
        self.weight = weight
        self.status = status
        self.days = days

    @property
    def tracking(self) -> str:
        """Номер відстеження: код служби ``UA-`` або ``EX-`` і число; лише читання."""
        return self._tracking

    @property
    def city(self) -> str:
        """Місто призначення; лише читання."""
        return self._city

    @property
    def weight(self) -> float:
        """Вага в кілограмах: скінченне число, більше нуля."""
        return self._weight

    @weight.setter
    def weight(self, value: float) -> None:
        """Setter ваги: не число чи bool – TypeError, не додатне чи нескінченне – ValueError."""
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise TypeError(f"вага має бути числом, отримано {type(value).__name__}")
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"вага має бути додатним скінченним числом, отримано {value!r}")
        # Setter записує у внутрішнє поле: запис у self.weight викликав би його рекурсивно.
        self._weight = float(value)

    @property
    def status(self) -> str:
        """Статус доставлення: ``delivered`` або ``in_transit``."""
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        """Нормалізує статус до нижнього регістру й перевіряє його за ``STATUSES``."""
        if not isinstance(value, str):
            raise TypeError(f"статус має бути рядком, отримано {type(value).__name__}")
        normalized = value.strip().lower()
        if normalized not in STATUSES:
            allowed = ", ".join(sorted(STATUSES))
            raise ValueError(f"невідомий статус {value!r}; допустимі: {allowed}")
        self._status = normalized

    @property
    def days(self) -> int:
        """Термін доставлення в днях: ціле число, не менше нуля."""
        return self._days

    @days.setter
    def days(self, value: int) -> None:
        """Встановлює термін; ``bool`` і не цілі значення дають TypeError, від'ємні – ValueError."""
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"термін має бути цілим числом, отримано {type(value).__name__}")
        if value < 0:
            raise ValueError(f"термін не може бути від'ємним, отримано {value!r}")
        self._days = value

    def base_cost(self) -> float:
        """Спільна частина тарифу: базова плата й плата за вагу."""
        return BASE_FEE + FEE_PER_KG * self.weight

    @abstractmethod
    def delivery_cost(self) -> float:
        """Повертає вартість доставлення; формулу визначає підтип."""

    def __str__(self) -> str:
        """Коротке подання для читача: вид, номер, вага, місто, термін і статус."""
        return (
            f"{self.kind} {self.tracking}: {self.weight:.2f} кг, {self.city}, "
            f"{self.days} дн., {self.status}"
        )

    def __repr__(self) -> str:
        """Діагностичне подання, з якого видно клас і всі поля."""
        return (
            f"{type(self).__name__}(tracking={self.tracking!r}, weight={self.weight!r}, "
            f"city={self.city!r}, status={self.status!r}, days={self.days!r})"
        )

    def __eq__(self, other: object) -> bool:
        """Посилки рівні, якщо мають той самий підтип і однаковий повний стан."""
        if not isinstance(other, Parcel):
            return NotImplemented
        return type(self) is type(other) and self._state() == other._state()

    # Об'єкт змінюваний (setter-и), тому не може бути ключем словника чи елементом множини.
    __hash__ = None  # type: ignore[assignment]

    def _state(self) -> tuple[str, float, str, str, int]:
        """Повний стан для порівняння."""
        return (self.tracking, self.weight, self.city, self.status, self.days)


class RegularParcel(Parcel):
    """Звичайна посилка: кожний день у дорозі додає плату за обробку."""

    kind: ClassVar[str] = "звичайна"

    def delivery_cost(self) -> float:
        """Базовий тариф плюс ``HANDLING_FEE_PER_DAY`` за кожний день доставлення."""
        return self.base_cost() + HANDLING_FEE_PER_DAY * self.days


class ExpressParcel(Parcel):
    """Експрес-посилка: підвищений тариф і надбавка за швидкість."""

    kind: ClassVar[str] = "експрес"

    def delivery_cost(self) -> float:
        """Тариф із коефіцієнтом експресу плюс надбавка за дні, швидші за стандартний термін."""
        rushed_days = max(0, STANDARD_DAYS - self.days)
        return self.base_cost() * EXPRESS_FACTOR + RUSH_FEE_PER_DAY * rushed_days


def by_days(parcel: Parcel) -> int:
    """Ключ сортування за терміном доставлення для ``sorted`` і ``max``."""
    return parcel.days


@dataclass(frozen=True)
class CityCost:
    """Середня вартість доставлення в місто – підсумок варіанта 15."""

    city: str
    parcels: int
    average_cost: float


@dataclass(frozen=True)
class ReportSummary:
    """Усі показники звіту, обчислені один раз для одного набору посилок.

    Замінює словник ``ReportData`` попередньої роботи. ``frozen=True`` забороняє
    присвоєння полям після створення; вкладений словник ``count_by_city`` створюється
    в ``analysis`` один раз і далі не змінюється.
    """

    count: int
    in_transit: tuple[str, ...]
    average_weight: float | None
    longest: Parcel | None
    cities: frozenset[str]
    count_by_city: dict[str, int]
    city_costs: tuple[CityCost, ...]
