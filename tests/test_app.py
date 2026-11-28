"""Unit tests for Lambda handler routes and DynamoDB Decimal safety in src/app.py."""

import json
from decimal import Decimal
from urllib.parse import urlparse

from botocore.exceptions import ClientError
import app


class _FakeMetaClient:
    def __init__(self, table):
        self._table = table

    def batch_write_item(self, RequestItems):
        for req in RequestItems.get(self._table.name, []):
            del_req = req.get("DeleteRequest")
            if del_req:
                key = del_req["Key"]
                self._table.items = [
                    item
                    for item in self._table.items
                    if not (
                        item["householdId"] == key["householdId"]
                        and item["periodEnd#billId"] == key["periodEnd#billId"]
                    )
                ]
        return {"UnprocessedItems": {}}


class _FakeMeta:
    def __init__(self, table):
        self.client = _FakeMetaClient(table)


class FakeDynamoTable:
    """In-memory mock mimicking boto3 DynamoDB Table (strictly rejects float values)."""

    def __init__(self):
        self.name = "BillsTable"
        self.items = []
        self.meta = _FakeMeta(self)

    @staticmethod
    def _assert_no_floats(obj):
        if isinstance(obj, float):
            raise TypeError("Float types are not supported by DynamoDB. Use Decimal types.")
        if isinstance(obj, dict):
            for val in obj.values():
                FakeDynamoTable._assert_no_floats(val)
        elif isinstance(obj, list):
            for val in obj:
                FakeDynamoTable._assert_no_floats(val)

    def put_item(self, Item):
        self._assert_no_floats(Item)
        for idx, existing in enumerate(self.items):
            if (
                existing["householdId"] == Item["householdId"]
                and existing["periodEnd#billId"] == Item["periodEnd#billId"]
            ):
                self.items[idx] = Item
                return {"ResponseMetadata": {"HTTPStatusCode": 200}}
        self.items.append(Item)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_item(self, Key):
        for item in self.items:
            if (
                item["householdId"] == Key["householdId"]
                and item["periodEnd#billId"] == Key["periodEnd#billId"]
            ):
                return {"Item": item}
        return {}

    @staticmethod
    def _extract_household_id(cond):
        if hasattr(cond, "_values"):
            vals = cond._values
            if len(vals) == 2 and hasattr(vals[0], "name") and vals[0].name == "householdId":
                return vals[1]
            for child in vals:
                found = FakeDynamoTable._extract_household_id(child)
                if found is not None:
                    return found
        return None

    @staticmethod
    def _has_between_filter(cond):
        if getattr(cond, "expression_operator", None) == "BETWEEN":
            return True
        if hasattr(cond, "_values"):
            return any(FakeDynamoTable._has_between_filter(c) for c in cond._values)
        return False

    def query(self, **kwargs):
        # Support both KeyConditionExpression and mock keyword args
        household_id = kwargs.get("householdId")
        cond = kwargs.get("KeyConditionExpression")
        if household_id is None and self.items:
            household_id = self._extract_household_id(cond)
        filter_bills_only = self._has_between_filter(cond)
        matched = [
            item for item in self.items
            if (household_id is None or item["householdId"] == household_id)
            and (
                not filter_bills_only
                or not str(item.get("periodEnd#billId", "")).startswith("RATE_LIMIT#")
            )
        ]
        matched.sort(key=lambda x: x["periodEnd#billId"])
        return {"Items": matched}


def _http_event(method, path, body=None, path_params=None, query_params=None):
    return {
        "requestContext": {"http": {"method": method, "path": path}},
        "rawPath": path,
        "body": json.dumps(body) if body is not None else None,
        "pathParameters": path_params,
        "queryStringParameters": query_params,
    }


