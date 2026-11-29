"""Проверка реквизитов и операции с журналом."""

import re
from datetime import date

CATEGORIES = {
    "доход": ("Зарплата", "Подработка", "Прочий доход"),
    "расход": ("Продукты", "Транспорт", "Дом", "Прочий расход"),
}
KOPECKS_PER_RUBLE = 100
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
    """Преобразует положительную сумму в рублях в целое число копеек."""
    if not AMOUNT_PATTERN.fullmatch(raw):
        raise ValueError("Введите сумму в рублях с точностью до двух знаков.")
    rubles, _, fraction = raw.replace(",", ".").partition(".")
    amount = int(rubles) * KOPECKS_PER_RUBLE + int(fraction.ljust(2, "0"))
    if amount <= 0:
        raise ValueError("Сумма должна быть больше нуля.")
    return amount


def format_amount(amount: int) -> str:
    """Форматирует копейки как рубли, сохраняя знак и два знака дроби."""
    sign = "-" if amount < 0 else ""
    rubles, kopecks = divmod(abs(amount), KOPECKS_PER_RUBLE)
    return f"{sign}{rubles}.{kopecks:02d} руб."


def add_record(records: list[dict], draft: dict, record_id: int) -> dict:
    """Добавляет проверенную запись с номером, присвоенным главным циклом."""
    record = {**draft, "id": record_id}
    records.append(record)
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


def delete_record(records: list[dict], index: int) -> dict:
    """Удаляет запись по проверенной позиции и возвращает её."""
    if not validate_index(index, records):
        raise ValueError("Позиция записи вне диапазона.")
    return records.pop(index)


def select_period(records: list[dict], start: date, end: date) -> list[dict]:
    """Отбирает записи, включая обе границы указанного периода."""
    if start > end:
        raise ValueError("Конец периода должен быть не раньше начала.")
    selected = []
    for record in records:
        if start <= record["date"] <= end:
            selected.append(record)
    return selected


def summarize_records(records: list[dict]) -> dict:
    """Считает доходы, расходы, баланс и расходы по категориям."""
    income = 0
    expense = 0
    by_category = {}
    for record in records:
        amount = record["amount_kopecks"]
        if record["kind"] == "доход":
            income += amount
        else:
            expense += amount
            category = record["category"]
            by_category[category] = by_category.get(category, 0) + amount
    return {
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "by_category": by_category,
    }
