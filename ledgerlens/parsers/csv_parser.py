from __future__ import annotations
import csv
import io
from pathlib import Path
from ledgerlens.parsers.base import ParseIssue, ParseResult, make_transaction, parse_money, parse_transaction_date, parse_transaction_time

ALIASES = {
    "date": {"date", "transaction date", "txn date", "datetime", "date & time", "transaction_datetime"},
    "description": {"description", "details", "narration", "transaction details", "merchant", "particulars", "remarks"},
    "amount": {"amount", "transaction amount", "txn amount", "value"},
    "debit": {"debit", "withdrawal", "dr", "debit amount"},
    "credit": {"credit", "deposit", "cr", "credit amount"},
    "direction": {"type", "direction", "transaction type", "dr/cr", "cr/dr"},
    "category": {"category", "tag", "notes & tags"},
    "reference_id": {"reference id", "reference", "transaction id", "upi ref no"},
    "notes": {"notes", "note"},
    "account": {"account", "account name"},
}

class CSVParser:
    def parse(self, path: str | Path, column_mapping: dict | None = None) -> ParseResult:
        result = ParseResult(source="CSV")
        raw = Path(path).read_bytes()
        decoded = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                decoded = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if decoded is None:
            result.issues.append(ParseIssue("CSV encoding is unsupported.", "error"))
            return result
        try:
            dialect = csv.Sniffer().sniff(decoded[:8192], delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(io.StringIO(decoded), dialect=dialect)
        if not reader.fieldnames:
            result.issues.append(ParseIssue("CSV is empty or has no header row.", "error"))
            return result
        headers = {str(h).strip().lower(): h for h in reader.fieldnames if h}
        mapping = {}
        for key, aliases in ALIASES.items():
            requested = (column_mapping or {}).get(key)
            mapping[key] = requested if requested in reader.fieldnames else next((headers[a] for a in aliases if a in headers), None)
        if not mapping["date"] or not mapping["description"] or not (mapping["amount"] or mapping["debit"] or mapping["credit"]):
            result.issues.append(ParseIssue("CSV columns are ambiguous. Required: date, description and amount (or debit/credit). Supply column mapping.", "error"))
            result.issues.append(ParseIssue("Detected columns: " + ", ".join(reader.fieldnames), "info"))
            return result
        for row_no, row in enumerate(reader, 2):
            if not any(str(v or "").strip() for v in row.values()):
                continue
            tx_date = parse_transaction_date(row.get(mapping["date"]))
            description = str(row.get(mapping["description"]) or "").strip()
            debit = parse_money(row.get(mapping["debit"])) if mapping["debit"] else None
            credit = parse_money(row.get(mapping["credit"])) if mapping["credit"] else None
            amount = parse_money(row.get(mapping["amount"])) if mapping["amount"] else None
            direction_text = str(row.get(mapping["direction"]) or "").strip().lower() if mapping["direction"] else ""
            if debit is not None and credit is not None:
                result.issues.append(ParseIssue("Both debit and credit columns contain values; row not imported.", "error", f"row {row_no}"))
                continue
            if debit is not None:
                amount, direction = debit, "debit"
            elif credit is not None:
                amount, direction = credit, "credit"
            elif amount is not None:
                if any(k in direction_text for k in ("credit", "cr", "received")):
                    direction = "credit"
                elif any(k in direction_text for k in ("debit", "dr", "paid")):
                    direction = "debit"
                elif amount < 0:
                    direction = "debit"
                else:
                    result.issues.append(ParseIssue("Direction is ambiguous; row not imported.", "error", f"row {row_no}"))
                    continue
            else:
                result.issues.append(ParseIssue("Amount is missing or invalid.", "error", f"row {row_no}"))
                continue
            if not tx_date:
                result.issues.append(ParseIssue("Date is missing, invalid or has no year.", "error", f"row {row_no}"))
                continue
            if not description:
                result.issues.append(ParseIssue("Description is missing.", "error", f"row {row_no}"))
                continue
            try:
                result.transactions.append(make_transaction(
                    tx_date=tx_date, description=description, amount=amount, direction=direction,
                    source="CSV", location=f"row {row_no}",
                    tx_time=parse_transaction_time(str(row.get(mapping["date"]) or "")),
                    category=str(row.get(mapping["category"]) or "Uncategorised").strip() or "Uncategorised" if mapping["category"] else "Uncategorised",
                    reference_id=str(row.get(mapping["reference_id"]) or "").strip() or None if mapping["reference_id"] else None,
                    notes=str(row.get(mapping["notes"]) or "").strip() or None if mapping["notes"] else None,
                    account=str(row.get(mapping["account"]) or "").strip() or None if mapping["account"] else None,
                ))
            except ValueError as exc:
                result.issues.append(ParseIssue(str(exc), "error", f"row {row_no}"))
        return result