def test_post_sample_seeds_four_monthly_bills():
    table = FakeDynamoTable()
    resp = app.lambda_handler(
        _http_event("POST", "/sample", {"language": "en"}),
        None,
        table=table,
    )
    assert resp["statusCode"] == 201
    data = json.loads(resp["body"])
    assert data["count"] == 4
    assert len(data["bills"]) == 4
    assert len(table.items) == 4
    assert data["sampleLabel"] == "SAMPLE"
    assert data["utilityName"] == "Bharat Power Distribution Ltd. (Sample)"

    # Verify stored items use Decimal and have lineItems
    for item in table.items:
        assert isinstance(item["unitsConsumed"], Decimal)
        assert isinstance(item["totalAmountDue"], Decimal)
        assert len(item["lineItems"]) == 5
        for li in item["lineItems"]:
            assert isinstance(li["amount"], Decimal)

    # First bill has no previous, bills 2-4 have diffs
    assert data["bills"][0]["diff"]["hasPrevious"] is False
    assert data["bills"][1]["diff"]["hasPrevious"] is True
    assert data["bills"][1]["diff"]["unitChange"] == 80
    assert data["bills"][3]["bill"]["periodEnd"] == "2026-10-31"


def test_post_bill_with_decimals_and_line_item_warning():
    table = FakeDynamoTable()
    payload = {
        "householdId": "hh-123",
        "periodStart": "2026-09-01",
        "periodEnd": "2026-09-30",
        "unitsConsumed": 215.5,
        "totalAmountDue": 1650.25,
        "dueDate": "2026-10-15",
        "language": "hi",
        "lineItems": [
            {"label": "Energy Charges", "amount": 1200.25},
            {"label": "Fixed Charges", "amount": 150.00},
        ],
    }
    resp = app.lambda_handler(_http_event("POST", "/bills", payload), None, table=table)
    assert resp["statusCode"] == 201
    data = json.loads(resp["body"])
    assert data["lineItemWarning"] is True
    assert data["explanation"]["language"] == "hi"
    assert isinstance(table.items[0]["unitsConsumed"], Decimal)
    assert isinstance(table.items[0]["totalAmountDue"], Decimal)
    assert "reminderDate" not in table.items[0]


def test_post_bill_with_reminder_attributes_and_get_bills():
    table = FakeDynamoTable()
    payload1 = {
        "householdId": "hh-456",
        "periodStart": "2026-09-01",
        "periodEnd": "2026-09-30",
        "unitsConsumed": 180,
        "totalAmountDue": 1350,
        "dueDate": "2026-10-15",
        "reminderDate": "2026-10-12",
        "reminderEmail": "test@example.com",
        "lineItems": [{"label": "Energy Charges", "amount": 1350}],
    }
    r1 = app.lambda_handler(_http_event("POST", "/bills", payload1), None, table=table)
    assert r1["statusCode"] == 201
    assert table.items[0]["reminderDate"] == "2026-10-12"
    assert table.items[0]["reminderEmail"] == "test@example.com"

    r_get = app.lambda_handler(
        _http_event(
            "GET",
            "/bills/hh-456",
            path_params={"householdId": "hh-456"},
            query_params={"lang": "mr"},
        ),
        None,
        table=table,
    )
    assert r_get["statusCode"] == 200
    get_data = json.loads(r_get["body"])
    assert get_data["count"] == 1
    assert get_data["bills"][0]["explanation"]["language"] == "mr"


def test_post_bill_rejects_pii():
    table = FakeDynamoTable()
    for pii_key in ("consumerName", "address", "consumerNumber", "meterNumber", "phone"):
        payload = {
            "householdId": "hh-pii",
            "periodStart": "2026-09-01",
            "periodEnd": "2026-09-30",
            "unitsConsumed": 100,
            "totalAmountDue": 800,
            pii_key: "secret",
        }
        resp = app.lambda_handler(_http_event("POST", "/bills", payload), None, table=table)
        assert resp["statusCode"] == 400
        assert "Privacy guard" in json.loads(resp["body"])["error"]
    assert len(table.items) == 0


def test_options_and_not_found():
    table = FakeDynamoTable()
    opt = app.lambda_handler(_http_event("OPTIONS", "/bills"), None, table=table)
    assert opt["statusCode"] == 200

    nf = app.lambda_handler(_http_event("GET", "/unknown"), None, table=table)
    assert nf["statusCode"] == 404


