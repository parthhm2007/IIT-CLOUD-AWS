"""AWS Lambda handler for Bijli Bill Explainer API.

Routes:
  - POST /bills
  - GET /bills/{householdId}
  - POST /sample
  - POST /upload-url
  - POST /extract
  - DELETE /household/{householdId}

No Bedrock imports or calls. All amounts and units are persisted in
DynamoDB as decimal.Decimal (never float).
"""

import json
import os
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional

try:
    import boto3
    from boto3.dynamodb.conditions import Key
    from botocore.config import Config
    from botocore.exceptions import ClientError
except ImportError:  # pragma: no cover - boto3 is included in AWS Lambda Python 3.13
    boto3 = None
    Key = None
    Config = None

    class ClientError(Exception):  # type: ignore[no-redef]
        """Fallback when botocore is unavailable."""

        def __init__(self, error_response=None, operation_name=""):
            super().__init__(operation_name)
            self.response = error_response or {}

from diff_engine import (
    calculate_billing_days,
    check_bill_sanity,
    compute_bill_diff,
    round_two,
    to_decimal,
)
from explainer import SUPPORTED_LANGUAGES, generate_explanation
from extractor import extract_bill_fields, merge_extracted_pages

ALLOWED_UPLOAD_CONTENT_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
DAILY_EXTRACT_LIMIT = 10
IST = timezone(timedelta(hours=5, minutes=30))
HOUSEHOLD_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RateLimitExceededError(Exception):
    """Raised when a household exceeds the daily Textract extraction cap."""

FORBIDDEN_PII_FIELDS = frozenset(
    {
        "name",
        "consumername",
        "customername",
        "address",
        "billingaddress",
        "consumernumber",
        "consumerid",
        "accountnumber",
        "canumber",
        "meternumber",
        "meterid",
        "phone",
        "phonenumber",
        "mobile",
        "mobilenumber",
    }
)

SAMPLE_UTILITY_NAME = "Bharat Power Distribution Ltd. (Sample)"

SAMPLE_BILLS_TEMPLATE = [
    {
        "billDate": "2026-08-02",
        "periodStart": "2026-07-01",
        "periodEnd": "2026-07-31",
        "billingDays": 31,
        "unitsConsumed": Decimal("180"),
        "totalAmountDue": Decimal("1350.00"),
        "dueDate": "2026-08-17",
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("900.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
            {"label": "Fuel Adjustment", "amount": Decimal("80.00")},
            {"label": "Electricity Duty", "amount": Decimal("90.00")},
            {"label": "Other Charges", "amount": Decimal("130.00")},
        ],
    },
    {
        "billDate": "2026-09-02",
        "periodStart": "2026-08-01",
        "periodEnd": "2026-08-31",
        "billingDays": 31,
        "unitsConsumed": Decimal("260"),
        "totalAmountDue": Decimal("2100.00"),
        "dueDate": "2026-09-17",
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1400.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
            {"label": "Fuel Adjustment", "amount": Decimal("115.00")},
            {"label": "Electricity Duty", "amount": Decimal("140.00")},
            {"label": "Other Charges", "amount": Decimal("295.00")},
        ],
    },
    {
        "billDate": "2026-10-02",
        "periodStart": "2026-09-01",
        "periodEnd": "2026-09-30",
        "billingDays": 30,
        "unitsConsumed": Decimal("220"),
        "totalAmountDue": Decimal("1720.00"),
        "dueDate": "2026-10-17",
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1100.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
            {"label": "Fuel Adjustment", "amount": Decimal("95.00")},
            {"label": "Electricity Duty", "amount": Decimal("110.00")},
            {"label": "Other Charges", "amount": Decimal("265.00")},
        ],
    },
    {
        "billDate": "2026-11-02",
        "periodStart": "2026-10-01",
        "periodEnd": "2026-10-31",
        "billingDays": 31,
        "unitsConsumed": Decimal("245"),
        "totalAmountDue": Decimal("1830.00"),
        "dueDate": "2026-11-17",
        "lineItems": [
            {"label": "Energy Charges", "amount": Decimal("1220.00")},
            {"label": "Fixed Charges", "amount": Decimal("150.00")},
            {"label": "Fuel Adjustment", "amount": Decimal("98.00")},
            {"label": "Electricity Duty", "amount": Decimal("122.00")},
            {"label": "Other Charges", "amount": Decimal("240.00")},
        ],
    },
]

