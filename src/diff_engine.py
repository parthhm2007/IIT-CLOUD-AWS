"""Deterministic arithmetic and comparison logic for Bijli Bill Explainer.

All math runs here in pure Python functions using Decimal for exact currency
and unit representation. Never invokes any AI model.
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Optional

LINE_ITEM_TOLERANCE = Decimal("1.00")
TWO_PLACES = Decimal("0.01")
IST = timezone(timedelta(hours=5, minutes=30))


def to_decimal(value: Any, field_name: str = "value") -> Decimal:
    """Convert a numeric or string value to Decimal cleanly (rejecting bool/NaN)."""
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field_name} must be a valid number")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number") from exc
    if not dec.is_finite():
        raise ValueError(f"{field_name} must be a finite number")
    return dec


def round_two(value: Decimal) -> Decimal:
    """Round a Decimal to 2 decimal places using standard half-up rounding."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_billing_days(period_start: str, period_end: str) -> int:
    """Calculate inclusive billing cycle days between two ISO YYYY-MM-DD dates."""
    start = date.fromisoformat(period_start)
    end = date.fromisoformat(period_end)
    if end < start:
        raise ValueError("periodEnd must be on or after periodStart")
    return (end - start).days + 1


def calculate_units_per_day(units: Decimal, billing_days: int) -> Optional[Decimal]:
    """Compute average daily electricity units (kWh/day) rounded to 2 decimals."""
    if billing_days <= 0:
        return None
    return round_two(units / Decimal(billing_days))


def validate_line_items(
    line_items: list[dict[str, Any]],
    total_amount: Decimal,
    tolerance: Decimal = LINE_ITEM_TOLERANCE,
) -> dict[str, Any]:
    """Verify whether line item amounts sum to total_amount within tolerance.

    Returns validation metadata including a warning boolean when line items exist
    and diverge from total_amount by more than `tolerance`.
    """
    total = round_two(to_decimal(total_amount, "totalAmountDue"))
    if not line_items:
        return {
            "hasLineItems": False,
            "valid": True,
            "lineItemsSum": Decimal("0.00"),
            "totalAmount": total,
            "difference": Decimal("0.00"),
            "warning": False,
        }

    items_sum = sum(
        (to_decimal(item["amount"], "lineItem.amount") for item in line_items),
        Decimal("0.00"),
    )
    items_sum = round_two(items_sum)
    diff = round_two(total - items_sum)
    warning = abs(diff) > tolerance

    return {
        "hasLineItems": True,
        "valid": not warning,
        "lineItemsSum": items_sum,
        "totalAmount": total,
        "difference": diff,
        "warning": warning,
    }


def _add_one_year(ref: date) -> date:
    """Return calendar date one year after ref (handling Feb 29 safely)."""
    try:
        return ref.replace(year=ref.year + 1)
    except ValueError:
        return ref.replace(year=ref.year + 1, day=28)


def check_bill_sanity(
    bill: dict[str, Any],
    today: Optional[date] = None,
) -> dict[str, Any]:
    """Run non-blocking sanity checks on bill period length, dates, and amount ratio."""
    ref_today = today or datetime.now(IST).date()
    max_future = _add_one_year(ref_today)
    min_date = date(2015, 1, 1)

    warnings: list[str] = []
    flagged: list[str] = []

    def _warn(msg: str, *fields: str) -> None:
        if msg not in warnings:
            warnings.append(msg)
        for f in fields:
            if f and f not in flagged:
                flagged.append(f)

    raw_days = bill.get("billingDays")
    if raw_days is not None:
        days = _to_billing_days(raw_days, "billingDays")
        if days < 20 or days > 62:
            _warn(
                "This billing period looks unusual. Please check the dates.",
                "periodStart",
                "periodEnd",
            )

    for field_name in ("billDate", "dueDate"):
        raw_d = bill.get(field_name)
        if raw_d:
            parsed_d = date.fromisoformat(str(raw_d))
            if parsed_d < min_date or parsed_d > max_future:
                _warn("This date looks unusual. Please check it.", field_name)

    units = round_two(to_decimal(bill["unitsConsumed"], "unitsConsumed"))
    total = round_two(to_decimal(bill["totalAmountDue"], "totalAmountDue"))
    if total > Decimal("100") * units:
        _warn(
            "This total looks high for the units used. Please check it.",
            "totalAmountDue",
            "unitsConsumed",
        )

    return {"warnings": warnings, "flaggedFields": flagged}