class FakeS3Client:
    def __init__(self):
        self.calls = []

    def generate_presigned_url(self, ClientMethod, Params, ExpiresIn):
        self.calls.append((ClientMethod, Params, ExpiresIn))
        return f"https://upload.example.com/{Params['Key']}?expires={ExpiresIn}"


class FakeTextractClient:
    def __init__(self, blocks=None):
        self.calls = []
        self.blocks = blocks or []

    def detect_document_text(self, Document):
        self.calls.append(Document)
        return {"Blocks": self.blocks}


def test_post_upload_url_validation_and_presign(monkeypatch):
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    s3 = FakeS3Client()

    ok_resp = app.lambda_handler(
        _http_event(
            "POST",
            "/upload-url",
            {"householdId": "hh-1234", "contentType": "image/jpeg", "contentLength": 102400},
        ),
        None,
        s3_client=s3,
    )
    assert ok_resp["statusCode"] == 200
    data = json.loads(ok_resp["body"])
    assert data["s3Key"].startswith("uploads/hh-1234/")
    assert data["s3Key"].endswith(".jpg")
    assert data["expiresIn"] == 300
    assert s3.calls[0][1]["ContentLength"] == 102400

    # Reject PDF upload
    bad_type = app.lambda_handler(
        _http_event(
            "POST",
            "/upload-url",
            {"householdId": "hh-1234", "contentType": "application/pdf", "contentLength": 1024},
        ),
        None,
        s3_client=s3,
    )
    assert bad_type["statusCode"] == 400

    # Reject > 5 MB
    too_big = app.lambda_handler(
        _http_event(
            "POST",
            "/upload-url",
            {"householdId": "hh-1234", "contentType": "image/png", "contentLength": 5 * 1024 * 1024 + 1},
        ),
        None,
        s3_client=s3,
    )
    assert too_big["statusCode"] == 400


def test_post_extract_and_daily_cap_and_bill_history_isolation(monkeypatch):
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    table = FakeDynamoTable()
    tx = FakeTextractClient(
        blocks=[
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Period Start: 2026-10-01"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Period End: 2026-10-31"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Units Consumed: 245"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Total Amount Due: 1830.00"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Consumer Name: Secret Person"},
        ]
    )

    # Cross-household key must be rejected
    bad_key = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": "hh-9999", "s3Key": "uploads/other/a.jpg"}),
        None,
        table=table,
        textract_client=tx,
    )
    assert bad_key["statusCode"] == 400

    # 10 extractions succeed, 11th hits 429
    for i in range(10):
        res = app.lambda_handler(
            _http_event("POST", "/extract", {"householdId": "hh-9999", "s3Key": "uploads/hh-9999/bill.jpg"}),
            None,
            table=table,
            textract_client=tx,
        )
        assert res["statusCode"] == 200
        body = json.loads(res["body"])
        assert body["extractionsRemainingToday"] == 9 - i
        assert body["fields"]["unitsConsumed"] == 245
        assert "Secret Person" not in res["body"]

    capped = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": "hh-9999", "s3Key": "uploads/hh-9999/bill.jpg"}),
        None,
        table=table,
        textract_client=tx,
    )
    assert capped["statusCode"] == 429

    # Rate limit item must NOT leak into GET /bills/{householdId}
    hist = app.lambda_handler(
        _http_event("GET", "/bills/hh-9999", path_params={"householdId": "hh-9999"}),
        None,
        table=table,
    )
    assert hist["statusCode"] == 200
    assert json.loads(hist["body"])["count"] == 0


