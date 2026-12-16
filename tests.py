"""
Automated tests. Run:  python -m unittest tests -v
A temporary database is used, so your real data is never touched.
"""

import csv
import math
import os
import tempfile
import unittest
from datetime import date

import config
import core
import insights
import invoice
from storage import Database


class TestCosts(unittest.TestCase):
    def test_plans(self):
        for plan, weekly in config.WEEKLY_FEES.items():
            self.assertEqual(core.calculate_costs(plan, 0, 0)["total"], weekly * 4)

    def test_elite_full_example(self):
        c = core.calculate_costs("Elite", 5, 1)
        self.assertEqual((c["training_fee"], c["coaching_fee"],
                          c["competition_fee"], c["total"]),
                         (10000, 16000, 1500, 27500))

    def test_discount_applies_to_training_only(self):
        c = core.calculate_costs("Intermediate", 2, 1, "Scholarship (25%)")
        self.assertEqual(c["discount"], 2000)
        self.assertEqual(c["total"], 8000 + 6400 + 1500 - 2000)

    def test_rules_enforced(self):
        bad = [("Master", 0, 0), ("Elite", 6, 0), ("Elite", -1, 0),
               ("Elite", math.nan, 0), ("Elite", "x", 0), ("Elite", 0, -1),
               ("Elite", 0, "1.5"), ("Beginner", 0, 1)]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                core.calculate_costs(*args)
        with self.assertRaises(ValueError):
            core.calculate_costs("Elite", 0, 0, "Free")


class TestValidation(unittest.TestCase):
    def test_phone(self):
        self.assertEqual(core.validate_phone("03001234567"), "0300-1234567")
        self.assertEqual(core.validate_phone("+92 300 1234567"), "0300-1234567")
        self.assertEqual(core.validate_phone(""), "")
        for bad in ("12345", "0400-1234567", "abc"):
            with self.assertRaises(ValueError):
                core.validate_phone(bad)
        self.assertEqual(core.phone_international("0300-1234567"), "923001234567")

    def test_names_and_weight(self):
        self.assertEqual(core.validate_name("  Ahmed   Raza "), "Ahmed Raza")
        for bad in ("", "R2D2", "<b>x</b>"):
            with self.assertRaises(ValueError):
                core.validate_name(bad)
        for bad in ("0", "abc", "nan", "inf", "500"):
            with self.assertRaises(ValueError):
                core.validate_weight(bad)

    def test_months_and_status(self):
        self.assertEqual(core.shift_month("2026-01", -1), "2025-12")
        self.assertEqual(core.shift_month("2026-12", 1), "2027-01")
        bill = {"month": "2026-12", "status": "Pending"}
        self.assertEqual(core.bill_status(bill, date(2026, 12, 5)), "Pending")
        self.assertEqual(core.bill_status(bill, date(2026, 12, 6)), "Overdue")
        self.assertEqual(core.bill_status(dict(bill, status="Paid"),
                                          date(2027, 5, 1)), "Paid")

    def test_money(self):
        self.assertEqual(core.money(12500), "Rs 12,500")