_DYNAMODB_TABLE = None
_S3_CLIENT = None
_TEXTRACT_CLIENT = None


class DecimalEncoder(json.JSONEncoder):
    """JSON encoder converting Decimal objects from DynamoDB into JSON numbers."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            if obj == obj.to_integral_value():
                return int(obj)
            return float(obj)
        return super().default(obj)


def _get_table() -> Any:
    """Return the DynamoDB BillsTable resource."""
    global _DYNAMODB_TABLE
    if _DYNAMODB_TABLE is not None:
        return _DYNAMODB_TABLE
    if boto3 is None:
        raise RuntimeError("boto3 is not installed in this environment")
    table_name = os.environ.get("BILLS_TABLE", "BillsTable")
    dynamodb = boto3.resource("dynamodb")
    _DYNAMODB_TABLE = dynamodb.Table(table_name)
    return _DYNAMODB_TABLE


def _get_s3_client() -> Any:
    """Return the S3 client configured with SigV4 virtual-host addressing."""
    global _S3_CLIENT
    if _S3_CLIENT is not None:
        return _S3_CLIENT
    if boto3 is None:
        raise RuntimeError("boto3 is not installed in this environment")
    region = os.environ.get("AWS_REGION", "ap-south-1")
    cfg = (
        Config(signature_version="s3v4", s3={"addressing_style": "virtual"})
        if Config is not None
        else None
    )
    _S3_CLIENT = boto3.client("s3", region_name=region, config=cfg)
    return _S3_CLIENT


def _get_textract_client() -> Any:
    """Return the Amazon Textract client."""
    global _TEXTRACT_CLIENT
    if _TEXTRACT_CLIENT is not None:
        return _TEXTRACT_CLIENT
    if boto3 is None:
        raise RuntimeError("boto3 is not installed in this environment")
    region = os.environ.get("AWS_REGION", "ap-south-1")
    _TEXTRACT_CLIENT = boto3.client("textract", region_name=region)
    return _TEXTRACT_CLIENT


def _response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    """Build an API Gateway HTTP API v2 JSON response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def _reject_pii(payload: dict[str, Any]) -> None:
    """Reject any payload containing forbidden PII keys."""
    for key in payload:
        if key.lower().strip() in FORBIDDEN_PII_FIELDS:
            raise ValueError(
                f"Privacy guard: field '{key}' is not allowed. Never submit names, addresses, consumer/meter IDs, or phone numbers."
            )


def _validate_iso_date(value: Any, field_name: str) -> str:
    """Ensure value is a strict YYYY-MM-DD valid calendar date string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required as a YYYY-MM-DD date string")
    cleaned = value.strip()
    if not ISO_DATE_RE.match(cleaned):
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date")
    date.fromisoformat(cleaned)
    return cleaned


def _validate_positive_int(value: Any, field_name: str) -> int:
    """Parse an integer > 0 cleanly, rejecting booleans, decimals, and containers."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(f"{field_name} must be a positive whole number")
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError(f"{field_name} must be a positive whole number")
        parsed = int(value)
    elif isinstance(value, str):
        cleaned = value.strip()
        if not re.fullmatch(r"-?\d+", cleaned):
            raise ValueError(f"{field_name} must be a positive whole number")
        parsed = int(cleaned)
    else:
        parsed = value
    if parsed <= 0:
        raise ValueError(f"{field_name} must be greater than 0")
    return parsed