def test_get_s3_client_presigned_put_uses_regional_host(monkeypatch):
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testaccesskey")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testsecretkey")
    monkeypatch.delenv("AWS_SESSION_TOKEN", raising=False)
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    monkeypatch.setattr(app, "_S3_CLIENT", None)

    resp = app.lambda_handler(
        _http_event(
            "POST",
            "/upload-url",
            {"householdId": "hh-1234", "contentType": "image/jpeg", "contentLength": 4096},
        ),
        None,
    )
    assert resp["statusCode"] == 200
    upload_url = json.loads(resp["body"])["uploadUrl"]
    host = urlparse(upload_url).hostname
    assert host == "test-upload-bucket.s3.ap-south-1.amazonaws.com"
    assert host != "test-upload-bucket.s3.amazonaws.com"


def test_delete_household_removes_bills_and_rate_limits(monkeypatch):
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    table = FakeDynamoTable()
    tx = FakeTextractClient(blocks=[])
    hh = "hh-delete-01"

    sample_resp = app.lambda_handler(
        _http_event("POST", "/sample", {"householdId": hh, "language": "en"}),
        None,
        table=table,
    )
    assert sample_resp["statusCode"] == 201

    extract_resp = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": hh, "s3Key": f"uploads/{hh}/b.jpg"}),
        None,
        table=table,
        textract_client=tx,
    )
    assert extract_resp["statusCode"] == 200
    assert len(table.items) == 5  # 4 sample bills + 1 RATE_LIMIT item

    del_resp = app.lambda_handler(
        _http_event(
            "DELETE",
            f"/household/{hh}",
            path_params={"householdId": hh},
        ),
        None,
        table=table,
    )
    assert del_resp["statusCode"] == 200
    del_data = json.loads(del_resp["body"])
    assert del_data["householdId"] == hh
    assert del_data["deletedCount"] == 5
    assert len(table.items) == 0

    hist = app.lambda_handler(
        _http_event("GET", f"/bills/{hh}", path_params={"householdId": hh}),
        None,
        table=table,
    )
    assert hist["statusCode"] == 200
    assert json.loads(hist["body"])["count"] == 0


def test_post_bill_warns_and_flags_out_of_order_dates_without_blocking():
    table = FakeDynamoTable()
    payload = {
        "householdId": "hh-dates-01",
        "periodStart": "2026-10-01",
        "periodEnd": "2026-10-31",
        "billDate": "2026-10-25",   # billDate before periodEnd
        "dueDate": "2026-10-20",    # dueDate before billDate
        "billingDays": 28,          # differs from 31
        "unitsConsumed": 200,
        "totalAmountDue": 1500,
    }
    resp = app.lambda_handler(_http_event("POST", "/bills", payload), None, table=table)
    assert resp["statusCode"] == 201
    data = json.loads(resp["body"])
    assert len(table.items) == 1
    assert len(data["dateWarnings"]) >= 3
    assert set(["billDate", "periodEnd", "dueDate", "billingDays"]).issubset(
        set(data["flaggedFields"])
    )

    # periodStart after periodEnd should also warn and save cleanly (billingDays=0 -> no daily rate div/0)
    payload_rev = {
        "householdId": "hh-dates-02",
        "periodStart": "2026-10-31",
        "periodEnd": "2026-10-01",
        "unitsConsumed": 100,
        "totalAmountDue": 700,
    }
    resp_rev = app.lambda_handler(_http_event("POST", "/bills", payload_rev), None, table=table)
    assert resp_rev["statusCode"] == 201
    data_rev = json.loads(resp_rev["body"])
    assert len(data_rev["dateWarnings"]) >= 1
    assert set(["periodStart", "periodEnd"]).issubset(set(data_rev["flaggedFields"]))
    assert data_rev["diff"]["currentUnitsPerDay"] is None


def test_post_bill_rejects_impossible_and_non_date_strings_with_400():
    table = FakeDynamoTable()
    for bad_date in ("2026-02-31", "not-a-date", "20261001", "2026-W40-1"):
        payload = {
            "householdId": "hh-bad-date",
            "periodStart": bad_date,
            "periodEnd": "2026-10-31",
            "unitsConsumed": 100,
            "totalAmountDue": 500,
        }
        resp = app.lambda_handler(_http_event("POST", "/bills", payload), None, table=table)
        assert resp["statusCode"] == 400


