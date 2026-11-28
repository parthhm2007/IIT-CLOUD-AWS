# Bijli Bill Explainer — Phase 2 Plan (Amazon Textract OCR)

**Status:** APPROVED FOR LOCAL PHASE 2 BUILD (Do NOT deploy until approved)  
**Project:** Bijli Bill Explainer — Campus to Cloud Hackathon (Techfest IIT Bombay)  
**AWS Account:** `632715759331` | **IAM User:** `gsd-dev` | **Region:** `ap-south-1` | **Stack:** `iit-cloud`  
**Phase 1 Live URL:** `https://d3av9f0maogw79.cloudfront.net` | **API:** `https://6a15gpakhe.execute-api.ap-south-1.amazonaws.com`  
**Bedrock Status:** **BLOCKED** — Bedrock is NOT used anywhere in Phase 2.

---

## 1. Verified OCR Service (`DetectDocumentText`)

Tested `aws textract detect-document-text --region ap-south-1` on the synthetic `SAMPLE` bill PNG (`sample_bill_test.png`) before selecting the API:
- **API:** `DetectDocumentText` (`DetectDocumentTextModelVersion: "1.0"`)
- **Result:** Exited with code `0` and extracted all 8 printed lines including line items (`Energy Charges: 1220.00`, `Fixed Charges: 150.00`) at `97.9%`–`99.9%` confidence.
- **Decision:** Because plain-text `DetectDocumentText` captured all lines and line items without missing anything, Phase 2 uses **`detect_document_text`** rather than `analyze_document` (`TABLES`). To support bills where labels and amounts are aligned in left/right columns on separate `LINE` blocks, the parser also pairs `LINE` blocks sharing the same vertical band (`BoundingBox.Top`).

In Phase 2 Lambda (`boto3`), Textract reads directly from S3 rather than passing raw bytes through Lambda memory:
```python
textract = boto3.client("textract", region_name=os.environ["AWS_REGION"])
response = textract.detect_document_text(
    Document={"S3Object": {"Bucket": upload_bucket, "Name": s3_key}}
)
```

---

## 2. End-to-End Architecture & Data Flow

```
[ Browser / Mobile ]
   1. User selects/photographs bill (JPEG/PNG)
   2. Client resizes image to max 1600px JPEG (<= 5 MB)
   3. POST /upload-url  --> Lambda returns presigned PUT URL + s3Key (uploads/<householdId>/<uuid>.jpg)
   4. PUT <presignedUrl> --> Uploads directly to private UploadBucket
   5. POST /extract     --> Lambda checks daily cap (<= 10/household/day)
                            Calls Textract DetectDocumentText (S3Object)
                            Parses printed fields, discards PII & confidence < 90
                            Returns { fields, flaggedFields }
   6. Review Screen     --> User edits/confirms extracted & flagged fields
                            Shows existing line-item sum mismatch warning
   7. POST /bills       --> Existing Phase 1 deterministic diff + templated explanation
```

**On any failure** (unsupported file, canvas resize error, upload error, daily limit reached, Textract error, or 0 matched fields): the UI shows a non-blocking alert and falls back directly to the Phase 1 **Manual Entry** form without crashing.

---

## 3. Infrastructure Additions (`template.yaml`)

### 3.1 Private Upload S3 Bucket (`UploadBucket`)
- `PublicAccessBlockConfiguration`: all four flags set to `true` (100% private).
- `BucketEncryption`: AES256 server-side encryption.
- `LifecycleConfiguration`: automatic deletion after **1 day** (`ExpirationInDays: 1`, `Status: Enabled`).
- `CorsConfiguration`: allows `PUT` from the CloudFront origin and `*` during dev with `Content-Type` header.

### 3.2 HTTP API Routes (added to existing `HttpApi`)
- `POST /upload-url` → `BillsFunction`
- `POST /extract` → `BillsFunction`

### 3.3 IAM Permissions (Least Privilege — Scoped to `uploads/*`)
Exact IAM actions added to `BillsFunction` beyond Phase 1:
- `textract:DetectDocumentText` on `*` (Textract `DetectDocumentText` does not support resource-level ARN scoping)
- `s3:GetObject` on `!Sub '${UploadBucket.Arn}/uploads/*'` (scoped strictly to the `uploads/` prefix)
- `s3:PutObject` on `!Sub '${UploadBucket.Arn}/uploads/*'` (scoped strictly to the `uploads/` prefix for presigned PUT URLs)
- **No additional DynamoDB permissions or schema changes:** Daily extraction rate limiting reuses existing `dynamodb:GetItem` and `dynamodb:PutItem` on `BillsTable`.
- **No Bedrock permissions, imports, or configuration.**

---

## 4. API Contracts

### 4.1 `POST /upload-url`
- **Request JSON:**
  ```json
  {
    "householdId": "uuid-string",
    "contentType": "image/jpeg",
    "contentLength": 412500
  }
  ```
- **Validation:**
  - `householdId` required (UUID / non-empty safe ID without `/` or `..`).
  - `contentType` must be strictly `"image/jpeg"` or `"image/png"`. Reject PDFs or other types with HTTP `400`.
  - `contentLength` required, integer `1 <= contentLength <= 5242880` (5 MB max).
- **Behavior:**
  - Generates key `uploads/{householdId}/{uuid}.{jpg|png}`.
  - Generates a short-lived presigned `PUT` URL (`ExpiresIn=300`) with `Bucket`, `Key`, `ContentType`, and `ContentLength` bound in the signature.
- **Response (`200`):**
  ```json
  {
    "uploadUrl": "https://...",
    "s3Key": "uploads/uuid/uuid.jpg",
    "expiresIn": 300
  }
  ```

