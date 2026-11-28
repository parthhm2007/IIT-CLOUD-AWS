"""Deterministic multilingual template-based bill explanation generator.

Supports English ('en'), Hindi ('hi'), and Marathi ('mr').
Strict Rule: Explain ONLY numbers printed on the bill and deterministic diffs
computed in diff_engine. Never mention tariff rates, slabs, or rules.
"""

from decimal import Decimal
from typing import Any

SUPPORTED_LANGUAGES = ("en", "hi", "mr")


def _fmt_num(val: Any) -> str:
    """Format a Decimal/number cleanly without trailing .00 for whole numbers."""
    dec = Decimal(str(val))
    if dec == dec.to_integral_value():
        return f"{int(dec):,}"
    return f"{dec:,.2f}"


def _fmt_rate(val: Any) -> str:
    """Format daily consumption rate to 2 decimal places."""
    return f"{Decimal(str(val)):.2f}"


def _top_changed_line_items(line_item_diffs: list[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
    """Return top changed line items ordered by absolute change magnitude."""
    changed = [
        item for item in (line_item_diffs or [])
        if Decimal(str(item["changeAmount"])) != Decimal("0")
    ]
    changed.sort(key=lambda x: abs(Decimal(str(x["changeAmount"]))), reverse=True)
    return changed[:limit]


def _build_english(bill: dict[str, Any], diff: dict[str, Any]) -> dict[str, Any]:
    curr_total = _fmt_num(diff["currentTotal"])
    curr_units = _fmt_num(diff["currentUnits"])
    curr_days = diff["currentDays"]
    curr_rate = _fmt_rate(diff["currentUnitsPerDay"]) if diff["currentUnitsPerDay"] is not None else "N/A"
    points: list[str] = []

    if not diff["hasPrevious"]:
        headline = f"Your electricity bill is ₹{curr_total} for {curr_units} units."
        points.append("This is your first saved bill. Add last month's bill to see what changed.")
        points.append(
            f"This bill covers {curr_days} days ({bill.get('periodStart', '')} to {bill.get('periodEnd', '')}), "
            f"with an average of {curr_rate} units per day."
        )
        line_items = bill.get("lineItems") or []
        if line_items:
            parts = [f"{item['label']}: ₹{_fmt_num(item['amount'])}" for item in line_items[:4]]
            points.append("Printed bill components: " + ", ".join(parts) + ".")
    else:
        prev_total = _fmt_num(diff["previousTotal"])
        prev_units = _fmt_num(diff["previousUnits"])
        prev_days = diff["previousDays"]
        prev_rate = _fmt_rate(diff["previousUnitsPerDay"]) if diff["previousUnitsPerDay"] is not None else "N/A"
        total_chg = Decimal(str(diff["totalChange"]))
        unit_chg = Decimal(str(diff["unitChange"]))
        days_chg = diff["daysChange"]

        if total_chg > 0:
            headline = f"Your bill went up by ₹{_fmt_num(total_chg)} (from ₹{prev_total} to ₹{curr_total})."
        elif total_chg < 0:
            headline = f"Your bill went down by ₹{_fmt_num(abs(total_chg))} (from ₹{prev_total} to ₹{curr_total})."
        else:
            headline = f"Your bill stayed the same at ₹{curr_total}."

        if unit_chg > 0:
            points.append(
                f"You used {_fmt_num(unit_chg)} more units than the previous bill ({curr_units} vs {prev_units} units)."
            )
        elif unit_chg < 0:
            points.append(
                f"You used {_fmt_num(abs(unit_chg))} fewer units than the previous bill ({curr_units} vs {prev_units} units)."
            )
        else:
            points.append(f"Your unit usage was unchanged at {curr_units} units.")

        if days_chg != 0:
            direction = "longer" if days_chg > 0 else "shorter"
            points.append(
                f"The billing period was {abs(days_chg)} day(s) {direction} ({curr_days} days vs {prev_days} days), "
                f"averaging {curr_rate} units/day compared to {prev_rate} units/day earlier."
            )
        else:
            points.append(
                f"Both bills cover {curr_days} days; daily average was {curr_rate} units/day vs {prev_rate} units/day earlier."
            )

        for item in _top_changed_line_items(diff.get("lineItemDiffs", [])):
            chg = Decimal(str(item["changeAmount"]))
            verb = "increased" if chg > 0 else "decreased"
            points.append(
                f"{item['label']} {verb} by ₹{_fmt_num(abs(chg))} "
                f"(from ₹{_fmt_num(item['previousAmount'])} to ₹{_fmt_num(item['currentAmount'])})."
            )

    val = diff.get("lineItemValidation") or {}
    if val.get("warning"):
        points.append(
            f"Note: The entered line items add up to ₹{_fmt_num(val['lineItemsSum'])}, "
            f"which differs from the total ₹{_fmt_num(val['totalAmount'])} by ₹{_fmt_num(abs(Decimal(str(val['difference']))))}."
        )

    largest = diff.get("largestCharge")
    if largest:
        points.append(
            f"Largest printed charge: {largest['label']} (₹{_fmt_num(largest['amount'])})."
        )
    else:
        points.append("Largest charge: charge breakdown not found on this bill.")

    return {
        "language": "en",
        "headline": headline,
        "points": points,
        "summary": " ".join([headline] + points),
    }


def _build_hindi(bill: dict[str, Any], diff: dict[str, Any]) -> dict[str, Any]:
    curr_total = _fmt_num(diff["currentTotal"])
    curr_units = _fmt_num(diff["currentUnits"])
    curr_days = diff["currentDays"]
    curr_rate = _fmt_rate(diff["currentUnitsPerDay"]) if diff["currentUnitsPerDay"] is not None else "N/A"
    points: list[str] = []

    if not diff["hasPrevious"]:
        headline = f"आपका बिजली बिल {curr_units} यूनिट के लिए ₹{curr_total} है।"
        points.append("यह आपका पहला सेव किया गया बिल है। बदलाव देखने के लिए पिछले महीने का बिल जोड़ें।")
        points.append(
            f"यह बिल {curr_days} दिनों ({bill.get('periodStart', '')} से {bill.get('periodEnd', '')}) का है, "
            f"जिसमें रोज़ाना औसत {curr_rate} यूनिट खपत हुई।"
        )
        line_items = bill.get("lineItems") or []
        if line_items:
            parts = [f"{item['label']}: ₹{_fmt_num(item['amount'])}" for item in line_items[:4]]
            points.append("बिल में छपे मुख्य हिस्से: " + ", ".join(parts) + "।")
    else:
        prev_total = _fmt_num(diff["previousTotal"])
        prev_units = _fmt_num(diff["previousUnits"])
        prev_days = diff["previousDays"]
        prev_rate = _fmt_rate(diff["previousUnitsPerDay"]) if diff["previousUnitsPerDay"] is not None else "N/A"
        total_chg = Decimal(str(diff["totalChange"]))
        unit_chg = Decimal(str(diff["unitChange"]))
        days_chg = diff["daysChange"]

        if total_chg > 0:
            headline = f"आपका बिल ₹{_fmt_num(total_chg)} बढ़ गया है (₹{prev_total} से ₹{curr_total})।"
        elif total_chg < 0:
            headline = f"आपका बिल ₹{_fmt_num(abs(total_chg))} कम हुआ है (₹{prev_total} से ₹{curr_total})।"
        else:
            headline = f"आपका बिल ₹{curr_total} पर पहले जैसा ही है।"

        if unit_chg > 0:
            points.append(
                f"पिछले बिल की तुलना में {_fmt_num(unit_chg)} यूनिट अधिक खर्च हुए ({prev_units} से बढ़कर {curr_units} यूनिट)।"
            )
        elif unit_chg < 0:
            points.append(
                f"पिछले बिल की तुलना में {_fmt_num(abs(unit_chg))} यूनिट कम खर्च हुए ({prev_units} से घटकर {curr_units} यूनिट)।"
            )
        else:
            points.append(f"यूनिट खपत {curr_units} यूनिट पर समान रही।")

        if days_chg != 0:
            adj = "ज्यादा" if days_chg > 0 else "कम"
            points.append(
                f"बिलिंग अवधि {abs(days_chg)} दिन {adj} थी ({prev_days} दिनों के मुकाबले {curr_days} दिन), "
                f"और रोज़ाना औसत {prev_rate} से बदलकर {curr_rate} यूनिट/दिन रहा।"
            )
        else:
            points.append(
                f"दोनों बिल {curr_days} दिनों के हैं; रोज़ाना औसत पहले {prev_rate} और अब {curr_rate} यूनिट/दिन है।"
            )

        for item in _top_changed_line_items(diff.get("lineItemDiffs", [])):
            chg = Decimal(str(item["changeAmount"]))
            verb = "बढ़ा" if chg > 0 else "घटा"
            points.append(
                f"{item['label']} ₹{_fmt_num(abs(chg))} {verb} "
                f"(₹{_fmt_num(item['previousAmount'])} से ₹{_fmt_num(item['currentAmount'])})।"
            )

    val = diff.get("lineItemValidation") or {}
    if val.get("warning"):
        points.append(
            f"ध्यान दें: दर्ज की गई मदों का जोड़ ₹{_fmt_num(val['lineItemsSum'])} है, "
            f"जो कुल बिल ₹{_fmt_num(val['totalAmount'])} से ₹{_fmt_num(abs(Decimal(str(val['difference']))))} अलग है।"
        )

    largest = diff.get("largestCharge")
    if largest:
        points.append(
            f"सबसे बड़ा छपा शुल्क: {largest['label']} (₹{_fmt_num(largest['amount'])})।"
        )
    else:
        points.append("सबसे बड़ा शुल्क: इस बिल में शुल्क का विवरण नहीं मिला।")

    return {
        "language": "hi",
        "headline": headline,
        "points": points,
        "summary": " ".join([headline] + points),
    }


def _build_marathi(bill: dict[str, Any], diff: dict[str, Any]) -> dict[str, Any]:
    curr_total = _fmt_num(diff["currentTotal"])
    curr_units = _fmt_num(diff["currentUnits"])
    curr_days = diff["currentDays"]
    curr_rate = _fmt_rate(diff["currentUnitsPerDay"]) if diff["currentUnitsPerDay"] is not None else "N/A"
    points: list[str] = []

    if not diff["hasPrevious"]:
        headline = f"तुमचे वीज बिल {curr_units} युनिटसाठी ₹{curr_total} आहे."
        points.append("हे तुमचे पहिले जतन केलेले बिल आहे. बदल पाहण्यासाठी मागील महिन्याचे बिल जोडा.")
        points.append(
            f"हे बिल {curr_days} दिवसांचे ({bill.get('periodStart', '')} ते {bill.get('periodEnd', '')}) आहे, "
            f"ज्यामध्ये दररोज सरासरी {curr_rate} युनिट वापर झाला."
        )
        line_items = bill.get("lineItems") or []
        if line_items:
            parts = [f"{item['label']}: ₹{_fmt_num(item['amount'])}" for item in line_items[:4]]
            points.append("बिलातील मुख्य भाग: " + ", ".join(parts) + ".")
    else:
        prev_total = _fmt_num(diff["previousTotal"])
        prev_units = _fmt_num(diff["previousUnits"])
        prev_days = diff["previousDays"]
        prev_rate = _fmt_rate(diff["previousUnitsPerDay"]) if diff["previousUnitsPerDay"] is not None else "N/A"
        total_chg = Decimal(str(diff["totalChange"]))
        unit_chg = Decimal(str(diff["unitChange"]))
        days_chg = diff["daysChange"]

        if total_chg > 0:
            headline = f"तुमचे बिल ₹{_fmt_num(total_chg)} ने वाढले आहे (₹{prev_total} वरून ₹{curr_total})."
        elif total_chg < 0:
            headline = f"तुमचे बिल ₹{_fmt_num(abs(total_chg))} ने कमी झाले आहे (₹{prev_total} वरून ₹{curr_total})."
        else:
            headline = f"तुमचे बिल ₹{curr_total} वर पूर्वीइतकेच आहे."

        if unit_chg > 0:
            points.append(
                f"मागील बिलापेक्षा {_fmt_num(unit_chg)} युनिट जास्त वापर झाला ({prev_units} वरून {curr_units} युनिट)."
            )
        elif unit_chg < 0:
            points.append(
                f"मागील बिलापेक्षा {_fmt_num(abs(unit_chg))} युनिट कमी वापर झाला ({prev_units} वरून {curr_units} युनिट)."
            )
        else:
            points.append(f"युनिट वापर {curr_units} युनिटवर समान राहिला.")

        if days_chg != 0:
            adj = "जास्त" if days_chg > 0 else "कमी"
            points.append(
                f"बिल कालावधी {abs(days_chg)} दिवसांनी {adj} होता ({prev_days} दिवसांच्या तुलनेत {curr_days} दिवस), "
                f"आणि दैनंदिन सरासरी {prev_rate} वरून {curr_rate} युनिट/दिवस राहिली."
            )
        else:
            points.append(
                f"दोन्ही बिले {curr_days} दिवसांची आहेत; दैनंदिन सरासरी आधी {prev_rate} आणि आता {curr_rate} युनिट/दिवस आहे."
            )

        for item in _top_changed_line_items(diff.get("lineItemDiffs", [])):
            chg = Decimal(str(item["changeAmount"]))
            verb = "वाढले" if chg > 0 else "कमी झाले"
            points.append(
                f"{item['label']} ₹{_fmt_num(abs(chg))} ने {verb} "
                f"(₹{_fmt_num(item['previousAmount'])} वरून ₹{_fmt_num(item['currentAmount'])})."
            )

    val = diff.get("lineItemValidation") or {}
    if val.get("warning"):
        points.append(
            f"सूचना: नोंदवलेल्या बाबींची बेरीज ₹{_fmt_num(val['lineItemsSum'])} आहे, "
            f"जी एकूण बिल ₹{_fmt_num(val['totalAmount'])} पेक्षा ₹{_fmt_num(abs(Decimal(str(val['difference']))))} ने वेगळी आहे."
        )

    largest = diff.get("largestCharge")
    if largest:
        points.append(
            f"सर्वात मोठे छापील शुल्क: {largest['label']} (₹{_fmt_num(largest['amount'])})."
        )
    else:
        points.append("सर्वात मोठे शुल्क: या बिलात शुल्काचा तपशील आढळला नाही.")

    return {
        "language": "mr",
        "headline": headline,
        "points": points,
        "summary": " ".join([headline] + points),
    }


def generate_explanation(
    bill: dict[str, Any],
    diff: dict[str, Any],
    language: str = "en",
) -> dict[str, Any]:
    """Generate a deterministic plain-language explanation in en, hi, or mr."""
    lang = (language or "en").lower().strip()
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language '{language}'. Supported: {', '.join(SUPPORTED_LANGUAGES)}")

    if lang == "hi":
        return _build_hindi(bill, diff)
    if lang == "mr":
        return _build_marathi(bill, diff)
    return _build_english(bill, diff)