def test_post_bill_rejects_invalid_billing_days_types_with_400():
    table = FakeDynamoTable()
    for bad_days in ([1], {"days": 30}, True, "thirty", 30.5, 0, -3):
        payload = {
            "householdId": "hh-bad-days",
            "periodStart": "2026-10-01",
            "periodEnd": "2026-10-31",
            "billingDays": bad_days,
            "unitsConsumed": 100,
            "totalAmountDue": 500,
        }
        resp = app.lambda_handler(_http_event("POST", "/bills", payload), None, table=table)
        assert resp["statusCode"] == 400
        assert "billingDays" in json.loads(resp["body"])["error"]


def test_post_extract_textract_client_error_returns_400(monkeypatch):
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    table = FakeDynamoTable()

    class FailingTextractClient:
        def detect_document_text(self, Document):
            raise ClientError(
                {"Error": {"Code": "InvalidS3ObjectException", "Message": "Unable to get object metadata from S3"}},
                "DetectDocumentText",
            )

    resp = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": "hh-txerr", "s3Key": "uploads/hh-txerr/missing.jpg"}),
        None,
        table=table,
        textract_client=FailingTextractClient(),
    )
    assert resp["statusCode"] == 400
    assert "error" in json.loads(resp["body"])


def test_household_id_and_reminder_email_validated_across_routes():
    table = FakeDynamoTable()
    bad_post = app.lambda_handler(
        _http_event(
            "POST",
            "/bills",
            {
                "householdId": "../bad",
                "periodStart": "2026-10-01",
                "periodEnd": "2026-10-31",
                "unitsConsumed": 100,
                "totalAmountDue": 500,
            },
        ),
        None,
        table=table,
    )
    assert bad_post["statusCode"] == 400

    bad_get = app.lambda_handler(
        _http_event("GET", "/bills/../bad", path_params={"householdId": "../bad"}),
        None,
        table=table,
    )
    assert bad_get["statusCode"] == 400

    bad_sample = app.lambda_handler(
        _http_event("POST", "/sample", {"householdId": "../bad", "language": "en"}),
        None,
        table=table,
    )
    assert bad_sample["statusCode"] == 400

    bad_email = app.lambda_handler(
        _http_event(
            "POST",
            "/bills",
            {
                "householdId": "hh-email-1",
                "periodStart": "2026-10-01",
                "periodEnd": "2026-10-31",
                "unitsConsumed": 100,
                "totalAmountDue": 500,
                "reminderEmail": "not-an-email",
            },
        ),
        None,
        table=table,
    )
    assert bad_email["statusCode"] == 400


def test_same_period_end_bills_preserve_creation_order(monkeypatch):
    table = FakeDynamoTable()
    # Force reverse UUID order: bill 1 gets "zzzz..." and bill 2 gets "0000..."
    uuids = iter(["zzzzzzzz-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000002"])
    monkeypatch.setattr(app.uuid, "uuid4", lambda: next(uuids))

    p1 = {
        "householdId": "hh-order-1",
        "periodStart": "2026-10-01",
        "periodEnd": "2026-10-31",
        "unitsConsumed": 100,
        "totalAmountDue": 1000,
    }
    p2 = {
        "householdId": "hh-order-1",
        "periodStart": "2026-10-01",
        "periodEnd": "2026-10-31",
        "unitsConsumed": 150,
        "totalAmountDue": 1500,
    }
    r1 = app.lambda_handler(_http_event("POST", "/bills", p1), None, table=table)
    r2 = app.lambda_handler(_http_event("POST", "/bills", p2), None, table=table)
    assert r1["statusCode"] == 201
    assert r2["statusCode"] == 201
    assert json.loads(r2["body"])["diff"]["previousTotal"] == 1000

    r_get = app.lambda_handler(
        _http_event("GET", "/bills/hh-order-1", path_params={"householdId": "hh-order-1"}),
        None,
        table=table,
    )
    bills = json.loads(r_get["body"])["bills"]
    assert [b["bill"]["totalAmountDue"] for b in bills] == [1000, 1500]


