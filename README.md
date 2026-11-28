# Bijli Bill Explainer

A mobile-first, zero-PII electricity bill analyzer and multilingual explainer built for the **Campus to Cloud Hackathon sponsored by AWS (Techfest IIT Bombay)**.

**Live Application:** https://d3av9f0maogw79.cloudfront.net

---

## What It Is
Indian households often receive electricity bills filled with dense line items, varying billing cycle lengths, and seasonal consumption swings. **Bijli Bill Explainer** lets a household upload a photo of a bill or enter the printed numbers manually, verify them on a review screen, and receive a plain-language breakdown in **English**, **Hindi (हिंदी)**, or **Marathi (मराठी)** explaining what changed from earlier bills.

## Why It Matters
- **Built for Everyday Households:** Explains bill changes in plain English, Hindi, or Marathi using only the figures printed on the bill—never inventing tariff slabs or rules.
- **Deterministic Math:** All consumption deltas, daily unit averages, and line-item comparisons run deterministically in AWS Lambda (`decimal.Decimal` precision).
- **Privacy by Design (Zero PII):** Never asks for, extracts, or stores names, addresses, consumer/CA numbers, meter numbers, or phone numbers. Uploaded photos are stored in a private S3 bucket and automatically deleted after 1 day via an S3 lifecycle rule, and users can erase all household records anytime with **Delete my data**.

---

## Architecture Flow

```text
[ Mobile / Desktop Browser (Vanilla HTML/CSS/JS) ]
         |
         +--> [ CloudFront (HTTPS) ] ---> [ Private S3 Bucket (OAC) ]
         |
         +--> [ API Gateway HTTP API (ap-south-1) ]
                     |
                     +--> POST /sample                  --> Seed 4 monthly SAMPLE bills
                     +--> POST /upload-url              --> Presigned S3 PUT (JPEG/PNG <= 5 MB)
                     +--> PUT  <presigned-url>          --> [ Private Upload S3 Bucket (1-day TTL) ]
                     +--> POST /extract                 --> [ Amazon Textract DetectDocumentText ]
                     +--> POST /bills                   --> [ AWS Lambda (Python 3.13) ] -> [ DynamoDB BillsTable ]
                     +--> GET  /bills/{householdId}     --> Deterministic diff + EN/HI/MR explanation
                     +--> DELETE /household/{id}        --> BatchWriteItem DeleteRequest cleanup
```

---

## Project Structure

- `template.yaml` — AWS SAM infrastructure (HTTP API, Python 3.13 Lambda, DynamoDB `BillsTable` with `ReminderDateIndex` GSI, private frontend S3 + CloudFront OAC, private upload S3 with 1-day lifecycle rule)
- `src/` — Lambda handlers (`app.py`), deterministic math (`diff_engine.py`), multilingual templates (`explainer.py`), Textract parser (`extractor.py`)
- `frontend/` — Static mobile-first web UI (`index.html`, `styles.css`, `app.js`)
- `tests/` — `pytest` unit test suite

---

## Local Setup & Testing

```powershell
# Prepend Python 3.13 if needed on Windows
$env:Path = "C:\Program Files\Python313;C:\Program Files\Python313\Scripts;" + $env:Path

# Run unit tests
py -m pytest -q

# Validate and build SAM application
sam validate --lint
sam build
```

---

## Deployment Steps

```powershell
# 1. Deploy backend, DynamoDB, S3 buckets, and CloudFront
sam deploy --stack-name iit-cloud --region ap-south-1 --resolve-s3 --capabilities CAPABILITY_IAM

# 2. Upload static frontend to the FrontendBucketName stack output
aws s3 sync frontend/ s3://<FrontendBucketName> --region ap-south-1

# 3. Invalidate CloudFront edge cache
aws cloudfront create-invalidation --distribution-id <DistributionId> --paths "/*"
```

See [docs/PRIVACY.md](docs/PRIVACY.md) for photo retention and data handling details.
