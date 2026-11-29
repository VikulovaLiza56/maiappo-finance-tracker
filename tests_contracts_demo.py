"""Намеренно нарушает контракты на отдельных тестовых данных."""

from datetime import date
from functools import partial

from src import finance
from src.contracts_compat import ContractNotRespected


def make_draft(amount: int) -> dict:
    """Создаёт черновик операции для демонстрации."""
    return {
        "date": date(2026, 9, 1),
        "kind": "расход",
        "amount_kopecks": amount,
        "category": "Продукты",
        "note": "",
    }


def demo() -> None:
    """Показывает ошибки вызова и бизнес-проверки в двух режимах."""
    print(f"__debug__ = {__debug__}")
    first = date(2026, 9, 1)
    last = date(2026, 9, 30)
    cases = (
        ("Отрицательная сумма в черновике", partial(
            finance.add_record, [], make_draft(-1), 1
        )),
        ("Текст вместо целых копеек", partial(finance.format_amount, "125")),
        ("Отрицательная позиция", partial(finance.delete_record, [], -1)),
        ("Позиция в пустом журнале", partial(finance.delete_record, [], 0)),
        ("Обратный период", partial(finance.select_period, [], last, first)),
        ("Первая корректная операция", partial(
            finance.add_record, [], make_draft(125), 1
        )),
    )
    for title, call in cases:
        print(f"\n{title}")
        try:
            result = call()
        except (AssertionError, ContractNotRespected, ValueError) as error:
            print(f"{type(error).__name__}. {error}")
        else:
            print(f"Результат {result}")


if __name__ == "__main__":
    demo()
