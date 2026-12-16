"""
Business rules: validation, fee calculation, weight checks, formatting.
Pure functions only (no GUI, no database), so they are easy to test.
"""

import math
import re
from datetime import date, datetime

import config


# ---------------------------------------------------------------- helpers
def is_number(value):
    """True for a real, finite number (booleans are rejected)."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def money(value):
    """Format rupees, e.g. 12500 -> 'Rs 12,500'."""
    return f"{config.CURRENCY} {round(value):,}"


def compact_money(value):
    """Short form for chart labels: 45000 -> '45k'."""
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if abs(value) >= 1000:
        return f"{value / 1000:.0f}k"
    return f"{value:.0f}"


def month_key(day=None):
    """'YYYY-MM' for a date (default today)."""
    return (day or date.today()).strftime("%Y-%m")


def shift_month(month, offset):
    """Move a 'YYYY-MM' key forward or backward by whole months."""
    year, number = int(month[:4]), int(month[5:7])
    index = year * 12 + (number - 1) + offset
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def month_name(month):
    """'2026-12' -> 'December 2026'."""
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


def short_month(month):
    """'2026-12' -> 'Dec'."""
    return datetime.strptime(month, "%Y-%m").strftime("%b")


def due_date(month):
    """Fees are due on config.DUE_DAY of the billing month."""
    return date(int(month[:4]), int(month[5:7]), config.DUE_DAY)


def bill_status(bill, today=None):
    """Return 'Paid', 'Pending' or 'Overdue' for a bill record."""
    if bill.get("status") == "Paid":
        return "Paid"
    return "Overdue" if (today or date.today()) > due_date(bill["month"]) \
        else "Pending"


# ------------------------------------------------------------- validation
NAME_PATTERN = re.compile(r"[^\W\d_]+(?:[ .'\-][^\W\d_]+)*\.?")


def validate_name(name):
    """Return a cleaned name or raise ValueError."""
    name = " ".join(str(name).split())
    if not name:
        raise ValueError("Enter the athlete's name.")
    if len(name) > 60 or not NAME_PATTERN.fullmatch(name):
        raise ValueError("Name may contain letters, spaces, . ' - only.")
    return name


def validate_phone(phone):
    """Accept 03XX-XXXXXXX or +923XXXXXXXXX. Return '03XX-XXXXXXX' or ''."""
    cleaned = re.sub(r"[\s\-]", "", str(phone or ""))
    if not cleaned:
        return ""
    if cleaned.startswith("+92"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("92") and len(cleaned) == 12:
        cleaned = "0" + cleaned[2:]
    if not re.fullmatch(r"03\d{9}", cleaned):
        raise ValueError("Phone must look like 0300-1234567.")
    return f"{cleaned[:4]}-{cleaned[4:]}"


def phone_international(phone):
    """'0300-1234567' -> '923001234567' (for WhatsApp links), or ''."""
    digits = re.sub(r"\D", "", phone or "")
    return "92" + digits[1:] if len(digits) == 11 and digits[0] == "0" else ""


def validate_weight(value):
    """Return weight as float (20-200 kg) or raise ValueError."""
    try:
        weight = float(str(value).strip())
    except ValueError:
        raise ValueError("Weight must be a number.") from None
    if not math.isfinite(weight) or not 20 <= weight <= 200:
        raise ValueError("Weight must be between 20 and 200 kg.")
    return weight


def validate_plan(plan):
    if plan not in config.WEEKLY_FEES:
        raise ValueError("Choose a training plan.")
    return plan


def validate_category(category):
    if category not in config.WEIGHT_LIMITS:
        raise ValueError("Choose a weight category.")
    return category


def validate_hours(value):
    try:
        hours = float(str(value).strip())
    except ValueError:
        raise ValueError("Coaching hours must be a number.") from None
    if not math.isfinite(hours) or not 0 <= hours <= config.MAX_COACHING_HOURS:
        raise ValueError(
            f"Coaching must be 0 to {config.MAX_COACHING_HOURS} hours a week.")
    return hours


def validate_entries(value, plan):
    try:
        text = str(value).strip()
        entries = int(text)
        if str(entries) != text.lstrip("+"):
            raise ValueError
    except ValueError:
        raise ValueError("Competitions must be a whole number.") from None
    if entries < 0:
        raise ValueError("Competitions cannot be negative.")
    if entries and plan not in config.COMPETITION_PLANS:
        raise ValueError("Beginners cannot enter competitions.")
    return entries


# ----------------------------------------------------------------- costs
def calculate_costs(plan, hours, entries, discount_name="No discount"):
    """Return the itemised monthly cost (whole rupees)."""
    validate_plan(plan)
    hours = validate_hours(hours)
    entries = validate_entries(entries, plan)
    if discount_name not in config.DISCOUNTS:
        raise ValueError("Unknown discount.")

    training = config.WEEKLY_FEES[plan] * config.WEEKS_PER_MONTH
    coaching = round(hours * config.COACHING_RATE_PER_HOUR
                     * config.WEEKS_PER_MONTH)
    competition = entries * config.COMPETITION_FEE
    discount = round(training * config.DISCOUNTS[discount_name])
    return {
        "training_fee": training, "coaching_fee": coaching,
        "competition_fee": competition, "discount": discount,
        "total": training + coaching + competition - discount,
    }


# ---------------------------------------------------------------- weight
def weight_fits_category(weight, category):
    limit = config.WEIGHT_LIMITS[validate_category(category)]
    return weight > limit if category == "Heavyweight" else weight <= limit


def compare_weight(weight, category):
    """Return (fits, message) for a weight and a category."""
    limit = config.WEIGHT_LIMITS[validate_category(category)]
    if category == "Heavyweight":
        if weight > limit:
            return True, (f"Within Heavyweight "
                          f"({weight - limit:.2f} kg above the {limit} kg minimum)")
        if weight == limit:
            return False, "Exactly 100 kg: Heavyweight needs more than 100 kg"
        return False, (f"{limit - weight:.2f} kg below the Heavyweight minimum "
                       f"(more than {limit} kg needed)")
    gap = limit - weight
    if gap > 0:
        return True, f"{gap:.2f} kg under the {limit} kg limit"
    if gap == 0:
        return True, f"Exactly on the {limit} kg limit (within category)"
    return False, f"{-gap:.2f} kg over the {limit} kg limit"


def recommend_category(weight):
    """Lightest category whose rule the weight satisfies."""
    for category in config.CATEGORY_ORDER[:-1]:
        if weight <= config.WEIGHT_LIMITS[category]:
            return category
    return "Heavyweight"