def _check_date_order_warnings(
    period_start: str,
    period_end: str,
    bill_date: str,
    due_date: Optional[str],
    billing_days: int,
    computed_days: Optional[int],
) -> tuple[list[str], list[str]]:
    """Return non-blocking warnings and flagged field names for out-of-order dates."""
    warnings: list[str] = []
    flagged: list[str] = []

    def _flag(name: str) -> None:
        if name not in flagged:
            flagged.append(name)

    ps = date.fromisoformat(period_start)
    pe = date.fromisoformat(period_end)
    bd = date.fromisoformat(bill_date)

    if pe < ps:
        warnings.append("periodEnd is earlier than periodStart.")
        _flag("periodStart")
        _flag("periodEnd")
    if bd < pe:
        warnings.append("billDate is earlier than periodEnd.")
        _flag("billDate")
        _flag("periodEnd")
    if due_date:
        dd = date.fromisoformat(due_date)
        if dd < bd:
            warnings.append("dueDate is earlier than billDate.")
            _flag("dueDate")
            _flag("billDate")
    if computed_days is not None and billing_days != computed_days:
        warnings.append(
            f"billingDays ({billing_days}) does not match period length ({computed_days} days)."
        )
        _flag("billingDays")

    return warnings, flagged


def _parse_line_items(raw_items: Any) -> list[dict[str, Any]]:
    """Parse and validate lineItems [{label, amount}] using Decimal amounts."""
    if raw_items is None:
        return []
    if not isinstance(raw_items, list):
        raise ValueError("lineItems must be a list of {label, amount} objects")
    parsed: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_items):
        if not isinstance(item, dict):
            raise ValueError(f"lineItems[{idx}] must be an object with label and amount")
        label = str(item.get("label", "")).strip()
        if not label:
            raise ValueError(f"lineItems[{idx}].label cannot be empty")
        amount = round_two(to_decimal(item.get("amount"), f"lineItems[{idx}].amount"))
        if amount < Decimal("0.00"):
            raise ValueError(f"lineItems[{idx}].amount cannot be negative")
        parsed.append({"label": label, "amount": amount})
    return parsed


def _query_household_bills(table: Any, household_id: str) -> list[dict[str, Any]]:
    """Query all bills for a household sorted chronologically with creation tie-break."""
    raw_items: list[dict[str, Any]] = []
    query_kwargs: dict[str, Any] = (
        {
            "KeyConditionExpression": Key("householdId").eq(household_id)
            & Key("periodEnd#billId").between("0000", "9999"),
            "ScanIndexForward": True,
        }
        if Key is not None
        else {"householdId": household_id, "ScanIndexForward": True}
    )
    while True:
        resp = table.query(**query_kwargs)
        raw_items.extend(resp.get("Items", []))
        last_key = resp.get("LastEvaluatedKey")
        if not last_key:
            break
        query_kwargs["ExclusiveStartKey"] = last_key

    items = [
        x for x in raw_items
        if not str(x.get("periodEnd#billId", "")).startswith("RATE_LIMIT#")
    ]
    items.sort(
        key=lambda x: (
            str(x.get("periodEnd", "")),
            str(x.get("createdAt", "")),
            str(x.get("billId", "")),
        )
    )
    return items


def _build_timeline_entries(
    bills: list[dict[str, Any]],
    language: str,
) -> list[dict[str, Any]]:
    """Compute sequential diffs and explanations for a sorted list of bills."""
    entries: list[dict[str, Any]] = []
    prev_bill: Optional[dict[str, Any]] = None
    for bill in bills:
        diff = compute_bill_diff(bill, prev_bill)
        explanation = generate_explanation(bill, diff, language)
        entries.append(
            {
                "bill": bill,
                "diff": diff,
                "explanation": explanation,
                "lineItemWarning": diff["lineItemValidation"]["warning"],
            }
        )
        prev_bill = bill
    return entries


