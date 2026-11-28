"""Deterministic Amazon Textract response parser for Bijli Bill Explainer.

Extracts ONLY printed numeric bill fields and dates from Textract
DetectDocumentText LINE blocks. Matches any non-PII, non-summary
'Label: amount' line item in printed order. Drops low-confidence (< 90) lines
and any line containing PII indicators before pattern matching. Never returns
raw unmatched text or invokes any AI model.
"""

import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from diff_engine import find_largest_charge, round_two, to_decimal

CONFIDENCE_THRESHOLD = 90.0

PII_KEYWORDS_RE = re.compile(
    r"\b("
    r"consumer\s*name|customer\s*name|a/?c\s*holder|bill\s*to|name|"
    r"address|addr|pin\s*code|pincode|flat\s*no|house\s*no|street|road|"
    r"consumer\s*(?:no|num|number|id)|consumer(?=\s*[:\-])|ca\s*(?:no|num|number)|"
    r"account\s*(?:no|num|number)|service\s*(?:no|num|number)|sc\s*no|"
    r"meter\s*(?:no|num|number|id|sr)|meter(?=\s*[:\-])|serial\s*(?:no|num|number)|"
    r"phone|mobile|mob\s*(?:no)?|tel|contact\s*(?:no|number)|e-?mail"
    r")\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(r"(?:\+91[\s\-]?|(?<!\d))[6-9]\d{9}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

DATE_TOKEN = r"(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{2,4})"
UNIT_SUFFIX_RE = re.compile(r"^\s*(?:kva|kwh|kw|days?)\b", re.IGNORECASE)
NUM_TOKEN = r"(?:₹|Rs\.?|INR)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)(?!\s*(?:kva|kwh|kw|days?)\b)"

PERIOD_START_RE = re.compile(rf"\b(?:period\s*start|period\s*from)\b\s*[:\-]?\s*{DATE_TOKEN}", re.IGNORECASE)
PERIOD_END_RE = re.compile(rf"\b(?:period\s*end|period\s*to)\b\s*[:\-]?\s*{DATE_TOKEN}", re.IGNORECASE)
BILL_DATE_RE = re.compile(rf"\b(?:bill\s*date|issue\s*date)\b\s*[:\-]?\s*{DATE_TOKEN}", re.IGNORECASE)
DUE_DATE_RE = re.compile(rf"\b(?:due\s*date|pay\s*by)\b\s*[:\-]?\s*{DATE_TOKEN}", re.IGNORECASE)

UNITS_RE = re.compile(
    r"(?:units\s*consumed|total\s*units|billed\s*units|consumption|units|\bkwh\b)\s*[:\-]?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:kWh|units)?",
    re.IGNORECASE,
)
TOTAL_RE = re.compile(
    rf"\b(?:total\s*payable|total\s*amount\s*due|amount\s*payable|net\s*payable)\b\s*[:\-]?\s*{NUM_TOKEN}",
    re.IGNORECASE,
)

# General "Label: amount" or "Label - amount" pattern (currency prefix and commas optional)
GENERAL_LINE_ITEM_RE = re.compile(
    rf"^([A-Za-z0-9][A-Za-z0-9 &()\/.+\-]{{1,60}}?)(?:\s*:\s*|\s+-\s+){NUM_TOKEN}\s*$",
    re.IGNORECASE,
)
# Split-column table rows merged horizontally (space-separated known or general charge amounts)
SPLIT_COLUMN_ITEM_RE = re.compile(
    rf"^([A-Za-z0-9][A-Za-z0-9 &()\/.+\-]{{1,60}}?)\s+(?:₹|Rs\.?|INR)\s*([0-9][0-9,]*(?:\.[0-9]{{1,2}})?)(?!\s*(?:kva|kwh|kw|days?)\b)\s*$|"
    rf"^([A-Za-z0-9][A-Za-z0-9 &()\/.+\-]{{1,60}}?)\s+([0-9][0-9,]*\.[0-9]{{1,2}})(?!\s*(?:kva|kwh|kw|days?)\b)\s*$",
    re.IGNORECASE,
)
CURRENCY_SPACE_ITEM_RE = re.compile(
    r"^([A-Za-z0-9][A-Za-z0-9 &()\/.+\-]{1,60}?)\s+(?:₹|Rs\.?|INR)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*$",
    re.IGNORECASE,
)

CORE_HEADER_LABEL_RE = re.compile(
    r"^(?:total\s*payable|total\s*amount\s*due|amount\s*payable|net\s*payable|"
    r"period\s*start|period\s*from|period\s*end|period\s*to|bill\s*date|issue\s*date|"
    r"due\s*date|pay\s*by|units\s*consumed|total\s*units|billed\s*units|consumption|units|kwh)$",
    re.IGNORECASE,
)

NON_LINE_ITEM_LABEL_RE = re.compile(
    r"(?:^(?:total|balance)(?:\s*\([^)]*\))?$|^\s*$|(?:\b("
    r"total\s*amount\s*due|total\s*payable|net\s*amount\s*payable|net\s*amount|amount\s*payable|amount\s*due|"
    r"total\s*bill\s*amount|bill\s*amount|grand\s*total|net\s*payable|sub\s*total|subtotal|"
    r"total\s*charges|payable\s*amount|balance\s*due|previous\s*balance|"
    r"units\s*consumed|total\s*units|billed\s*units|consumption|units|kwh|kva|kw|days|"
    r"hsn(?:\s*code)?|tax\s*code|gst|cgst|sgst|igst|"
    r"contract\s*demand|demand|security\s*deposit|deposit|"
    r"last\s*month\s*payment|previous\s*payment|arrears|sanctioned\s*load|connected\s*load|"
    r"reading|meter|consumer|account|"
    r"bill\s*date|due\s*date|period\s*start|period\s*end|pay\s*by|last\s*date|"
    r"reading\s*date|issue\s*date|bill\s*no|bill\s*number|invoice\s*no|receipt\s*no|"
    r"previous\s*reading|current\s*reading|present\s*reading|multiplying\s*factor|"
    r"tariff\s*code|page"
    r")\b))",
    re.IGNORECASE,
)

TARGET_FIELDS = (
    "periodStart",
    "periodEnd",
    "billDate",
    "dueDate",
    "unitsConsumed",
    "totalAmountDue",
    "lineItems",
)


def _parse_date(raw: str) -> Optional[str]:
    """Normalize supported date strings into ISO YYYY-MM-DD within 2000..2100."""
    cleaned = " ".join(raw.strip().split())
    formats = (
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%d-%m-%y",
        "%d/%m/%y",
        "%d %b %Y",
        "%d %B %Y",
        "%d %b %y",
        "%d %B %y",
    )
    for fmt in formats:
        try:
            dt = datetime.strptime(cleaned, fmt).date()
            if 2000 <= dt.year <= 2100:
                return dt.isoformat()
            return None
        except ValueError:
            continue
    return None


def _parse_amount(raw: str) -> Optional[Decimal]:
    """Parse numeric string (with optional commas) to rounded Decimal >= 0."""
    try:
        dec = round_two(to_decimal(raw.replace(",", "").strip(), "extractedAmount"))
        return dec if dec >= Decimal("0.00") else None
    except ValueError:
        return None


def _is_pii_line(text: str) -> bool:
    """Return True if text appears to contain personal identity fields."""
    if PII_KEYWORDS_RE.search(text):
        return True
    if PHONE_RE.search(text):
        return True
    if EMAIL_RE.search(text):
        return True
    return False


def _collect_candidate_lines(blocks: list[dict[str, Any]]) -> list[tuple[str, bool]]:
    """Filter high-confidence non-PII LINE blocks and pair same-row columns.

    Returns (text, is_merged_row) tuples preserving top-to-bottom printed order.
    """
    kept: list[dict[str, Any]] = []
    for idx, block in enumerate(blocks or []):
        if block.get("BlockType") != "LINE":
            continue
        conf = float(block.get("Confidence") or 0.0)
        if conf < CONFIDENCE_THRESHOLD:
            continue
        text = str(block.get("Text") or "").strip()
        if not text or _is_pii_line(text):
            continue
        bbox = (block.get("Geometry") or {}).get("BoundingBox") or {}
        kept.append(
            {
                "idx": idx,
                "text": text,
                "top": float(bbox.get("Top", 0.0)),
                "left": float(bbox.get("Left", 0.0)),
            }
        )

    if not any(entry["top"] > 0.0 or entry["left"] > 0.0 for entry in kept):
        return [(entry["text"], False) for entry in kept]

    sorted_entries = sorted(kept, key=lambda e: (round(e["top"], 3), e["left"], e["idx"]))
    rows: list[list[dict[str, Any]]] = []
    for entry in sorted_entries:
        if rows and abs(entry["top"] - rows[-1][0]["top"]) <= 0.015:
            rows[-1].append(entry)
        else:
            rows.append([entry])

    candidates: list[tuple[str, bool]] = []
    seen_texts: set[str] = set()
    for row in rows:
        row.sort(key=lambda e: (e["left"], e["idx"]))
        if len(row) >= 2:
            merged = " ".join(e["text"] for e in row)
            if not _is_pii_line(merged) and merged not in seen_texts:
                seen_texts.add(merged)
                candidates.append((merged, True))
        for entry in row:
            if entry["text"] not in seen_texts:
                seen_texts.add(entry["text"])
                candidates.append((entry["text"], False))
            elif len(row) == 1:
                candidates.append((entry["text"], False))

    return candidates


def _match_line_item(
    line: str, is_merged_row: bool
) -> tuple[Optional[tuple[str, Decimal]], Optional[str]]:
    """Match a 'Label: amount' (or split-column row) line item or return ignored label."""
    m = GENERAL_LINE_ITEM_RE.match(line)
    if m:
        label = m.group(1).strip()
        raw_amt = m.group(2)
    elif is_merged_row:
        m_split = SPLIT_COLUMN_ITEM_RE.match(line)
        if not m_split:
            return None, None
        label = (m_split.group(1) or m_split.group(3) or "").strip()
        raw_amt = m_split.group(2) or m_split.group(4) or ""
    else:
        m_colon = re.match(r"^([A-Za-z0-9][A-Za-z0-9 &()\/.+\-]{1,60}?)\s*:\s*\S", line)
        m_cur = CURRENCY_SPACE_ITEM_RE.match(line)
        lbl = (m_colon.group(1) if m_colon else (m_cur.group(1) if m_cur else "")).strip()
        if lbl and NON_LINE_ITEM_LABEL_RE.search(lbl) and not CORE_HEADER_LABEL_RE.match(lbl) and not _is_pii_line(lbl):
            return None, lbl
        return None, None

    if not label or _is_pii_line(label):
        return None, None

    if NON_LINE_ITEM_LABEL_RE.search(label):
        if CORE_HEADER_LABEL_RE.match(label):
            return None, None
        return None, label

    amount = _parse_amount(raw_amt)
    if amount is None:
        return None, None
    return (label, amount), None


def extract_bill_fields(textract_response: dict[str, Any]) -> dict[str, Any]:
    """Extract only structured numeric/date bill fields from a Textract response.

    Returns {fields, flaggedFields, ignored, confidenceThreshold}. Any field missing,
    out of range, duplicate-total, or below CONFIDENCE_THRESHOLD is flagged.
    """
    blocks = (textract_response or {}).get("Blocks") or []
    lines = _collect_candidate_lines(blocks)

    period_start: Optional[str] = None
    period_end: Optional[str] = None
    bill_date: Optional[str] = None
    due_date: Optional[str] = None
    units_consumed: Optional[Decimal] = None
    total_amount_due: Optional[Decimal] = None
    duplicate_total_found = False
    line_items: list[dict[str, Any]] = []
    ignored_labels: list[str] = []
    seen_labels: set[str] = set()
    seen_ignored: set[str] = set()

    for line, is_merged_row in lines:
        if period_start is None:
            m_ps = PERIOD_START_RE.search(line)
            if m_ps:
                period_start = _parse_date(m_ps.group(1))

        if period_end is None:
            m_pe = PERIOD_END_RE.search(line)
            if m_pe:
                period_end = _parse_date(m_pe.group(1))

        if bill_date is None:
            m_bd = BILL_DATE_RE.search(line)
            if m_bd:
                bill_date = _parse_date(m_bd.group(1))

        if due_date is None:
            m_dd = DUE_DATE_RE.search(line)
            if m_dd:
                due_date = _parse_date(m_dd.group(1))

        if units_consumed is None:
            m_u = UNITS_RE.search(line)
            if m_u:
                units_consumed = _parse_amount(m_u.group(1))

        m_t = TOTAL_RE.search(line)
        if m_t:
            parsed_total = _parse_amount(m_t.group(1))
            if parsed_total is not None:
                if total_amount_due is None:
                    total_amount_due = parsed_total
                elif not is_merged_row and parsed_total != total_amount_due:
                    duplicate_total_found = True

        matched_li, ignored_lbl = _match_line_item(line, is_merged_row)
        if ignored_lbl and ignored_lbl.lower() not in seen_ignored and not _is_pii_line(ignored_lbl):
            seen_ignored.add(ignored_lbl.lower())
            ignored_labels.append(ignored_lbl)
        if matched_li is not None:
            label, amount = matched_li
            key = label.lower()
            if key not in seen_labels:
                seen_labels.add(key)
                line_items.append({"label": label, "amount": amount})

    fields = {
        "periodStart": period_start,
        "periodEnd": period_end,
        "billDate": bill_date,
        "dueDate": due_date,
        "unitsConsumed": units_consumed,
        "totalAmountDue": total_amount_due,
        "lineItems": line_items,
    }

    flagged_fields: list[str] = []
    for name in TARGET_FIELDS:
        val = fields[name]
        if val is None or (name == "lineItems" and len(val) == 0):
            flagged_fields.append(name)
    if duplicate_total_found and "totalAmountDue" not in flagged_fields:
        flagged_fields.append("totalAmountDue")
        if "multiple total lines" not in seen_ignored:
            ignored_labels.append("multiple total lines")

    largest_charge, largest_msg = find_largest_charge(line_items)

    return {
        "fields": fields,
        "flaggedFields": flagged_fields,
        "ignored": ignored_labels,
        "largestCharge": largest_charge,
        "largestChargeMessage": largest_msg,
        "confidenceThreshold": int(CONFIDENCE_THRESHOLD),
    }


def merge_extracted_pages(page_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministically merge up to 3 extracted bill pages in page order.

    Keeps first non-null value per field; flags and notes 'conflicts between pages'
    when a later page differs. Combines line items in page order, deduplicates
    identical (label, amount) pairs, and flags differing amounts under the same label.
    """
    scalar_fields = (
        "periodStart",
        "periodEnd",
        "billDate",
        "dueDate",
        "unitsConsumed",
        "totalAmountDue",
    )
    merged_fields: dict[str, Any] = {name: None for name in scalar_fields}
    merged_items: list[dict[str, Any]] = []
    seen_items: dict[str, Decimal] = {}
    flagged: list[str] = []
    ignored: list[str] = []
    seen_ignored: set[str] = set()
    has_conflict = False

    def _flag(name: str) -> None:
        if name not in flagged:
            flagged.append(name)

    def _add_ignored(note: str) -> None:
        k = note.strip().lower()
        if k and k not in seen_ignored:
            seen_ignored.add(k)
            ignored.append(note.strip())

    for page in page_results:
        fields = (page or {}).get("fields") or {}
        page_flagged = (page or {}).get("flaggedFields") or []
        for note in (page or {}).get("ignored") or []:
            _add_ignored(str(note))

        for name in scalar_fields:
            val = fields.get(name)
            if val is None:
                continue
            if merged_fields[name] is None:
                merged_fields[name] = val
                if name in page_flagged and name == "totalAmountDue":
                    # Preserve duplicate-total flag within the same page
                    _flag(name)
            elif val != merged_fields[name]:
                _flag(name)
                has_conflict = True

        for item in fields.get("lineItems") or []:
            lbl = str(item.get("label", "")).strip()
            if not lbl:
                continue
            amt = round_two(to_decimal(item.get("amount"), f"lineItem '{lbl}'"))
            key = lbl.lower()
            if key not in seen_items:
                seen_items[key] = amt
                merged_items.append({"label": lbl, "amount": amt})
            elif seen_items[key] != amt:
                _flag("lineItems")
                has_conflict = True

    merged_fields["lineItems"] = merged_items

    for name in scalar_fields:
        if merged_fields[name] is None:
            _flag(name)
    if not merged_items:
        _flag("lineItems")
    if has_conflict:
        _add_ignored("conflicts between pages")

    largest_charge, largest_msg = find_largest_charge(merged_items)

    return {
        "fields": merged_fields,
        "flaggedFields": flagged,
        "ignored": ignored,
        "largestCharge": largest_charge,
        "largestChargeMessage": largest_msg,
        "confidenceThreshold": int(CONFIDENCE_THRESHOLD),
    }