def test_get_bills_paginates_last_evaluated_key():
    class PaginatedTable:
        def __init__(self):
            self.calls = 0

        def query(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return {
                    "Items": [
                        {
                            "householdId": "hh-page",
                            "periodEnd#billId": "2026-09-30#b1",
                            "billId": "b1",
                            "periodStart": "2026-09-01",
                            "periodEnd": "2026-09-30",
                            "billingDays": 30,
                            "unitsConsumed": Decimal("180"),
                            "totalAmountDue": Decimal("1350.00"),
                            "lineItems": [],
                            "createdAt": "2026-09-30T10:00:00Z",
                        }
                    ],
                    "LastEvaluatedKey": {"householdId": "hh-page", "periodEnd#billId": "2026-09-30#b1"},
                }
            return {
                "Items": [
                    {
                        "householdId": "hh-page",
                        "periodEnd#billId": "2026-10-31#b2",
                        "billId": "b2",
                        "periodStart": "2026-10-01",
                        "periodEnd": "2026-10-31",
                        "billingDays": 31,
                        "unitsConsumed": Decimal("240"),
                        "totalAmountDue": Decimal("1800.00"),
                        "lineItems": [],
                        "createdAt": "2026-10-31T10:00:00Z",
                    }
                ]
            }

    pt = PaginatedTable()
    resp = app.lambda_handler(
        _http_event("GET", "/bills/hh-page", path_params={"householdId": "hh-page"}),
        None,
        table=pt,
    )
    assert resp["statusCode"] == 200
    assert json.loads(resp["body"])["count"] == 2
    assert pt.calls == 2


def test_post_bill_returns_non_blocking_sanity_warnings_and_flags():
    table = FakeDynamoTable()
    payload = {
        "householdId": "hh-sanity-1",
        "periodStart": "2014-01-01",
        "periodEnd": "2014-03-15",   # 74 days (> 62)
        "billDate": "2014-03-20",    # < 2015
        "unitsConsumed": 10,
        "totalAmountDue": 1500,      # > 100 * 10
    }
    resp = app.lambda_handler(_http_event("POST", "/bills", payload), None, table=table)
    assert resp["statusCode"] == 201
    data = json.loads(resp["body"])
    assert len(table.items) == 1
    assert "This billing period looks unusual. Please check the dates." in data["sanityWarnings"]
    assert "This date looks unusual. Please check it." in data["sanityWarnings"]
    assert "This total looks high for the units used. Please check it." in data["sanityWarnings"]
    assert set(["periodStart", "periodEnd", "billDate", "totalAmountDue", "unitsConsumed"]).issubset(
        set(data["flaggedFields"])
    )


def test_post_bill_never_compares_real_bill_against_sample_bills():
    table = FakeDynamoTable()
    hh = "hh-mixed-sample"
    app.lambda_handler(_http_event("POST", "/sample", {"householdId": hh, "language": "en"}), None, table=table)

    real_payload = {
        "householdId": hh,
        "periodStart": "2026-11-01",
        "periodEnd": "2026-11-30",
        "unitsConsumed": 123,
        "totalAmountDue": 999,
    }
    resp = app.lambda_handler(_http_event("POST", "/bills", real_payload), None, table=table)
    assert resp["statusCode"] == 201
    data = json.loads(resp["body"])
    assert data["diff"]["hasPrevious"] is False
    assert data["diff"]["previousTotal"] is None
    assert "This is your first saved bill. Add last month's bill to see what changed." in data["explanation"]["summary"]
    for sample_amt in ("1,350", "2,100", "1,720", "1,830"):
        assert sample_amt not in data["explanation"]["summary"]


def test_post_extract_all_confident_returns_empty_flagged_and_no_photo_returned(monkeypatch):
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    table = FakeDynamoTable()
    tx = FakeTextractClient(
        blocks=[
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Period Start: 2026-10-01"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Period End: 2026-10-31"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Bill Date: 2026-11-02"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Due Date: 2026-11-17"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Units Consumed: 245 kWh"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Energy Charges: 1830.00"},
            {"BlockType": "LINE", "Confidence": 98.0, "Text": "Total Payable: 1830.00"},
        ]
    )
    resp = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": "hh-clean-tx", "s3Key": "uploads/hh-clean-tx/b.png"}),
        None,
        table=table,
        textract_client=tx,
    )
    assert resp["statusCode"] == 200
    data = json.loads(resp["body"])
    assert data["flaggedFields"] == []
    assert "s3Key" not in data
    assert "photo" not in resp["body"].lower()


