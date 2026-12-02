from datetime import date
from decimal import Decimal
from ledgerlens.parsers.base import parse_money,parse_transaction_date,classify
from ledgerlens.parsers.csv_parser import CSVParser
from ledgerlens.parsers.pdf_parser import PaytmParser,PhonePeParser
from ledgerlens.parsers.detector import detect_format,UnsupportedStatementError

def test_money_parsing_indian_formats():
 assert parse_money("₹1,250.50")==Decimal("1250.50")
 assert parse_money("(Rs. 250.00)")==Decimal("-250.00")
 assert parse_money("not money") is None

def test_date_requires_reliable_year():
 assert parse_transaction_date("14 Jul") is None
 assert parse_transaction_date("14/07") is None
 assert parse_transaction_date("14 Jul",2025)==date(2025,7,14)
 assert parse_transaction_date("14 Jul 25")==date(2025,7,14)
 assert parse_transaction_date("2025-07-14")==date(2025,7,14)

def test_credit_is_not_automatically_income():
 assert classify("Received from friend","credit")=="unknown"
 assert classify("Salary credited","credit")=="income"
 assert classify("Refund from merchant","credit")=="refund"
 assert classify("Own account transfer","debit")=="transfer"
 assert classify("SIP investment","debit")=="investment"

def test_csv_import_common_schema(csv_file):
 result=CSVParser().parse(csv_file)
 assert len(result.transactions)==2
 first,second=result.transactions
 assert first.source=="CSV" and first.direction=="debit"
 assert first.amount==Decimal("125.50")
 assert first.transaction_date==date(2026,11,1)
 assert second.classification=="income"

def test_csv_reports_malformed_rows(tmp_path):
 path=tmp_path/"bad.csv"
 path.write_text("""Date,Description,Amount,Type
2026-01-01,,bad,Debit
""",encoding="utf-8")
 result=CSVParser().parse(path)
 assert not result.transactions and result.issues

def test_csv_manual_column_mapping(tmp_path):
 path=tmp_path/"custom.csv"
 path.write_text("""posted,details,value,side
2026-01-01,Merchant payment,55,Debit
""",encoding="utf-8")
 result=CSVParser().parse(path,{"date":"posted","description":"details","amount":"value","direction":"side"})
 assert len(result.transactions)==1 and result.transactions[0].amount==Decimal("55")

def test_paytm_table_parser_normalises_rows():
 rows,issues=PaytmParser()._parse_table([["Date & Time","Details","Type","Amount"],["14 Jul 2025 10:30 AM","Paid to Sample Cafe","Debit","₹125.50"]],2025,1)
 assert not issues and len(rows)==1
 assert rows[0].source=="Paytm" and rows[0].direction=="debit"
 assert rows[0].transaction_date==date(2025,7,14)

def test_phonepe_table_parser_normalises_rows():
 rows,issues=PhonePeParser()._parse_table([["Date","Transaction Details","Type","Amount"],["2025-07-14","Received from Sample","Credit","500"]],2025,2)
 assert not issues and len(rows)==1
 assert rows[0].source=="PhonePe" and rows[0].direction=="credit"

def test_pdf_parser_reports_bad_rows():
 rows,issues=PaytmParser()._parse_table([["Date","Details","Type","Amount"],["14 Jul 2025","","Debit",""]],2025,3)
 assert not rows and len(issues)==1

def test_paytm_printed_summary_detection():
 summary=PaytmParser()._extract_summary("""Total money paid ₹5,413
Total money received ₹5,410
Payments 57
Receipts 13
""")
 assert summary["printed_debit_total"]=="5413"
 assert summary["printed_credit_total"]=="5410"
 assert summary["printed_debit_count"]==57

def test_csv_detection():
 assert detect_format("statement.csv")=="csv"

def test_unknown_manual_format_is_rejected():
 try:detect_format("statement.pdf","unknown")
 except UnsupportedStatementError:assert True
 else:assert False

def test_csv_rejects_rows_with_both_debit_and_credit(tmp_path):
 path=tmp_path/"conflict.csv"
 path.write_text("""Date,Description,Debit,Credit
2026-01-01,Conflicting row,100,50
""",encoding="utf-8")
 result=CSVParser().parse(path)
 assert not result.transactions
 assert "Both debit and credit" in result.issues[0].message

def test_pdf_rejects_rows_with_both_debit_and_credit():
 rows,issues=PaytmParser()._parse_table([["Date","Details","Debit","Credit"],["2025-07-14","Conflicting row","100","50"]],2025,1)
 assert not rows
 assert "Both debit and credit" in issues[0].message
