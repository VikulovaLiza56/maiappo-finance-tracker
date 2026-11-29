"""Проверка реквизитов и операции с журналом."""

import re
from datetime import date

from src.contracts_compat import contract

CATEGORIES = {
    "доход": ("Зарплата", "Подработка", "Прочий доход"),
    "расход": ("Продукты", "Транспорт", "Дом", "Прочий расход"),
}
KOPECKS_PER_RUBLE = 100
FULL_PERCENT = 100
AMOUNT_PATTERN = re.compile(r"[0-9]+(?:[.,][0-9]{1,2})?")


def parse_date(raw: str) -> date:
    """Принимает календарную дату в формате ГГГГ-ММ-ДД."""
    try:
        parsed = date.fromisoformat(raw)
        if parsed.isoformat() == raw:
            return parsed
    except ValueError:
        pass
    raise ValueError("Введите существующую дату в формате ГГГГ-ММ-ДД.")


def parse_amount(raw: str) -> int:
    """Преобразует положительную сумму в рублях в целое число копеек.

    >>> parse_amount("1200,10")
    120010
    >>> parse_amount("0.01")
    1
    >>> parse_amount("0")
    Traceback (most recent call last):
        ...
    ValueError: Сумма должна быть больше нуля.
    >>> parse_amount("-1")
    Traceback (most recent call last):
        ...
    ValueError: Введите сумму в рублях с точностью до двух знаков.
    """
    if not AMOUNT_PATTERN.fullmatch(raw):
        raise ValueError("Введите сумму в рублях с точностью до двух знаков.")
    rubles, _, fraction = raw.replace(",", ".").partition(".")
    amount = int(rubles) * KOPECKS_PER_RUBLE + int(fraction.ljust(2, "0"))
    if amount <= 0:
        raise ValueError("Сумма должна быть больше нуля.")
    return amount


# Контракт принимает целые копейки, включая отрицательный баланс.
@contract(amount="int", returns="str")
def format_amount(amount: int) -> str:
    """Форматирует копейки как рубли, сохраняя знак и два знака дроби."""
    sign = "-" if amount < 0 else ""
    rubles, kopecks = divmod(abs(amount), KOPECKS_PER_RUBLE)
    return f"{sign}{rubles}.{kopecks:02d} руб."


def _is_positive_int(value: object) -> bool:
    """Принимает положительное целое, исключая логические значения."""
    return type(value) is int and value > 0


def _assert_draft_fields(draft: dict) -> None:
    """Проверяет поля подготовленной операции в отладочном режиме."""
    assert type(draft.get("date")) is date, "Нужна календарная дата."
    amount = draft.get("amount_kopecks")
    assert _is_positive_int(amount), "Нужны положительные копейки."
    kind = draft.get("kind")
    assert isinstance(kind, str) and kind in CATEGORIES, "Неверный вид."
    assert draft.get("category") in CATEGORIES[kind], "Неверная категория."
    assert isinstance(draft.get("note"), str), "Описание должно быть строкой."


def add_record(records: list[dict], draft: dict, record_id: int) -> dict:
    """Добавляет проверенную запись с номером, присвоенным главным циклом."""
    # Предусловия вызова. Поля уже проверены на границе консоли.
    assert isinstance(records, list), "Журнал должен быть списком."
    assert isinstance(draft, dict), "Черновик должен быть словарём."
    assert _is_positive_int(record_id), "Нужен положительный ID."
    if __debug__:
        _assert_draft_fields(draft)

    size_before = len(records)
    record = {**draft, "id": record_id}
    records.append(record)
    # Постусловие гарантирует добавление именно возвращённой записи.
    assert len(records) == size_before + 1 and records[-1] is record, (
        "Журнал должен пополниться новой записью."
    )
    return record


def find_record_index(records: list[dict], record_id: int) -> int | None:
    """Возвращает позицию записи по её номеру."""
    for index, record in enumerate(records):
        if record["id"] == record_id:
            return index
    return None


def validate_index(index: int, records: list[dict]) -> bool:
    """Проверяет позицию в списке без поддержки отрицательных индексов."""
    return 0 <= index < len(records)


