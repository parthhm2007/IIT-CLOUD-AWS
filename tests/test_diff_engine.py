"""Unit tests for deterministic arithmetic in src/diff_engine.py."""

from datetime import date
from decimal import Decimal
import pytest

from diff_engine import (
    calculate_billing_days,
    calculate_units_per_day,
    check_bill_sanity,
    compute_bill_diff,
    compute_line_item_diffs,
    to_decimal,
    validate_line_items,
)


def test_to_decimal_valid_and_invalid():
    assert to_decimal(100) == Decimal("100")
    assert to_decimal("245.50") == Decimal("245.50")
    assert to_decimal(12.34) == Decimal("12.34")
    with pytest.raises(ValueError):
        to_decimal(True, "flag")
    with pytest.raises(ValueError):
        to_decimal(None, "empty")
    with pytest.raises(ValueError):
        to_decimal("abc", "bad")
    with pytest.raises(ValueError):
        to_decimal("NaN", "nan")


def test_calculate_billing_days():
    assert calculate_billing_days("2026-09-01", "2026-09-30") == 30
    assert calculate_billing_days("2026-10-01", "2026-10-31") == 31
    assert calculate_billing_days("2026-10-15", "2026-10-15") == 1
    with pytest.raises(ValueError):
        calculate_billing_days("2026-10-15", "2026-10-01")


def test_calculate_units_per_day():
    assert calculate_units_per_day(Decimal("300"), 30) == Decimal("10.00")
    assert calculate_units_per_day(Decimal("245"), 31) == Decimal("7.90")
    assert calculate_units_per_day(Decimal("100"), 0) is None
    assert calculate_units_per_day(Decimal("100"), -5) is None


def test_validate_line_items_within_and_outside_tolerance():
    items = [
        {"label": "Energy Charges", "amount": Decimal("1220.00")},
        {"label": "Fixed Charges", "amount": Decimal("150.00")},
    ]
    exact = validate_line_items(items, Decimal("1370.00"))
    assert exact["valid"] is True
    assert exact["warning"] is False
    assert exact["difference"] == Decimal("0.00")

    within_tol = validate_line_items(items, Decimal("1370.85"))
    assert within_tol["valid"] is True
    assert within_tol["warning"] is False
    assert within_tol["difference"] == Decimal("0.85")

    over_tol = validate_line_items(items, Decimal("1400.00"))
    assert over_tol["valid"] is False
    assert over_tol["warning"] is True
    assert over_tol["difference"] == Decimal("30.00")

    empty_res = validate_line_items([], Decimal("500.00"))
    assert empty_res["hasLineItems"] is False
    assert empty_res["valid"] is True
    assert empty_res["warning"] is False


def test_compute_line_item_diffs():
    prev_items = [
        {"label": "Energy Charges", "amount": Decimal("1100.00")},
        {"label": "Fixed Charges", "amount": Decimal("150.00")},
        {"label": "Old Arrears", "amount": Decimal("100.00")},
    ]
    curr_items = [
        {"label": "energy charges", "amount": Decimal("1220.00")},
        {"label": "Fixed Charges", "amount": Decimal("150.00")},
        {"label": "Fuel Adjustment", "amount": Decimal("98.00")},
    ]
    diffs = compute_line_item_diffs(curr_items, prev_items)
    by_label = {d["label"].lower(): d for d in diffs}

    assert by_label["energy charges"]["changeAmount"] == Decimal("120.00")
    assert by_label["fixed charges"]["changeAmount"] == Decimal("0.00")
    assert by_label["fuel adjustment"]["previousAmount"] == Decimal("0.00")
    assert by_label["fuel adjustment"]["changeAmount"] == Decimal("98.00")
    assert by_label["old arrears"]["currentAmount"] == Decimal("0.00")
    assert by_label["old arrears"]["changeAmount"] == Decimal("-100.00")


def test_compute_bill_diff_first_bill():
    bill = {
        "unitsConsumed": Decimal("180"),
        "billingDays": 30,
        "totalAmountDue": Decimal("1350.00"),
        "lineItems": [{"label": "Energy Charges", "amount": Decimal("1350.00")}],
    }
    diff = compute_bill_diff(bill, None)
    assert diff["hasPrevious"] is False
    assert diff["currentTotal"] == Decimal("1350.00")
    assert diff["currentUnits"] == Decimal("180.00")
    assert diff["currentUnitsPerDay"] == Decimal("6.00")
    assert diff["totalChange"] is None
    assert diff["lineItemValidation"]["warning"] is False


