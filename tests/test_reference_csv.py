from pathlib import Path
from ledgerlens.parsers.csv_parser import CSVParser
from ledgerlens.services.validation import validate_and_report

FIXTURE = Path(__file__).parent / "fixtures" / "paytm_nov_2026_synthetic.csv"

def test_synthetic_november_paytm_csv_matches_statement_summary():
    parsed = CSVParser().parse(FIXTURE)
    report = validate_and_report(parsed.transactions, parsed.issues)
    assert len(parsed.transactions) == 70
    assert not parsed.issues
    assert report["valid_records"] == 70
    assert report["invalid_records"] == 0
    assert report["duplicate_records"] == 0
    assert report["debit_count"] == 57
    assert report["debit_total"] == "5413.00"
    assert report["credit_count"] == 13
    assert report["credit_total"] == "5410.00"

def test_synthetic_csv_preserves_categories_and_safe_references():
    parsed = CSVParser().parse(FIXTURE)
    first = parsed.transactions[0]
    assert first.category == "Bill Payments"
    assert first.reference_id is None
    assert first.source == "CSV"
    assert first.transaction_date.isoformat() == "2026-11-30"
    assert first.transaction_time.strftime("%H:%M") == "23:16"

def test_synthetic_csv_keeps_transfers_out_of_expense_classification():
    parsed = CSVParser().parse(FIXTURE)
    transfers = [tx for tx in parsed.transactions if tx.description.startswith("Money sent to")]
    assert transfers
    assert all(tx.classification == "transfer" for tx in transfers)