# Пустой журнал допустим. Наличие позиции проверяется внутри функции.
@contract(records="list(dict)", index="int,>=0", returns="dict")
def delete_record(records: list[dict], index: int) -> dict:
    """Удаляет запись по проверенной позиции и возвращает её."""
    if not validate_index(index, records):
        raise ValueError("Позиция записи вне диапазона.")
    size_before = len(records)
    removed = records.pop(index)
    assert len(records) == size_before - 1, "Должна исчезнуть одна запись."
    return removed


def select_period(records: list[dict], start: date, end: date) -> list[dict]:
    """Отбирает записи, включая обе границы указанного периода.

    >>> select_period([], date(2026, 9, 1), date(2026, 9, 30))
    []
    >>> select_period([{"date": date(2026, 9, 30)}],
    ...               date(2026, 9, 1), date(2026, 9, 30))
    [{'date': datetime.date(2026, 9, 30)}]
    >>> select_period([{"date": date(2026, 10, 1)}],
    ...               date(2026, 9, 1), date(2026, 9, 30))
    []
    >>> select_period([], date(2026, 9, 30), date(2026, 9, 1))
    Traceback (most recent call last):
        ...
    ValueError: Конец периода должен быть не раньше начала.
    """
    # Предусловия описывают типы для вызова из программы.
    assert isinstance(records, list), "Журнал должен быть списком."
    assert type(start) is date and type(end) is date, (
        "Границы должны быть календарными датами."
    )
    # Порядок дат проверяется и при запуске с -O.
    if start > end:
        raise ValueError("Конец периода должен быть не раньше начала.")
    selected = []
    for record in records:
        if start <= record["date"] <= end:
            selected.append(record)
    # Любая возвращённая запись должна попадать в заданные границы.
    assert all(start <= row["date"] <= end for row in selected), (
        "В сводку попала запись за пределами периода."
    )
    return selected


def summarize_records(records: list[dict]) -> dict:
    """Считает доходы, расходы, баланс и расходы по категориям.

    >>> summarize_records([])["balance"]
    0
    >>> summarize_records([{"kind": "доход",
    ...                     "amount_kopecks": 500}])["income"]
    500
    >>> summarize_records([{"kind": "расход", "amount_kopecks": 125,
    ...                     "category": "Продукты"}])["balance"]
    -125
    >>> summarize_records([{"kind": "расход", "amount_kopecks": 200,
    ...                     "category": "Дом"}])["by_category"]
    {'Дом': 200}
    """
    assert isinstance(records, list), "Для расчёта нужен список операций."
    income = 0
    expense = 0
    by_category = {}
    for record in records:
        amount = record["amount_kopecks"]
        kind = record["kind"]
        assert _is_positive_int(amount), "Нужны положительные копейки."
        assert isinstance(kind, str) and kind in CATEGORIES, (
            "В расчёте встретился неизвестный вид."
        )
        if kind == "доход":
            income += amount
        else:
            expense += amount
            category = record["category"]
            by_category[category] = by_category.get(category, 0) + amount
    # Постусловия сверяют итог с промежуточными накопителями.
    assert income >= 0 and expense >= 0, "Итоговые обороты неотрицательны."
    assert sum(by_category.values()) == expense, (
        "По категориям должна получиться полная сумма расходов."
    )
    return {
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "by_category": by_category,
    }


def calc_discount(price_kopecks: int, percent: int) -> int:
    """Возвращает сумму к оплате после скидки в целых копейках."""
    if type(price_kopecks) is not int or price_kopecks < 0:
        raise ValueError("Цена должна быть неотрицательным целым числом.")
    if type(percent) is not int or not 0 <= percent <= FULL_PERCENT:
        raise ValueError("Скидка должна быть целым числом от 0 до 100.")
    payable_percent = FULL_PERCENT - percent
    scaled_total = price_kopecks * payable_percent
    # Полкопейки добавляется в той же шкале, что и числитель.
    rounding_offset = FULL_PERCENT // 2
    return (scaled_total + rounding_offset) // FULL_PERCENT