### 4.2 `POST /extract`
- **Request JSON:**
  ```json
  {
    "householdId": "uuid-string",
    "s3Key": "uploads/uuid/uuid.jpg"
  }
  ```
- **Validation & Guards:**
  - Verify `s3Key` starts with `uploads/{householdId}/` and ends with `.jpg`, `.jpeg`, or `.png`.
  - Enforce daily extraction cap (**10 extractions per household per UTC day**). If limit exceeded, return HTTP `429`.
  - Call `textract.detect_document_text(Document={"S3Object": {"Bucket": UPLOAD_BUCKET, "Name": s3_key}})`.
- **Response (`200`):**
  ```json
  {
    "fields": {
      "periodStart": "2026-10-01",
      "periodEnd": "2026-10-31",
      "billDate": null,
      "dueDate": "2026-11-17",
      "unitsConsumed": 245,
      "totalAmountDue": 1830.00,
      "lineItems": [
        {"label": "Energy Charges", "amount": 1220.00},
        {"label": "Fixed Charges", "amount": 150.00}
      ]
    },
    "flaggedFields": ["billDate"],
    "confidenceThreshold": 90,
    "extractionsRemainingToday": 9
  }
  ```
- **Strict Output Constraint:** Returns **only** matched structured fields (`fields`) and `flaggedFields`. **Never** returns unmatched raw OCR lines or full Textract `Blocks` JSON.

---

## 5. Deterministic Parsing, Confidence Filtering & PII Scrubbing (`src/extractor.py`)

### 5.1 Confidence Threshold (`< 90`)
- Any `LINE` block with `Confidence < 90.0` is **discarded** before pattern matching.
- Any field that fails to match or appeared only on a `< 90` confidence line returns `null` (or `[]` for `lineItems`) and is added to `flaggedFields`.

### 5.2 PII Discard Rules (Zero-PII Enforcement)
- Before pattern matching, immediately drop any line containing PII indicators (case-insensitive):
  - `name`, `consumer name`, `customer name`, `a/c holder`, `mr.`, `mrs.`, `ms.`
  - `address`, `addr`, `pin`, `pincode`, `road`, `street`, `flat`, `house no`
  - `consumer no`, `consumer number`, `consumer id`, `ca no`, `ca number`, `account no`, `account number`, `service no`, `sc no`
  - `meter no`, `meter number`, `meter id`, `meter sr`, `serial no`
  - `phone`, `mobile`, `mob`, `tel`, `contact no`, `+91`, or 10-digit phone numbers
- Discarded lines are never stored, never logged, and never returned. Unmatched lines are likewise discarded.

### 5.3 Documented Field Extraction Patterns
Pure deterministic regex patterns applied to high-confidence (`>= 90`), non-PII `LINE` blocks (and geometrically merged same-row `LINE` pairs):
- `periodStart` / `periodEnd`: `Period Start: <DATE>`, `Period End: <DATE>`, or `Bill(ing) Period: <DATE> to|- <DATE>` → ISO `YYYY-MM-DD`.
- `billDate`: `Bill Date: <DATE>` → ISO `YYYY-MM-DD`.
- `dueDate`: `Due Date: <DATE>` or `Pay By: <DATE>` → ISO `YYYY-MM-DD`.
- `unitsConsumed`: `(Units Consumed|Total Units|Billed Units|Consumption): <N> [kWh|Units]` → `decimal.Decimal`.
- `totalAmountDue`: `(Total Amount Due|Total Payable|Net Amount Payable|Amount Payable|Bill Amount): [₹|Rs.|INR] <N>` → `decimal.Decimal`.
- `lineItems`: Known charge labels (`Energy Charges`, `Fixed Charges`, `Fuel Adjustment`, `FAC`, `Electricity Duty`, `Wheeling Charges`, `Taxes`, `Other Charges`, `Surcharge`, `Meter Rent`, `Arrears`) + `[₹|Rs.|INR] <N>` → `[{label, amount}]` (`Decimal`).

---

## 6. Frontend UX (`frontend/`)

- Activate the Photo Upload button on landing (`<input type="file" accept="image/jpeg,image/png">`).
- Client-side `<canvas>` resize to max `1600px` JPEG (`0.85` quality, `<= 5 MB` check).
- `POST /upload-url` → `PUT` to S3 → `POST /extract`.
- Pre-fill Manual Entry form (highlighting `flaggedFields` for user review/editing), then Review screen with existing line-item sum warning (`|sum(lineItems) - total| > ₹1.00`), then `POST /bills` → `GET /bills/{householdId}` → templated multilingual explanation.
- On any failure, show a clear alert and fall back smoothly to manual entry.

---

## 7. Cost Control & Daily Extraction Cap

- **Pricing & Free Tier:** Verify current per-page rates and free-tier limits on the [AWS Textract pricing page](https://aws.amazon.com/textract/pricing/). Do not assume rates from memory.
- **Lambda-Enforced Daily Cap:**
  - Maximum **10 extractions per `householdId` per day** (UTC date `YYYY-MM-DD`).
  - Tracked in `BillsTable` under `PK = householdId`, `SK = RATE_LIMIT#EXTRACT#<YYYY-MM-DD>`, `extractCount` (`1`..`10`), using existing `GetItem` + conditional `PutItem`.
  - `_query_household_bills` scopes its query to ISO dates (`between("0000", "9999")`) so rate-limit items never appear in bill history.

---

## 8. Privacy Documentation
See [docs/PRIVACY.md](file:///D:/IIT%20Cloud/docs/PRIVACY.md) for the photo lifecycle deletion and PII discard policy.