def test_compute_bill_diff_increase_and_decrease():
    prev = {
        "unitsConsumed": Decimal("180"),
        "billingDays": 30,
        "totalAmountDue": Decimal("1350.00"),
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1200.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
        ],
    }
    curr = {
        "unitsConsumed": Decimal("240"),
        "billingDays": 32,
        "totalAmountDue": Decimal("1950.00"),
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1800.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
        ],
    }
    diff = compute_bill_diff(curr, prev)
    assert diff["hasPrevious"] is True
    assert diff["totalChange"] == Decimal("600.00")
    assert diff["unitChange"] == Decimal("60.00")
    assert diff["daysChange"] == 2
    assert diff["previousUnitsPerDay"] == Decimal("6.00")
    assert diff["currentUnitsPerDay"] == Decimal("7.50")
    assert diff["unitsPerDayChange"] == Decimal("1.50")
    assert diff["lineItemDiffs"][0]["changeAmount"] == Decimal("600.00")


def test_compute_bill_diff_rejects_bad_billing_days_type():
    with pytest.raises(ValueError):
        compute_bill_diff(
            {
                "unitsConsumed": Decimal("100"),
                "billingDays": True,
                "totalAmountDue": Decimal("500"),
            },
            None,
        )


def test_sanity_warning_period_too_long_or_short():
    long_res = check_bill_sanity(
        {
            "billingDays": 65,
            "billDate": "2026-10-31",
            "unitsConsumed": Decimal("200"),
            "totalAmountDue": Decimal("1500"),
        },
        today=date(2026, 11, 28),
    )
    assert "This billing period looks unusual. Please check the dates." in long_res["warnings"]
    assert "periodStart" in long_res["flaggedFields"]

    short_res = check_bill_sanity(
        {
            "billingDays": 15,
            "billDate": "2026-10-31",
            "unitsConsumed": Decimal("100"),
            "totalAmountDue": Decimal("800"),
        },
        today=date(2026, 11, 28),
    )
    assert "This billing period looks unusual. Please check the dates." in short_res["warnings"]


def test_sanity_warning_date_before_2015_or_over_1_year_ahead():
    old_res = check_bill_sanity(
        {
            "billingDays": 30,
            "billDate": "2014-12-31",
            "dueDate": "2015-01-15",
            "unitsConsumed": Decimal("150"),
            "totalAmountDue": Decimal("1000"),
        },
        today=date(2026, 11, 28),
    )
    assert "This date looks unusual. Please check it." in old_res["warnings"]
    assert "billDate" in old_res["flaggedFields"]

    future_res = check_bill_sanity(
        {
            "billingDays": 30,
            "billDate": "2026-11-28",
            "dueDate": "2028-01-01",
            "unitsConsumed": Decimal("150"),
            "totalAmountDue": Decimal("1000"),
        },
        today=date(2026, 11, 28),
    )
    assert "This date looks unusual. Please check it." in future_res["warnings"]
    assert "dueDate" in future_res["flaggedFields"]


def test_sanity_warning_high_total_vs_units():
    high_res = check_bill_sanity(
        {
            "billingDays": 30,
            "billDate": "2026-11-01",
            "unitsConsumed": Decimal("10"),
            "totalAmountDue": Decimal("1500"),
        },
        today=date(2026, 11, 28),
    )
    assert "This total looks high for the units used. Please check it." in high_res["warnings"]
    assert set(["totalAmountDue", "unitsConsumed"]).issubset(set(high_res["flaggedFields"]))


def test_compute_bill_diff_largest_charge_and_empty_fallback():
    prev, curr = (
        {
            "unitsConsumed": Decimal("180"),
            "billingDays": 30,
            "totalAmountDue": Decimal("1350.00"),
            "lineItems": [],
        },
        {
            "unitsConsumed": Decimal("240"),
            "billingDays": 31,
            "totalAmountDue": Decimal("1950.00"),
            "lineItems": [
                {"label": "Fixed Charges", "amount": Decimal("150.00")},
                {"label": "Energy Charges", "amount": Decimal("1800.00")},
            ],
        },
    )
    diff_with_items = compute_bill_diff(curr, prev)
    assert diff_with_items["largestCharge"] == {"label": "Energy Charges", "amount": Decimal("1800.00")}
    assert diff_with_items["largestChargeMessage"] is None

    diff_empty = compute_bill_diff(prev, None)
    assert diff_empty["largestCharge"] is None
    assert diff_empty["largestChargeMessage"] == "charge breakdown not found on this bill."
