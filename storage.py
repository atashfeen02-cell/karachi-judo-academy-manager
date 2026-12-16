"""SQLite storage for athletes and monthly bills."""

import os
import sqlite3
from datetime import date, datetime

import config
import core

SCHEMA = """
CREATE TABLE IF NOT EXISTS athletes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    plan TEXT NOT NULL, weight REAL NOT NULL, category TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '', is_demo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE,
    month TEXT NOT NULL, plan TEXT NOT NULL, weight REAL NOT NULL,
    category TEXT NOT NULL, coaching_hours REAL NOT NULL,
    entries INTEGER NOT NULL, discount_name TEXT NOT NULL,
    training_fee INTEGER NOT NULL, coaching_fee INTEGER NOT NULL,
    competition_fee INTEGER NOT NULL, discount INTEGER NOT NULL,
    total INTEGER NOT NULL, weight_note TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending', method TEXT NOT NULL DEFAULT '',
    paid_date TEXT NOT NULL DEFAULT '', created TEXT NOT NULL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    UNIQUE (athlete_id, month));
"""

# name, plan, category, phone, weights, coaching hrs, competitions (5 months)
DEMO = [
    ("Ahmed Raza", "Intermediate", "Lightweight", "0300-0000001",
     [69.5, 70.3, 71.0, 71.8, 72.4], [1, 1, 2, 2, 2], [1, 0, 1, 1, 1]),
    ("Hamza Khan", "Beginner", "Flyweight", "0300-0000002",
     [62.5, 63.0, 63.5, 64.0, 64.0], [0, 1, 1, 1, 2], [0] * 5),
    ("Bilal Ahmed", "Elite", "Middleweight", "0300-0000003",
     [86.0, 85.5, 85.2, 85.0, 85.0], [3, 3, 3, 3, 3], [1, 1, 2, 1, 1]),
    ("Ayesha Siddiqui", "Intermediate", "Flyweight", "0300-0000004",
     [60.0, 60.5, 61.0, 61.0, 61.5], [1, 1, 1, 2, 2], [0, 1, 1, 0, 1]),
    ("Usman Ali", "Elite", "Light-Heavyweight", "0300-0000005",
     [96.5, 97.5, 98.5, 99.4, 99.9], [4, 4, 5, 5, 5], [1, 1, 1, 2, 1]),
    ("Fatima Noor", "Beginner", "Flyweight", "0300-0000006",
     [54.0, 54.0, 54.5, 54.5, 55.0], [0, 0, 1, 1, 1], [0] * 5),
    ("Zain Abbas", "Elite", "Heavyweight", "0300-0000007",
     [108.0, 107.0, 105.5, 104.0, 102.5], [2, 2, 3, 3, 4], [1, 0, 1, 1, 1]),
    ("Hassan Qureshi", "Intermediate", "Light-Middleweight", "0300-0000008",
     [78.0, 78.5, 79.0, 79.5, 80.2], [0, 1, 1, 1, 1], [0, 0, 1, 0, 1]),
]
DEMO_DISCOUNTS = {"Hamza Khan": "Sibling (10%)", "Fatima Noor": "Scholarship (25%)"}


