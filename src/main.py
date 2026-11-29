"""Консольное меню. Запуск из корня проекта через python -m src.main."""

from . import finance

MENU = """
1. Добавить операцию
2. Удалить операцию
3. Показать журнал
4. Сводка за период
5. Справка
0. Выход
"""


def safe_input_int(prompt: str) -> int:
    """Повторяет запрос, пока пользователь не введёт целое число."""
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Ошибка. Введите целое число.")


def read_value(prompt, convert):
    """Повторяет ввод даты или суммы после сообщения об ошибке."""
    while True:
        try:
            return convert(input(prompt).strip())
        except ValueError as error:
            print(f"Ошибка. {error}")


def choose_option(title: str, options: tuple[str, ...]) -> str:
    """Показывает варианты и возвращает выбранный вариант."""
    print(title)
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")
    while True:
        number = safe_input_int("Номер варианта > ")
        if 1 <= number <= len(options):
            return options[number - 1]
        print(f"Выберите номер от 1 до {len(options)}.")


def prepare_record() -> dict:
    """Собирает поля операции, проверяет ввод и назначает категорию."""
    when = read_value("Дата (ГГГГ-ММ-ДД) > ", finance.parse_date)
    kind = choose_option("Вид операции", tuple(finance.CATEGORIES))
    amount = read_value("Сумма в рублях > ", finance.parse_amount)
    category = choose_option("Категория", finance.CATEGORIES[kind])
    note = input("Описание (можно оставить пустым) > ").strip()
    return {
        "date": when,
        "kind": kind,
        "amount_kopecks": amount,
        "category": category,
        "note": note,
    }


def delete_by_id(records: list[dict]) -> None:
    """Находит операцию по номеру из журнала и удаляет её."""
    record_id = safe_input_int("Номер операции > ")
    index = finance.find_record_index(records, record_id)
    if index is None:
        print(f"Запись №{record_id} не найдена. Журнал не изменён.")
        return
    record = finance.delete_record(records, index)
    print(f"Операция №{record['id']} удалена.")


def show_records(records: list[dict]) -> None:
    """Показывает журнал с постоянными номерами записей."""
    if not records:
        print("Журнал пуст.")
        return
    print("Номер | Дата | Вид | Сумма | Категория | Описание")
    for record in records:
        amount = finance.format_amount(record["amount_kopecks"])
        note = record["note"] or "-"
        print(
            f"№{record['id']} | {record['date']} | {record['kind']} | "
            f"{amount} | {record['category']} | {note}"
        )


def show_help() -> None:
    """Объясняет, как вводить данные и пользоваться журналом."""
    print("Даты вводятся в формате ГГГГ-ММ-ДД.")
    print("Суммы вводятся в рублях с точкой или запятой.")
    print("Для удаления укажите номер, который виден в журнале.")
    print("В сводку включаются обе даты периода.")
    print("Журнал хранится до выхода из программы.")


def show_summary(records: list[dict]) -> None:
    """Отбирает операции и печатает сводку за выбранный период."""
    start = read_value("Начало периода (ГГГГ-ММ-ДД) > ", finance.parse_date)
    end = read_value("Конец периода (ГГГГ-ММ-ДД) > ", finance.parse_date)
    try:
        selected = finance.select_period(records, start, end)
    except ValueError as error:
        print(f"Ошибка. {error}")
        return

    summary = finance.summarize_records(selected)
    print(f"Период с {start} по {end}")
    print(f"Доходы {finance.format_amount(summary['income'])}")
    print(f"Расходы {finance.format_amount(summary['expense'])}")
    print(f"Баланс {finance.format_amount(summary['balance'])}")
    if not summary["by_category"]:
        print("Расходов по категориям нет.")
        return
    print("Расходы по категориям")
    for category, amount in sorted(summary["by_category"].items()):
        print(f"  {category} | {finance.format_amount(amount)}")


def main() -> None:
    """Создаёт журнал и обрабатывает команды до выхода."""
    records = []
    next_id = 1
    print("Личный финансовый трекер")
    try:
        while True:
            print(MENU)
            command = input("Команда > ").strip().lower()
            match command:
                case "1":
                    record = finance.add_record(
                        records, prepare_record(), next_id
                    )
                    print(f"Операция №{record['id']} добавлена.")
                    next_id += 1
                case "2":
                    delete_by_id(records)
                case "3":
                    show_records(records)
                case "4":
                    show_summary(records)
                case "5":
                    show_help()
                case "0" | "q":
                    break
                case _:
                    print("Неизвестная команда. Выберите пункт меню.")
    except (EOFError, KeyboardInterrupt):
        print()
    print("Работа завершена.")


if __name__ == "__main__":
    main()
