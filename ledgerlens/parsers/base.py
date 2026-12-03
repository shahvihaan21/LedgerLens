from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any
from dateutil import parser as date_parser
from ledgerlens.models import Transaction

DATE_RE = re.compile(r"(?<!\d)(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*(?:[ ,/'-]+\d{2,4})?)(?!\d)", re.I)
AMOUNT_RE = re.compile(r"(?:₹|INR\s*|Rs\.?\s*)([+-]?\s*\d[\d,]*(?:\.\d{1,2})?)", re.I)
TIME_RE = re.compile(r"\b(\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?)\b", re.I)

@dataclass
class ParseIssue:
    message: str
    severity: str = "warning"
    location: str | None = None

@dataclass
class ParseResult:
    source: str
    transactions: list[Transaction] = field(default_factory=list)
    issues: list[ParseIssue] = field(default_factory=list)
    pages: int = 0
    pages_with_text: int = 0
    statement_summary: dict[str, Any] | None = None

def parse_money(value: Any) -> Decimal | None:
    if value is None: return None
    text = str(value).strip().replace(",", "")
    if not text: return None
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    text = re.sub(r"^(?:₹|INR|Rs\.?|Rupees)\s*", "", text, flags=re.I)
    text = re.sub(r"\s*(?:INR|₹)$", "", text, flags=re.I).strip().replace(" ", "")
    try:
        amount = Decimal(text)
        if negative: amount = -amount
        return amount if amount.is_finite() and amount != 0 else None
    except InvalidOperation:
        return None

def parse_transaction_date(value: Any, statement_year: int | None = None) -> date | None:
    text = str(value or "").strip()
    if not text: return None
    has_year = bool(re.search(r"\b(?:19|20)\d{2}\b", text))
    has_year = has_year or bool(re.search(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2}\b", text))
    has_year = has_year or bool(re.search(r"\b\d{1,2}\s+[A-Za-z]{3,9}[ ,/'-]+\d{2}\b", text))
    if not has_year and statement_year is None: return None
    try:
        parsed = date_parser.parse(text, dayfirst=True, default=datetime(statement_year or 2000, 1, 1))
        if not has_year and statement_year is not None: parsed = parsed.replace(year=statement_year)
        return parsed.date()
    except (ValueError, OverflowError, TypeError):
        return None

def parse_transaction_time(value: str | None) -> time | None:
    if not value: return None
    try: return date_parser.parse(value.strip()).time().replace(second=0, microsecond=0)
    except (ValueError, OverflowError): return None

def infer_statement_year(text: str) -> int | None:
    years = [int(y) for y in re.findall(r"\b(20\d{2})\b", text)]
    if not years: return None
    counts = {year: years.count(year) for year in set(years)}
    return max(counts, key=lambda year: (counts[year], year))

def clean_description(value: Any) -> str:
    text = re.sub(r"[\x00-\x1f\x7f]", " ", str(value or ""))
    return re.sub(r"\s+", " ", text).strip()

def extract_merchant(description: str) -> str | None:
    for pattern in (r"(?:paid to|payment to|pay to|money sent to|sent to)\s+(.+?)(?:\s+(?:via|using|upi|on)\b|$)", r"(?:received from|money received from)\s+(.+?)(?:\s+(?:via|using|upi|on)\b|$)"):
        match = re.search(pattern, description, re.I)
        if match: return match.group(1).strip(" .,-")[:200] or None
    return None

def classify(description: str, direction: str) -> str:
    text = description.lower()
    if any(k in text for k in ("refund", "reversal", "cashback reversal")): return "refund"
    if any(k in text for k in ("self transfer", "own account", "account transfer", "wallet load", "add money", "money sent to")): return "transfer"
    if any(k in text for k in ("mutual fund", "sip", "zerodha", "groww", "investment", "fixed deposit")): return "investment"
    if direction == "debit": return "expense"
    if any(k in text for k in ("salary", "interest credited", "dividend", "freelance payment")): return "income"
    return "unknown"

def make_transaction(*, tx_date: date | None, description: str, amount: Decimal | None, direction: str, source: str, location: str, tx_time: time | None = None, reference_id: str | None = None, payment_method: str | None = None, notes: str | None = None, category: str = "Uncategorised", account: str | None = None) -> Transaction:
    if tx_date is None: raise ValueError("Transaction date is missing or has no reliable year")
    if amount is None: raise ValueError("Transaction amount is missing or invalid")
    clean = clean_description(description)
    return Transaction(transaction_date=tx_date, transaction_time=tx_time, description=clean, merchant=extract_merchant(clean), amount=abs(amount), direction=direction, classification=classify(clean, direction), source=source, source_location=location, reference_id=reference_id, payment_method=payment_method, notes=notes, category=category, account=account)
