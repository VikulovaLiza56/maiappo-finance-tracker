"""Проверки расчётов и операций с журналом."""

import unittest
from datetime import date

from src import finance
from src.contracts_compat import ContractNotRespected


class FinanceTests(unittest.TestCase):
    def setUp(self):
        self.start = date(2026, 9, 1)
        self.end = date(2026, 9, 30)
        self.income = {
            "id": 1,
            "date": self.start,
            "kind": "доход",
            "amount_kopecks": 500025,
            "category": "Зарплата",
            "note": "Аванс",
        }
        self.expense = {
            "id": 2,
            "date": self.end,
            "kind": "расход",
            "amount_kopecks": 120010,
            "category": "Продукты",
            "note": "",
        }
        self.records = [self.income, self.expense]

    def test_parse_amount_variants(self):
        cases = (
            ("1", 100),
            ("0,01", 1),
            ("0.10", 10),
            ("12.3", 1230),
            ("1200,10", 120010),
            ("150.99", 15099),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(finance.parse_amount(raw), expected)

    def test_parse_amount_rejects_zero(self):
        with self.assertRaisesRegex(ValueError, "больше нуля"):
            finance.parse_amount("0.00")

    def test_parse_amount_rejects_malformed_values(self):
        for raw in ("-1", "0.001", "NaN", "1e3", ""):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                finance.parse_amount(raw)

    def test_parse_date_accepts_leap_day(self):
        self.assertEqual(finance.parse_date("2024-02-29"), date(2024, 2, 29))

    def test_parse_date_rejects_invalid_day_or_format(self):
        for raw in ("2026-02-29", "20260901", "2026-9-1"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                finance.parse_date(raw)

    def test_format_amount_keeps_sign_and_two_places(self):
        self.assertEqual(finance.format_amount(-1), "-0.01 руб.")
        self.assertEqual(finance.format_amount(0), "0.00 руб.")

    def test_select_period_includes_both_boundaries(self):
        outside = dict(self.expense, id=3, date=date(2026, 10, 1))
        selected = finance.select_period(
            [self.income, self.expense, outside], self.start, self.end
        )
        self.assertEqual(selected, self.records)
        self.assertTrue(self.start <= selected[-1]["date"] <= self.end)

    def test_select_period_rejects_reverse_order(self):
        with self.assertRaisesRegex(ValueError, "не раньше начала"):
            finance.select_period(self.records, self.end, self.start)

    def test_summarize_records(self):
        result = finance.summarize_records(self.records)
        self.assertEqual(result["income"], 500025)
        self.assertEqual(result["expense"], 120010)
        self.assertEqual(result["balance"], 380015)
        self.assertEqual(result["by_category"], {"Продукты": 120010})
        rubles = result["balance"] / finance.KOPECKS_PER_RUBLE
        self.assertAlmostEqual(rubles, 3800.15, places=2)

    def test_summarize_empty_journal(self):
        self.assertEqual(
            finance.summarize_records([]),
            {"income": 0, "expense": 0, "balance": 0, "by_category": {}},
        )

    def test_find_record_index(self):
        self.assertEqual(finance.find_record_index(self.records, 2), 1)
        self.assertIsNone(finance.find_record_index(self.records, 99))

    def test_add_first_record(self):
        draft = self.income.copy()
        draft.pop("id")
        journal = []
        added = finance.add_record(journal, draft, 1)
        self.assertEqual(added, self.income)
        self.assertEqual(journal, [added])
        self.assertNotIn("id", draft)

    def test_delete_record(self):
        self.assertTrue(finance.validate_index(1, self.records))
        self.assertEqual(finance.delete_record(self.records, 1), self.expense)
        self.assertEqual(self.records, [self.income])

    def test_delete_rejects_missing_position(self):
        with self.assertRaisesRegex(ValueError, "вне диапазона"):
            finance.delete_record([], 0)
        with self.assertRaises(ContractNotRespected):
            finance.delete_record(self.records, -1)
        self.assertEqual(self.records, [self.income, self.expense])

    def test_discount_calculates_payable_kopecks(self):
        calculate = finance.calc_discount
        cases = (
            (120010, 10, 108009),
            (550, 0, 550),
            (550, 100, 0),
            (0, 20, 0),
            (101, 50, 51),
            (101, 25, 76),
        )
        for price, percent, expected in cases:
            with self.subTest(price=price, percent=percent):
                self.assertEqual(calculate(price, percent), expected)

    def test_discount_rejects_invalid_amount_or_percent(self):
        calculate = finance.calc_discount
        cases = (
            (-1, 10, "неотрицательным целым числом"),
            (True, 10, "неотрицательным целым числом"),
            (12.5, 10, "неотрицательным целым числом"),
            (100, -1, "от 0 до 100"),
            (100, 101, "от 0 до 100"),
            (100, 10.5, "от 0 до 100"),
            (100, False, "от 0 до 100"),
        )
        for price, percent, message in cases:
            with (
                self.subTest(price=price, percent=percent),
                self.assertRaisesRegex(ValueError, message),
            ):
                calculate(price, percent)