def _handle_post_bill(payload: dict[str, Any], table: Any) -> dict[str, Any]:
    """Handle POST /bills: validate, store with Decimal, compute diff & explain."""
    _reject_pii(payload)

    raw_hid = payload.get("householdId")
    household_id = _validate_household_id(raw_hid) if raw_hid is not None else str(uuid.uuid4())

    language = str(payload.get("language", "en")).lower().strip()
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language '{language}'")

    period_start = _validate_iso_date(payload.get("periodStart"), "periodStart")
    period_end = _validate_iso_date(payload.get("periodEnd"), "periodEnd")
    bill_date = (
        _validate_iso_date(payload["billDate"], "billDate")
        if payload.get("billDate")
        else period_end
    )
    due_date = (
        _validate_iso_date(payload["dueDate"], "dueDate")
        if payload.get("dueDate")
        else None
    )

    computed_days: Optional[int]
    if date.fromisoformat(period_end) >= date.fromisoformat(period_start):
        computed_days = calculate_billing_days(period_start, period_end)
    else:
        computed_days = None

    if payload.get("billingDays") is not None:
        billing_days = _validate_positive_int(payload["billingDays"], "billingDays")
    else:
        billing_days = computed_days if computed_days is not None else 0

    date_warnings, flagged_fields = _check_date_order_warnings(
        period_start, period_end, bill_date, due_date, billing_days, computed_days
    )

    units_consumed = round_two(to_decimal(payload.get("unitsConsumed"), "unitsConsumed"))
    if units_consumed < Decimal("0.00"):
        raise ValueError("unitsConsumed cannot be negative")

    total_amount_due = round_two(to_decimal(payload.get("totalAmountDue"), "totalAmountDue"))
    if total_amount_due < Decimal("0.00"):
        raise ValueError("totalAmountDue cannot be negative")

    line_items = _parse_line_items(payload.get("lineItems"))

    existing_bills = _query_household_bills(table, household_id)
    now_dt = datetime.now(timezone.utc)
    if existing_bills:
        max_created = max(str(b.get("createdAt", "")) for b in existing_bills)
        if max_created:
            try:
                max_dt = datetime.fromisoformat(max_created.replace("Z", "+00:00"))
                if now_dt <= max_dt:
                    now_dt = max_dt + timedelta(microseconds=1)
            except ValueError:
                pass
    now_iso = now_dt.isoformat().replace("+00:00", "Z")

    bill_id = str(uuid.uuid4())
    sk = f"{period_end}#{bill_id}"

    item: dict[str, Any] = {
        "householdId": household_id,
        "periodEnd#billId": sk,
        "billId": bill_id,
        "billDate": bill_date,
        "periodStart": period_start,
        "periodEnd": period_end,
        "billingDays": billing_days,
        "unitsConsumed": units_consumed,
        "totalAmountDue": total_amount_due,
        "lineItems": line_items,
        "isSample": False,
        "createdAt": now_iso,
    }
    if due_date:
        item["dueDate"] = due_date

    # Reminder attributes included in schema for Phase 3 (sparse GSI: omitted when unset)
    reminder_date = payload.get("reminderDate")
    reminder_email = payload.get("reminderEmail")
    if reminder_date:
        item["reminderDate"] = _validate_iso_date(reminder_date, "reminderDate")
    if reminder_email:
        if not isinstance(reminder_email, str) or not EMAIL_RE.match(reminder_email.strip()):
            raise ValueError("reminderEmail must be a valid email address")
        item["reminderEmail"] = reminder_email.strip()

    real_existing = [b for b in existing_bills if not b.get("isSample")]
    prev_candidates = [b for b in real_existing if str(b.get("periodEnd", "")) <= period_end]
    prev_bill = prev_candidates[-1] if prev_candidates else None

    sanity = check_bill_sanity(item)
    combined_flagged = list(dict.fromkeys([*flagged_fields, *sanity["flaggedFields"]]))

    table.put_item(Item=item)

    diff = compute_bill_diff(item, prev_bill)
    explanation = generate_explanation(item, diff, language)

    return _response(
        201,
        {
            "householdId": household_id,
            "bill": item,
            "diff": diff,
            "explanation": explanation,
            "lineItemWarning": diff["lineItemValidation"]["warning"],
            "dateWarnings": date_warnings,
            "sanityWarnings": sanity["warnings"],
            "flaggedFields": combined_flagged,
        },
    )


def _handle_get_bills(household_id: str, language: str, table: Any) -> dict[str, Any]:
    """Handle GET /bills/{householdId}."""
    hid = _validate_household_id(household_id)
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language '{language}'")
    bills = _query_household_bills(table, hid)
    real_bills = [b for b in bills if not b.get("isSample")]
    if real_bills:
        bills = real_bills
    entries = _build_timeline_entries(bills, language)
    return _response(
        200,
        {
            "householdId": hid,
            "count": len(entries),
            "bills": entries,
        },
    )


