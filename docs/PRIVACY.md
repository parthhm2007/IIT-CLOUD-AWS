# Bijli Bill Explainer — Privacy Policy & Data Handling

## 1. Zero Personal Data (PII) Pledge
Bijli Bill Explainer is designed to explain electricity bills without collecting personal identity details:
- We **never** ask for, extract, return, or store consumer names, billing/residential addresses, consumer/CA/account numbers, meter numbers, or phone numbers.
- No user accounts or logins are required. Households are identified locally in the browser using an anonymous random UUID stored in `localStorage`.

## 2. Uploaded Bill Photos (Phase 2)
- Uploaded bill photos may contain names and addresses printed on the physical bill.
- Photos are uploaded directly to a private Amazon S3 bucket (`UploadBucket`) with public access blocked and AES-256 encryption enabled.
- Uploaded photos are **automatically deleted after 1 day** by an S3 lifecycle expiration rule (`ExpirationInDays: 1`).
- During extraction, any lines matching personal identifiers (names, addresses, consumer numbers, meter numbers, phone numbers) or unmatched raw text are immediately discarded in memory.
- **Only matched numeric bill fields** (billing period dates, units consumed, printed line-item labels/amounts, total amount due, and due date) are returned for user confirmation and kept when the user saves the bill.