class TestWeight(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(core.recommend_category(66), "Flyweight")
        self.assertEqual(core.recommend_category(100), "Light-Heavyweight")
        self.assertEqual(core.recommend_category(100.01), "Heavyweight")
        self.assertFalse(core.compare_weight(100, "Heavyweight")[0])
        self.assertTrue(core.compare_weight(66, "Flyweight")[0])
        self.assertFalse(core.compare_weight(67, "Flyweight")[0])
        self.assertIn("above", core.compare_weight(105, "Heavyweight")[1])


class DbCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(os.path.join(self.tmp.name, "t.db"))
        self.addCleanup(self.db.close)


class TestStorage(DbCase):
    def test_athlete_crud_and_duplicates(self):
        aid = self.db.add_athlete("Sara Khan", "Elite", 70, "Lightweight",
                                  "03001112223")
        self.assertEqual(self.db.get_athlete(aid)["phone"], "0300-1112223")
        with self.assertRaises(ValueError):
            self.db.add_athlete("sara khan", "Elite", 70, "Lightweight")
        self.db.update_athlete(aid, "Sara K", "Elite", 71, "Lightweight")
        self.assertEqual(self.db.athletes()[0]["name"], "Sara K")
        self.db.delete_athlete(aid)
        self.assertEqual(self.db.athletes(), [])

    def test_bill_lifecycle(self):
        aid = self.db.add_athlete("Sara Khan", "Elite", 70, "Lightweight")
        bill = self.db.save_bill(aid, "2026-12", "Elite", 72, "Lightweight",
                                 2, 1, "No discount")
        self.assertEqual(bill["total"], 10000 + 6400 + 1500)
        again = self.db.save_bill(aid, "2026-12", "Elite", 72, "Lightweight",
                                  0, 0, "No discount")
        self.assertEqual(len(self.db.bills()), 1)
        self.assertEqual(again["total"], 10000)
        self.assertEqual(self.db.get_athlete(aid)["weight"], 72)
        self.db.mark_paid(again["id"], "Easypaisa")
        with self.assertRaises(ValueError):
            self.db.save_bill(aid, "2026-12", "Elite", 72, "Lightweight",
                              1, 0, "No discount")
        self.db.mark_unpaid(again["id"])
        self.assertEqual(self.db.get_bill(again["id"])["status"], "Pending")
        with self.assertRaises(ValueError):
            self.db.mark_paid(again["id"], "Bitcoin")

    def test_delete_removes_bills(self):
        aid = self.db.add_athlete("Sara Khan", "Elite", 70, "Lightweight")
        self.db.save_bill(aid, "2026-12", "Elite", 70, "Lightweight", 0, 0,
                          "No discount")
        self.db.delete_athlete(aid)
        self.assertEqual(self.db.bills(), [])

    def test_demo_data(self):
        self.db.seed_demo(date(2026, 12, 16))
        self.assertEqual((len(self.db.athletes()), len(self.db.bills())), (8, 40))
        self.assertTrue(self.db.has_demo())
        self.db.clear_demo()
        self.assertEqual((self.db.athletes(), self.db.bills()), ([], []))


class TestInsights(DbCase):
    def test_forecast(self):
        self.assertIsNone(insights.forecast_next_cost([]))
        self.assertEqual(insights.forecast_next_cost([9000])["confidence"], "Low")
        steady = insights.forecast_next_cost([9000] * 4)
        self.assertAlmostEqual(steady["forecast"], 9000)
        self.assertEqual(steady["confidence"], "High")
        self.assertGreater(insights.forecast_next_cost(
            [8000, 9000, 10000, 11000])["forecast"], 10000)
        self.assertGreaterEqual(insights.forecast_next_cost(
            [500, 100, 0])["forecast"], 0)

    def test_weight_alerts(self):
        level, text = insights.weight_trend_insight(72, "Lightweight", 0.7, 4)
        self.assertEqual(level, "warn")
        self.assertIn("73 kg", text)
        self.assertEqual(insights.weight_trend_insight(
            72, "Lightweight", 0.1, 4)[0], "info")
        self.assertEqual(insights.weight_trend_insight(
            102, "Heavyweight", -1.0, 4)[0], "warn")
        self.assertEqual(insights.weight_trend_insight(
            60, "Lightweight", 0.5, 4)[0], "info")

    def test_build_insights_wrong_category(self):
        out = insights.build_insights(80, "Lightweight", [])
        self.assertTrue(any("Light-Middleweight" in t for _, t in out))

    def test_club_summary(self):
        today = date(2026, 12, 16)
        self.db.seed_demo(today)
        s = insights.club_summary(self.db.athletes(), self.db.bills(), today)
        self.assertEqual(s["athlete_count"], 8)
        self.assertEqual(s["overdue_count"], 4)
        self.assertEqual(s["billed"], s["collected"] + s["pending_amount"])
        self.assertEqual(s["alerts"][0][0], "bad")
        self.assertGreater(s["forecast_next"], 0)


class TestInvoice(DbCase):
    def make_bill(self, name="Sara Khan", phone="03001112223"):
        aid = self.db.add_athlete(name, "Elite", 70, "Lightweight", phone)
        return self.db.save_bill(aid, "2026-12", "Elite", 70, "Lightweight",
                                 1, 1, "Sibling (10%)")

    def test_invoice_content_and_file(self):
        bill = self.make_bill()
        page = invoice.generate_invoice_html(bill)
        self.assertIn(core.money(bill["total"]), page)
        self.assertIn("Sibling (10%)", page)
        path = invoice.save_invoice(bill, self.tmp.name)
        self.assertTrue(os.path.exists(path))

    def test_html_is_escaped(self):
        bill = dict(self.make_bill(), athlete_name="<script>x</script>")
        self.assertNotIn("<script>x", invoice.generate_invoice_html(bill))

    def test_whatsapp(self):
        url = invoice.whatsapp_url(self.make_bill())
        self.assertTrue(url.startswith("https://wa.me/923001112223?text="))
        self.assertIsNone(invoice.whatsapp_url(dict(self.make_bill("Ali Raza",
                                                                   ""))))

    def test_csv_formula_protection(self):
        bill = dict(self.make_bill(), athlete_name="=CMD()")
        path = os.path.join(self.tmp.name, "o.csv")
        self.assertEqual(invoice.export_bills_csv(path, [bill]), 1)
        with open(path, newline="", encoding="utf-8-sig") as file:
            row = next(csv.DictReader(file))
        self.assertEqual(row["athlete_name"], "'=CMD()")


if __name__ == "__main__":
    unittest.main()