def test_post_extract_multipage_merges_and_counts_each_page_against_daily_cap(monkeypatch):
    monkeypatch.setenv("UPLOAD_BUCKET", "test-upload-bucket")
    table = FakeDynamoTable()
    hh = "hh-multi-01"

    class MultiPageTextract:
        def __init__(self):
            self.calls = []

        def detect_document_text(self, Document):
            key = Document["S3Object"]["Name"]
            self.calls.append(key)
            if key.endswith("p1.png"):
                return {
                    "Blocks": [
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Period Start: 2026-10-01"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Period End: 2026-10-31"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Bill Date: 2026-11-02"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Due Date: 2026-11-17"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Units Consumed: 245"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Total Payable: 1830.00"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Energy Charges: 1220.00"},
                    ]
                }
            if key.endswith("p2.png"):
                return {
                    "Blocks": [
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Fixed Charges: 150.00"},
                        {"BlockType": "LINE", "Confidence": 99.0, "Text": "Fuel Adjustment: 98.00"},
                    ]
                }
            return {
                "Blocks": [
                    {"BlockType": "LINE", "Confidence": 99.0, "Text": "Electricity Duty: 122.00"},
                    {"BlockType": "LINE", "Confidence": 99.0, "Text": "Other Charges: 240.00"},
                ]
            }

    tx = MultiPageTextract()
    resp = app.lambda_handler(
        _http_event(
            "POST",
            "/extract",
            {
                "householdId": hh,
                "s3Keys": [
                    f"uploads/{hh}/p1.png",
                    f"uploads/{hh}/p2.png",
                    f"uploads/{hh}/p3.png",
                ],
            },
        ),
        None,
        table=table,
        textract_client=tx,
    )
    assert resp["statusCode"] == 200
    data = json.loads(resp["body"])
    assert len(tx.calls) == 3
    assert data["extractionsRemainingToday"] == 7
    assert data["flaggedFields"] == []
    assert len(data["fields"]["lineItems"]) == 5
    assert data["largestCharge"] == {"label": "Energy Charges", "amount": 1220}

    # Reject > 3 pages
    too_many = app.lambda_handler(
        _http_event(
            "POST",
            "/extract",
            {"householdId": hh, "s3Keys": [f"uploads/{hh}/p{i}.png" for i in range(4)]},
        ),
        None,
        table=table,
        textract_client=tx,
    )
    assert too_many["statusCode"] == 400

    # Remaining is 7: 3 + 3 = 6 uses total 9 -> remaining 1; another 2-page call hits 429
    r2 = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": hh, "s3Keys": [f"uploads/{hh}/p1.png", f"uploads/{hh}/p2.png", f"uploads/{hh}/p3.png"]}),
        None, table=table, textract_client=tx,
    )
    assert r2["statusCode"] == 200
    r3 = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": hh, "s3Keys": [f"uploads/{hh}/p1.png", f"uploads/{hh}/p2.png", f"uploads/{hh}/p3.png"]}),
        None, table=table, textract_client=tx,
    )
    assert r3["statusCode"] == 200
    assert json.loads(r3["body"])["extractionsRemainingToday"] == 1

    over_cap = app.lambda_handler(
        _http_event("POST", "/extract", {"householdId": hh, "s3Keys": [f"uploads/{hh}/p1.png", f"uploads/{hh}/p2.png"]}),
        None, table=table, textract_client=tx,
    )
    assert over_cap["statusCode"] == 429