class Database:
    """Small wrapper around the SQLite file."""

    def __init__(self, path=None):
        self.path = path or os.path.join(config.data_folder(), "kja.db")
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    # ---------------------------------------------------------- athletes
    def _clean_athlete(self, name, plan, weight, category, phone):
        return (core.validate_name(name), core.validate_plan(plan),
                core.validate_weight(weight), core.validate_category(category),
                core.validate_phone(phone))

    def add_athlete(self, name, plan, weight, category, phone="", demo=False):
        values = self._clean_athlete(name, plan, weight, category, phone)
        try:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO athletes (name, plan, weight, category, phone,"
                    " is_demo) VALUES (?,?,?,?,?,?)", values + (int(demo),))
        except sqlite3.IntegrityError:
            raise ValueError("An athlete with this name already exists.") \
                from None
        return cur.lastrowid

    def update_athlete(self, athlete_id, name, plan, weight, category, phone=""):
        values = self._clean_athlete(name, plan, weight, category, phone)
        try:
            with self.conn:
                self.conn.execute(
                    "UPDATE athletes SET name=?, plan=?, weight=?, category=?,"
                    " phone=? WHERE id=?", values + (athlete_id,))
        except sqlite3.IntegrityError:
            raise ValueError("An athlete with this name already exists.") \
                from None

    def delete_athlete(self, athlete_id):
        with self.conn:
            self.conn.execute("DELETE FROM athletes WHERE id=?", (athlete_id,))

    def athletes(self):
        rows = self.conn.execute(
            "SELECT * FROM athletes ORDER BY name COLLATE NOCASE").fetchall()
        return [dict(row) for row in rows]

    def get_athlete(self, athlete_id):
        row = self.conn.execute(
            "SELECT * FROM athletes WHERE id=?", (athlete_id,)).fetchone()
        return dict(row) if row else None

    # ------------------------------------------------------------- bills
    def save_bill(self, athlete_id, month, plan, weight, category, hours,
                  entries, discount_name, demo=False):
        """Create or replace the bill for an athlete and month.
        A bill that is already paid is never overwritten."""
        athlete = self.get_athlete(athlete_id)
        if athlete is None:
            raise ValueError("Choose an athlete first.")
        weight = core.validate_weight(weight)
        validate_category = core.validate_category(category)
        costs = core.calculate_costs(plan, hours, entries, discount_name)
        _fits, note = core.compare_weight(weight, validate_category)

        old = self.conn.execute(
            "SELECT id, status FROM bills WHERE athlete_id=? AND month=?",
            (athlete_id, month)).fetchone()
        if old and old["status"] == "Paid":
            raise ValueError(
                f"{core.month_name(month)} is already paid for this athlete.")

        row = (athlete_id, month, plan, weight, validate_category,
               float(hours), int(entries), discount_name, costs["training_fee"],
               costs["coaching_fee"], costs["competition_fee"],
               costs["discount"], costs["total"], note,
               datetime.now().strftime("%Y-%m-%d %H:%M:%S"), int(demo))
        with self.conn:
            if old:
                self.conn.execute("DELETE FROM bills WHERE id=?", (old["id"],))
            cur = self.conn.execute(
                "INSERT INTO bills (athlete_id, month, plan, weight, category,"
                " coaching_hours, entries, discount_name, training_fee,"
                " coaching_fee, competition_fee, discount, total, weight_note,"
                " created, is_demo) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                row)
            self.conn.execute(
                "UPDATE athletes SET plan=?, weight=?, category=? WHERE id=?",
                (plan, weight, validate_category, athlete_id))
        return self.get_bill(cur.lastrowid)

    _BILL_SELECT = ("SELECT b.*, a.name AS athlete_name, a.phone AS phone "
                    "FROM bills b JOIN athletes a ON a.id = b.athlete_id ")

    def get_bill(self, bill_id):
        row = self.conn.execute(self._BILL_SELECT + "WHERE b.id=?",
                                (bill_id,)).fetchone()
        return dict(row) if row else None

    def bills(self, athlete_id=None):
        sql = self._BILL_SELECT
        args = ()
        if athlete_id is not None:
            sql += "WHERE b.athlete_id=? "
            args = (athlete_id,)
        sql += "ORDER BY b.month DESC, a.name COLLATE NOCASE"
        return [dict(row) for row in self.conn.execute(sql, args).fetchall()]

    def mark_paid(self, bill_id, method):
        if method not in config.PAYMENT_METHODS:
            raise ValueError("Choose a payment method.")
        with self.conn:
            self.conn.execute(
                "UPDATE bills SET status='Paid', method=?, paid_date=? "
                "WHERE id=?", (method, date.today().isoformat(), bill_id))

    def mark_unpaid(self, bill_id):
        with self.conn:
            self.conn.execute(
                "UPDATE bills SET status='Pending', method='', paid_date='' "
                "WHERE id=?", (bill_id,))

    # --------------------------------------------------------- sample data
    def has_demo(self):
        return self.conn.execute(
            "SELECT 1 FROM athletes WHERE is_demo=1 LIMIT 1").fetchone() \
            is not None

    def seed_demo(self, today=None):
        """Add 8 sample athletes with 5 months of bills (for demos)."""
        today = today or date.today()
        current = core.month_key(today)
        months = [core.shift_month(current, -i) for i in range(4, -1, -1)]
        methods = config.PAYMENT_METHODS
        for index, (name, plan, category, phone, weights, hours, entries) \
                in enumerate(DEMO):
            athlete_id = self.add_athlete(name, plan, weights[-1], category,
                                          phone, demo=True)
            for step, month in enumerate(months):
                bill = self.save_bill(
                    athlete_id, month, plan, weights[step], category,
                    hours[step], entries[step],
                    DEMO_DISCOUNTS.get(name, "No discount"), demo=True)
                last = step == len(months) - 1
                pending = (last and index >= 5) or (step == 3 and index == 4)
                if not pending:
                    with self.conn:
                        self.conn.execute(
                            "UPDATE bills SET status='Paid', method=?, "
                            "paid_date=? WHERE id=?",
                            (methods[(index + step) % len(methods)],
                             f"{month}-04", bill["id"]))

    def clear_demo(self):
        with self.conn:
            self.conn.execute("DELETE FROM athletes WHERE is_demo=1")