def _handle_post_sample(payload: dict[str, Any], table: Any) -> dict[str, Any]:
    """Handle POST /sample: seed 4 synthetic monthly bills labelled SAMPLE."""
    _reject_pii(payload)
    raw_hid = payload.get("householdId")
    household_id = _validate_household_id(raw_hid) if raw_hid is not None else str(uuid.uuid4())

    language = str(payload.get("language", "en")).lower().strip()
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language '{language}'")

    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    seeded_bills: list[dict[str, Any]] = []

    for tmpl in SAMPLE_BILLS_TEMPLATE:
        bill_id = str(uuid.uuid4())
        period_end = tmpl["periodEnd"]
        item: dict[str, Any] = {
            "householdId": household_id,
            "periodEnd#billId": f"{period_end}#{bill_id}",
            "billId": bill_id,
            "utilityName": SAMPLE_UTILITY_NAME,
            "sampleLabel": "SAMPLE",
            "isSample": True,
            "billDate": tmpl["billDate"],
            "periodStart": tmpl["periodStart"],
            "periodEnd": period_end,
            "billingDays": tmpl["billingDays"],
            "unitsConsumed": tmpl["unitsConsumed"],
            "totalAmountDue": tmpl["totalAmountDue"],
            "dueDate": tmpl["dueDate"],
            "lineItems": [
                {"label": li["label"], "amount": li["amount"]}
                for li in tmpl["lineItems"]
            ],
            "createdAt": now_iso,
        }
        table.put_item(Item=item)
        seeded_bills.append(item)

    entries = _build_timeline_entries(seeded_bills, language)
    return _response(
        201,
        {
            "householdId": household_id,
            "sampleLabel": "SAMPLE",
            "utilityName": SAMPLE_UTILITY_NAME,
            "count": len(entries),
            "bills": entries,
        },
    )


def _validate_household_id(raw_id: Any) -> str:
    """Validate householdId is safe for DynamoDB keys and S3 upload prefixes."""
    hid = str(raw_id or "").strip()
    if not HOUSEHOLD_ID_RE.match(hid):
        raise ValueError("householdId must be 4-64 alphanumeric, dash, or underscore characters")
    return hid


def _enforce_daily_extract_limit(table: Any, household_id: str, count: int = 1) -> int:
    """Enforce DAILY_EXTRACT_LIMIT extractions per household per IST day."""
    today_str = datetime.now(IST).date().isoformat()
    sk = f"RATE_LIMIT#EXTRACT#{today_str}"
    resp = table.get_item(Key={"householdId": household_id, "periodEnd#billId": sk})
    existing = resp.get("Item") or {}
    current_count = int(existing.get("extractCount", 0))
    if current_count + count > DAILY_EXTRACT_LIMIT:
        raise RateLimitExceededError(
            f"Daily extraction limit ({DAILY_EXTRACT_LIMIT}) reached for today. Please enter bill numbers manually."
        )
    new_count = current_count + count
    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    table.put_item(
        Item={
            "householdId": household_id,
            "periodEnd#billId": sk,
            "extractCount": new_count,
            "updatedAt": now_iso,
        }
    )
    return DAILY_EXTRACT_LIMIT - new_count


def _handle_post_upload_url(payload: dict[str, Any], s3_client: Any) -> dict[str, Any]:
    """Handle POST /upload-url: return presigned PUT URL for JPEG/PNG <= 5 MB."""
    _reject_pii(payload)
    household_id = _validate_household_id(payload.get("householdId"))

    content_type = str(payload.get("contentType") or "").lower().strip()
    if content_type not in ALLOWED_UPLOAD_CONTENT_TYPES:
        raise ValueError("Only image/jpeg and image/png uploads are supported")

    raw_len = payload.get("contentLength")
    if isinstance(raw_len, bool) or raw_len is None:
        raise ValueError("contentLength is required in bytes")
    try:
        content_length = int(raw_len)
    except (TypeError, ValueError) as exc:
        raise ValueError("contentLength must be an integer in bytes") from exc

    if content_length <= 0 or content_length > MAX_UPLOAD_BYTES:
        raise ValueError("File size must be between 1 byte and 5 MB (5242880 bytes)")

    bucket = os.environ.get("UPLOAD_BUCKET", "").strip()
    if not bucket:
        raise RuntimeError("UPLOAD_BUCKET is not configured")

    ext = ALLOWED_UPLOAD_CONTENT_TYPES[content_type]
    s3_key = f"uploads/{household_id}/{uuid.uuid4()}.{ext}"
    upload_url = s3_client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": bucket,
            "Key": s3_key,
            "ContentType": content_type,
            "ContentLength": content_length,
        },
        ExpiresIn=300,
    )

    return _response(
        200,
        {
            "uploadUrl": upload_url,
            "s3Key": s3_key,
            "expiresIn": 300,
        },
    )