def compute_line_item_diffs(
    current_items: list[dict[str, Any]],
    previous_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compute per-label amount changes between current and previous bill line items."""
    prev_map: dict[str, tuple[str, Decimal]] = {}
    for item in previous_items or []:
        label = str(item.get("label", "")).strip()
        if not label:
            continue
        key = label.lower()
        amt = round_two(to_decimal(item["amount"], f"previous lineItem '{label}'"))
        if key in prev_map:
            existing_label, existing_amt = prev_map[key]
            prev_map[key] = (existing_label, round_two(existing_amt + amt))
        else:
            prev_map[key] = (label, amt)

    curr_map: dict[str, tuple[str, Decimal]] = {}
    curr_order: list[str] = []
    for item in current_items or []:
        label = str(item.get("label", "")).strip()
        if not label:
            continue
        key = label.lower()
        amt = round_two(to_decimal(item["amount"], f"current lineItem '{label}'"))
        if key in curr_map:
            existing_label, existing_amt = curr_map[key]
            curr_map[key] = (existing_label, round_two(existing_amt + amt))
        else:
            curr_map[key] = (label, amt)
            curr_order.append(key)

    diffs: list[dict[str, Any]] = []
    seen: set[str] = set()

    for key in curr_order:
        seen.add(key)
        label, curr_amt = curr_map[key]
        prev_amt = prev_map[key][1] if key in prev_map else Decimal("0.00")
        diffs.append(
            {
                "label": label,
                "currentAmount": curr_amt,
                "previousAmount": prev_amt,
                "changeAmount": round_two(curr_amt - prev_amt),
            }
        )

    for key, (label, prev_amt) in prev_map.items():
        if key not in seen:
            diffs.append(
                {
                    "label": label,
                    "currentAmount": Decimal("0.00"),
                    "previousAmount": prev_amt,
                    "changeAmount": round_two(Decimal("0.00") - prev_amt),
                }
            )

    return diffs


def find_largest_charge(
    line_items: list[dict[str, Any]],
) -> tuple[Optional[dict[str, Any]], Optional[str]]:
    """Return the single largest printed charge or fallback message if empty."""
    if not line_items:
        return None, "charge breakdown not found on this bill."
    best_label = ""
    best_amount: Optional[Decimal] = None
    for item in line_items:
        amt = round_two(to_decimal(item.get("amount", 0), "lineItem.amount"))
        if best_amount is None or amt > best_amount:
            best_amount = amt
            best_label = str(item.get("label", "")).strip()
    if best_amount is None:
        return None, "charge breakdown not found on this bill."
    return {"label": best_label, "amount": best_amount}, None


def _to_billing_days(value: Any, field_name: str = "billingDays") -> int:
    """Validate and convert billingDays cleanly (accepting DynamoDB Decimal ints)."""
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field_name} must be an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, Decimal) and value.is_finite() and value == value.to_integral_value():
        return int(value)
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    raise ValueError(f"{field_name} must be an integer")


def compute_bill_diff(
    current_bill: dict[str, Any],
    previous_bill: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Compute deterministic differences between current_bill and previous_bill."""
    curr_total = round_two(to_decimal(current_bill["totalAmountDue"], "totalAmountDue"))
    curr_units = round_two(to_decimal(current_bill["unitsConsumed"], "unitsConsumed"))
    curr_days = _to_billing_days(current_bill["billingDays"], "billingDays")
    curr_rate = calculate_units_per_day(curr_units, curr_days)
    curr_items = current_bill.get("lineItems") or []
    line_item_validation = validate_line_items(curr_items, curr_total)
    largest_charge, largest_msg = find_largest_charge(curr_items)

    if previous_bill is None:
        return {
            "hasPrevious": False,
            "currentTotal": curr_total,
            "previousTotal": None,
            "totalChange": None,
            "totalChangePercent": None,
            "currentUnits": curr_units,
            "previousUnits": None,
            "unitChange": None,
            "unitChangePercent": None,
            "currentDays": curr_days,
            "previousDays": None,
            "daysChange": None,
            "currentUnitsPerDay": curr_rate,
            "previousUnitsPerDay": None,
            "unitsPerDayChange": None,
            "lineItemDiffs": [],
            "lineItemValidation": line_item_validation,
            "largestCharge": largest_charge,
            "largestChargeMessage": largest_msg,
        }

    prev_total = round_two(to_decimal(previous_bill["totalAmountDue"], "previous.totalAmountDue"))
    prev_units = round_two(to_decimal(previous_bill["unitsConsumed"], "previous.unitsConsumed"))
    prev_days = _to_billing_days(previous_bill["billingDays"], "previous.billingDays")
    prev_rate = calculate_units_per_day(prev_units, prev_days)
    prev_items = previous_bill.get("lineItems") or []

    total_change = round_two(curr_total - prev_total)
    total_change_pct = (
        round_two((total_change / prev_total) * Decimal("100"))
        if prev_total > Decimal("0.00")
        else None
    )

    unit_change = round_two(curr_units - prev_units)
    unit_change_pct = (
        round_two((unit_change / prev_units) * Decimal("100"))
        if prev_units > Decimal("0.00")
        else None
    )

    days_change = curr_days - prev_days
    rate_change = (
        round_two(curr_rate - prev_rate)
        if curr_rate is not None and prev_rate is not None
        else None
    )

    return {
        "hasPrevious": True,
        "currentTotal": curr_total,
        "previousTotal": prev_total,
        "totalChange": total_change,
        "totalChangePercent": total_change_pct,
        "currentUnits": curr_units,
        "previousUnits": prev_units,
        "unitChange": unit_change,
        "unitChangePercent": unit_change_pct,
        "currentDays": curr_days,
        "previousDays": prev_days,
        "daysChange": days_change,
        "currentUnitsPerDay": curr_rate,
        "previousUnitsPerDay": prev_rate,
        "unitsPerDayChange": rate_change,
        "lineItemDiffs": compute_line_item_diffs(curr_items, prev_items),
        "lineItemValidation": line_item_validation,
        "largestCharge": largest_charge,
        "largestChargeMessage": largest_msg,
    }
