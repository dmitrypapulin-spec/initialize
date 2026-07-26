# Conversation Data Retention & Handling Policy

*Customer: European utility. Agreed with Wonderful at contract signature.*

## 1. Scope
Applies to all conversation transcripts, metadata and derived analytics produced
by the AI agent across all markets (NL, DE, PL).

## 2. Retention
- Transcripts are retained for **90 days**, then deleted.
- Aggregated analytics (no free text) may be retained for 24 months.

## 3. Special category and financial data
The following **must not be persisted in transcript storage** under any
circumstances:

| Category | Examples |
|---|---|
| Bank account identifiers | IBAN, account number |
| Payment card data | PAN, CVV, expiry |
| National identifiers | BSN (NL), Steuer-ID (DE), PESEL (PL) |
| Date of birth | any format |
| Health information | any |

Where such data is unavoidably present in an inbound message, it must be
**redacted at ingest**, before the transcript is written to storage.

## 4. Contact details
Name, email, phone and postal address may be stored **only** where they are
necessary to the conversation, and only for the 90-day retention window.

## 5. Data residency
All transcript storage and processing must remain within the EU.

## 6. Access
Transcript access is limited to named support and deployment personnel. Access
is logged.

## 7. Reporting
Any suspected breach of section 3 must be reported to the customer's DPO within
**72 hours** of discovery.