def _handle_post_extract(
    payload: dict[str, Any],
    table: Any,
    textract_client: Any,
) -> dict[str, Any]:
    """Handle POST /extract: run Textract DetectDocumentText via S3Object (1-3 pages)."""
    _reject_pii(payload)
    household_id = _validate_household_id(payload.get("householdId"))

    raw_keys = payload.get("s3Keys")
    if raw_keys is not None:
        if not isinstance(raw_keys, list) or not (1 <= len(raw_keys) <= 3):
            raise ValueError("Please provide between 1 and 3 bill pages in s3Keys")
        keys = [str(k or "").strip() for k in raw_keys]
    else:
        keys = [str(payload.get("s3Key") or "").strip()]

    expected_prefix = f"uploads/{household_id}/"
    for s3_key in keys:
        if (
            not s3_key.startswith(expected_prefix)
            or ".." in s3_key
            or not s3_key.lower().endswith((".jpg", ".jpeg", ".png"))
        ):
            raise ValueError("Invalid s3Key for this household")

    bucket = os.environ.get("UPLOAD_BUCKET", "").strip()
    if not bucket:
        raise RuntimeError("UPLOAD_BUCKET is not configured")

    remaining = _enforce_daily_extract_limit(table, household_id, count=len(keys))

    client_errors = {
        "InvalidS3ObjectException",
        "InvalidParameterException",
        "UnsupportedDocumentException",
        "ImageTooLargeException",
        "BadDocumentException",
        "NoSuchKey",
        "AccessDeniedException",
    }
    page_results: list[dict[str, Any]] = []
    for s3_key in keys:
        try:
            textract_resp = textract_client.detect_document_text(
                Document={"S3Object": {"Bucket": bucket, "Name": s3_key}}
            )
        except ClientError as exc:
            err_code = (getattr(exc, "response", None) or {}).get("Error", {}).get("Code", "")
            if err_code in client_errors or err_code.startswith(("Invalid", "Unsupported")):
                raise ValueError(
                    f"Unable to process uploaded image ({err_code or 'invalid file'}). "
                    "Please upload a clear JPEG/PNG photo or enter bill numbers manually."
                ) from exc
            raise
        page_results.append(extract_bill_fields(textract_resp))

    parsed = page_results[0] if len(page_results) == 1 else merge_extracted_pages(page_results)
    parsed["extractionsRemainingToday"] = remaining
    return _response(200, parsed)


def _query_all_household_keys(table: Any, household_id: str) -> list[dict[str, str]]:
    """Query every DynamoDB key (bills + RATE_LIMIT#) for a household."""
    keys: list[dict[str, str]] = []
    query_kwargs: dict[str, Any] = (
        {"KeyConditionExpression": Key("householdId").eq(household_id)}
        if Key is not None
        else {"householdId": household_id}
    )
    while True:
        resp = table.query(**query_kwargs)
        for item in resp.get("Items", []):
            keys.append(
                {
                    "householdId": item["householdId"],
                    "periodEnd#billId": item["periodEnd#billId"],
                }
            )
        last_key = resp.get("LastEvaluatedKey")
        if not last_key:
            break
        query_kwargs["ExclusiveStartKey"] = last_key
    return keys


