# Личный финансовый трекер

Консольный трекер хранит операции в памяти. Он позволяет добавлять и удалять записи, просматривать журнал и формировать сводку за период.

## Запуск

Подойдёт Python 3.10 или новее. Команды выполняются из корня проекта.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.main
```

В PowerShell для активации используется `.\.venv\Scripts\Activate.ps1`.

## Тестирование

```sh
python -m doctest -v src/finance.py
python -m unittest discover -s tests -v
```

Покрытие ядра можно измерить отдельно от консольного интерфейса.

```sh
python -m pip install coverage
python -m coverage run --include='*/src/finance.py' -m unittest discover -s tests
python -m coverage report -m
```

Функция `calc_discount` принимает цену в целых копейках и целый процент от 0 до 100. Она возвращает сумму к оплате с округлением до копейки. Если остаток равен половине копейки, сумма округляется вверх.

```python
from src.finance import calc_discount

calc_discount(101, 50)  # 51 копейка к оплате
```
