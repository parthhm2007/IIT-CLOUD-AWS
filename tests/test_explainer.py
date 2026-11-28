"""Unit tests for multilingual deterministic explanations in src/explainer.py."""

from decimal import Decimal
import pytest

from diff_engine import compute_bill_diff
from explainer import generate_explanation


def _sample_pair():
    prev = {
        "periodStart": "2026-09-01",
        "periodEnd": "2026-09-30",
        "billingDays": 30,
        "unitsConsumed": Decimal("220"),
        "totalAmountDue": Decimal("1720.00"),
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1100.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
        ],
    }
    curr = {
        "periodStart": "2026-10-01",
        "periodEnd": "2026-10-31",
        "billingDays": 31,
        "unitsConsumed": Decimal("245"),
        "totalAmountDue": Decimal("1830.00"),
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1220.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
        ],
    }
    return prev, curr


def test_first_bill_multilingual():
    prev, _ = _sample_pair()
    diff = compute_bill_diff(prev, None)

    en = generate_explanation(prev, diff, "en")
    hi = generate_explanation(prev, diff, "hi")
    mr = generate_explanation(prev, diff, "mr")

    assert "1,720" in en["headline"]
    assert "220" in en["headline"]
    assert "1,720" in hi["headline"]
    assert "1,720" in mr["headline"]
    assert en["language"] == "en"
    assert hi["language"] == "hi"
    assert mr["language"] == "mr"


def test_increase_explanation_all_languages_no_tariff_hallucinations():
    prev, curr = _sample_pair()
    diff = compute_bill_diff(curr, prev)

    for lang in ("en", "hi", "mr"):
        res = generate_explanation(curr, diff, lang)
        text = res["summary"]
        assert "110" in text  # 1830 - 1720
        assert "25" in text   # 245 - 220
        assert "Energy Charges" in text
        lower = text.lower()
        assert "slab" not in lower
        assert "tariff" not in lower


def test_decrease_and_same_bill():
    prev, curr = _sample_pair()
    diff_down = compute_bill_diff(prev, curr)
    res_down = generate_explanation(prev, diff_down, "en")
    assert "went down by ₹110" in res_down["headline"]
    assert "25 fewer units" in res_down["summary"]

    diff_same = compute_bill_diff(prev, prev)
    res_same = generate_explanation(prev, diff_same, "en")
    assert "stayed the same" in res_same["headline"]


def test_line_item_mismatch_warning_in_explanation():
    bill = {
        "periodStart": "2026-10-01",
        "periodEnd": "2026-10-31",
        "billingDays": 31,
        "unitsConsumed": Decimal("245"),
        "totalAmountDue": Decimal("1830.00"),
        "lineItems": [{"label": "Energy Charges", "amount": Decimal("1200.00")}],
    }
    diff = compute_bill_diff(bill, None)
    assert diff["lineItemValidation"]["warning"] is True

    en = generate_explanation(bill, diff, "en")
    hi = generate_explanation(bill, diff, "hi")
    mr = generate_explanation(bill, diff, "mr")

    assert "1,200" in en["summary"] and "630" in en["summary"]
    assert "1,200" in hi["summary"] and "630" in hi["summary"]
    assert "1,200" in mr["summary"] and "630" in mr["summary"]


def test_first_saved_bill_includes_first_bill_message_in_all_languages():
    prev, _ = _sample_pair()
    diff = compute_bill_diff(prev, None)

    en = generate_explanation(prev, diff, "en")
    hi = generate_explanation(prev, diff, "hi")
    mr = generate_explanation(prev, diff, "mr")

    assert "This is your first saved bill. Add last month's bill to see what changed." in en["summary"]
    assert "पहला" in hi["summary"] and "पिछले महीने" in hi["summary"]
    assert "पहिले" in mr["summary"] and "मागील महिन्याचे" in mr["summary"]


def test_explainer_largest_charge_and_missing_breakdown_message():
    _, curr = _sample_pair()
    diff = compute_bill_diff(curr, None)
    en = generate_explanation(curr, diff, "en")
    assert "Energy Charges" in en["summary"] and "1,220" in en["summary"]
    for appliance in ("geyser", "fridge", "air conditioner", "appliance"):
        assert appliance not in en["summary"].lower()

    no_items = dict(curr, lineItems=[])
    diff_no_items = compute_bill_diff(no_items, None)
    en_no = generate_explanation(no_items, diff_no_items, "en")
    hi_no = generate_explanation(no_items, diff_no_items, "hi")
    mr_no = generate_explanation(no_items, diff_no_items, "mr")
    assert "charge breakdown not found on this bill." in en_no["summary"].lower()
    assert hi_no["summary"] != en_no["summary"]
    assert mr_no["summary"] != en_no["summary"]


def test_unsupported_language():
    bill, _ = _sample_pair()
    diff = compute_bill_diff(bill, None)
    with pytest.raises(ValueError):
        generate_explanation(bill, diff, "fr")
