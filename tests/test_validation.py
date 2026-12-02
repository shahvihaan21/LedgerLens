from datetime import date
from decimal import Decimal
from ledgerlens.models import Transaction
from ledgerlens.parsers.base import ParseIssue
from ledgerlens.services.validation import fingerprint,validate_and_report

def tx(description="Cafe",amount="100",direction="debit"):
 return Transaction(transaction_date=date(2026,1,1),description=description,amount=Decimal(amount),direction=direction,source="CSV")

def test_duplicate_detection_within_and_across_imports():
 one,duplicate=tx(),tx()
 report=validate_and_report([one,duplicate],[])
 assert report["duplicate_records"]==1
 report=validate_and_report([one],[],{fingerprint(one)})
 assert report["duplicates"][0]["kind"]=="previous_import"

def test_validation_report_totals_and_errors():
 report=validate_and_report([tx(),tx("Salary","500","credit")],[ParseIssue("bad row","error","row 4")])
 assert report["valid_records"]==2 and report["invalid_records"]==1
 assert report["debit_total"]=="100" and report["credit_total"]=="500"

def test_statement_reconciliation_reports_difference_without_mutating_records():
 records=[tx()]
 report=validate_and_report(records,[],statement_summary={"printed_debit_total":"125","printed_debit_count":2})
 assert report["statement_reconciliation"]["status"]=="differs_needs_review"
 assert len(records)==1
