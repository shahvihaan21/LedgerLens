# LedgerLens

**A local-first personal finance statement importer.**

LedgerLens imports supported Paytm and PhonePe PDF statements and transaction CSV files into one consistent, reviewable transaction structure. Milestone 1 focuses on extraction and financial-data validation—not dashboards or automated financial advice.

## Locked product decisions

- Web application for personal use
- Python + Flask backend; HTML, CSS and JavaScript frontend
- Local processing; INR initially
- Paytm PDF, PhonePe PDF and CSV imports
- No AI, cloud processing, bank integrations or external financial-data services
- SQLite is reserved for a later milestone; Milestone 1 keeps duplicate fingerprints in process memory

## Current scope

- Common validated transaction schema
- Paytm and PhonePe PDF table/text extraction
- Flexible CSV header detection and manual column mapping
- Provider detection with explicit unknown/ambiguous errors
- Date and amount normalisation
- Row-level extraction issues rather than silently hiding malformed records
- Duplicate checks within an import and against imports in the current server process
- Minimal import review dashboard using a restrained dark UI; no fabricated metrics or AI features
- Transaction search and category display in the extracted-record table
- Temporary upload files deleted after parsing

## Limitations — review before relying on totals

- OCR is not included. Image-only PDF pages are reported as unavailable.
- PDF layouts vary. Extraction warnings and the original statement must be reviewed.
- Dates without a year are not guessed unless a year can be inferred from statement text.
- CSVs with ambiguous columns or debit/credit semantics require manual mapping or correction.
- Cross-import duplicate fingerprints are held only in memory and reset when the server restarts. Persistent history belongs to a later SQLite milestone.
- The November 2026 Paytm reference statement was not present in the public source repository. No reconciliation result is claimed.
- Provider-specific PDF variations still require anonymised and real-statement verification.

## Synthetic regression statement

`tests/fixtures/paytm_nov_2026_synthetic.csv` contains 70 anonymised, synthetic rows shaped from the owner's November 2026 Paytm statement. Merchant/contact names are replaced with placeholders; original UPI IDs and reference numbers are omitted. It preserves the statement's printed debit/credit counts and totals so the CSV importer can be regression-tested without committing the original PDF or personal identifiers.

Expected fixture results: 57 debits totalling ₹5,413.00 and 13 credits totalling ₹5,410.00. The fixture validates the CSV path only; it does not prove the Paytm PDF parser is accurate.

## Windows setup

1. Install Python 3.11 or newer.
2. Clone this repository.
3. Run `run.bat`, or execute:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

4. Open http://127.0.0.1:5000.

Run tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## API

- `GET /` — import preview
- `GET /api/health` — local service health
- `POST /api/import` — multipart upload with `file`; optional `format=paytm|phonepe|csv`

Maximum upload size is 10 MB. PDF uploads are checked for a PDF signature. Files are stored under a random temporary path and removed after extraction.

## Transaction schema

```json
{
  "transaction_date": "2026-11-30",
  "transaction_time": "23:16:00",
  "description": "Payment to merchant",
  "merchant": "Merchant Name",
  "amount": "20.00",
  "currency": "INR",
  "direction": "debit",
  "classification": "expense",
  "category": "Uncategorised",
  "source": "Paytm",
  "payment_method": "UPI",
  "reference_id": null,
  "notes": null,
  "account": null,
  "source_location": "page 2, row 3"
}
```

A credit is not automatically income. Refunds, transfers and investments are separately classified when the description provides sufficient evidence; otherwise classification remains `unknown`.

## Architecture

```text
LedgerLens/
├── app.py
├── ledgerlens/
│   ├── models.py
│   ├── web.py
│   ├── parsers/
│   │   ├── base.py
│   │   ├── detector.py
│   │   ├── pdf_parser.py
│   │   └── csv_parser.py
│   └── services/validation.py
├── templates/index.html
├── static/css/app.css
├── static/js/app.js
├── tests/
└── requirements.txt
```

## Privacy and security

- No external AI or financial-data APIs.
- Uploads are not retained after extraction.
- Random temporary filenames prevent user-supplied path traversal.
- File size and extension are restricted; PDF signature is checked.
- Raw statement text and transaction snippets are not persisted or logged.
- Databases, statements and private configuration are excluded from Git.

LedgerLens is a local personal tool, not a regulated accounting product. Reconcile imported transactions against the original statement before using totals.