def _batch_delete_keys(table: Any, keys: list[dict[str, str]]) -> int:
    """Delete items in chunks of 25 via batch_write_item DeleteRequest."""
    if not keys:
        return 0
    table_name = getattr(table, "name", None) or os.environ.get("BILLS_TABLE", "BillsTable")
    client = table.meta.client
    deleted = 0
    for idx in range(0, len(keys), 25):
        chunk = keys[idx : idx + 25]
        pending = [{"DeleteRequest": {"Key": key}} for key in chunk]
        attempts = 0
        while pending and attempts < 4:
            resp = client.batch_write_item(RequestItems={table_name: pending})
            unprocessed = (resp.get("UnprocessedItems") or {}).get(table_name) or []
            deleted += len(pending) - len(unprocessed)
            pending = unprocessed
            attempts += 1
        if pending:
            raise RuntimeError("Failed to delete all household items via batch_write_item")
    return deleted


def _handle_delete_household(household_id: str, table: Any) -> dict[str, Any]:
    """Handle DELETE /household/{householdId}: delete all items for household."""
    hid = _validate_household_id(household_id)
    keys = _query_all_household_keys(table, hid)
    deleted_count = _batch_delete_keys(table, keys)
    return _response(
        200,
        {
            "householdId": hid,
            "deletedCount": deleted_count,
        },
    )


def lambda_handler(
    event: dict[str, Any],
    context: Any,
    table: Any = None,
    s3_client: Any = None,
    textract_client: Any = None,
) -> dict[str, Any]:
    """AWS Lambda entrypoint for HTTP API v2 events."""
    http_ctx = (event.get("requestContext") or {}).get("http") or {}
    method = (http_ctx.get("method") or event.get("httpMethod") or "").upper()
    raw_path = http_ctx.get("path") or event.get("rawPath") or event.get("path") or ""

    if method == "OPTIONS":
        return _response(200, {"ok": True})

    try:
        if method == "POST" and raw_path.rstrip("/") == "/upload-url":
            body_raw = event.get("body")
            if not body_raw:
                raise ValueError("Request body is required")
            payload = json.loads(body_raw) if isinstance(body_raw, str) else body_raw
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            s3 = s3_client if s3_client is not None else _get_s3_client()
            return _handle_post_upload_url(payload, s3)

        db_table = table if table is not None else _get_table()

        if method == "POST" and raw_path.rstrip("/") == "/extract":
            body_raw = event.get("body")
            if not body_raw:
                raise ValueError("Request body is required")
            payload = json.loads(body_raw) if isinstance(body_raw, str) else body_raw
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            tx = textract_client if textract_client is not None else _get_textract_client()
            return _handle_post_extract(payload, db_table, tx)

        if method == "POST" and raw_path.rstrip("/") == "/sample":
            body_raw = event.get("body") or "{}"
            payload = json.loads(body_raw) if isinstance(body_raw, str) else body_raw
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            return _handle_post_sample(payload, db_table)

        if method == "POST" and raw_path.rstrip("/") == "/bills":
            body_raw = event.get("body")
            if not body_raw:
                raise ValueError("Request body is required")
            payload = json.loads(body_raw) if isinstance(body_raw, str) else body_raw
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            return _handle_post_bill(payload, db_table)

        if method == "GET" and raw_path.startswith("/bills/"):
            path_params = event.get("pathParameters") or {}
            household_id = str(
                path_params.get("householdId") or raw_path.split("/bills/", 1)[1].strip("/")
            ).strip()
            if not household_id:
                raise ValueError("householdId path parameter is required")
            query_params = event.get("queryStringParameters") or {}
            language = str(query_params.get("lang", "en")).lower().strip()
            return _handle_get_bills(household_id, language, db_table)

        if method == "DELETE" and raw_path.startswith("/household/"):
            path_params = event.get("pathParameters") or {}
            household_id = str(
                path_params.get("householdId") or raw_path.split("/household/", 1)[1].strip("/")
            ).strip()
            return _handle_delete_household(household_id, db_table)

        return _response(404, {"error": f"Route not found: {method} {raw_path}"})

    except RateLimitExceededError as exc:
        return _response(429, {"error": str(exc)})
    except (ValueError, json.JSONDecodeError) as exc:
        return _response(400, {"error": str(exc)})
    except Exception:  # pragma: no cover - defensive guard
        return _response(500, {"error": "Internal server error"})
