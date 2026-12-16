"""
Karachi Judo Academy Manager - settings.

Change the values in this file to adapt the app to another club:
name, fees (PKR), discounts, payment methods and colours.
"""

import os

APP_NAME = "Karachi Judo Academy Manager"
APP_VERSION = "2.0"
CLUB_NAME = "KARACHI JUDO ACADEMY"
CLUB_CITY = "Karachi, Pakistan"

CURRENCY = "Rs"
WEEKS_PER_MONTH = 4
WEEKLY_FEES = {"Beginner": 1500, "Intermediate": 2000, "Elite": 2500}
COACHING_RATE_PER_HOUR = 800
COMPETITION_FEE = 1500
MAX_COACHING_HOURS = 5
COMPETITION_PLANS = ("Intermediate", "Elite")

# Discounts apply to the training fee only
DISCOUNTS = {
    "No discount": 0.0,
    "Sibling (10%)": 0.10,
    "Scholarship (25%)": 0.25,
}
PAYMENT_METHODS = ("Cash", "Easypaisa", "JazzCash", "Bank transfer")
DUE_DAY = 5   # fees are due on the 5th of the month
COMPETITION_NOTE = "Competitions are held on the second Sunday of each month."

# Competition categories (upper limit in kg). Heavyweight needs MORE than 100 kg.
WEIGHT_LIMITS = {
    "Flyweight": 66, "Lightweight": 73, "Light-Middleweight": 81,
    "Middleweight": 90, "Light-Heavyweight": 100, "Heavyweight": 100,
}
CATEGORY_ORDER = ["Flyweight", "Lightweight", "Light-Middleweight",
                  "Middleweight", "Light-Heavyweight", "Heavyweight"]

COLORS = {
    "bg": "#f2f5f3", "card": "#ffffff", "sidebar": "#0b3d2e",
    "sidebar_hover": "#11513d", "accent": "#14a76c", "accent_dark": "#0e8556",
    "gold": "#d9a441", "text": "#16231d", "muted": "#66756d",
    "line": "#e1e8e4", "ok": "#14a76c", "warn": "#c77700", "bad": "#c0392b",
    "soft": "#eef6f1",
}


def data_folder():
    """Folder for the database and invoices (created on first use)."""
    base = os.environ.get("APPDATA") or os.path.join(
        os.path.expanduser("~"), ".local", "share")
    folder = os.path.join(base, "KarachiJudoAcademy")
    os.makedirs(folder, exist_ok=True)
    return folder
