import hashlib, re
from datetime import date
from decimal import Decimal
from ledgerlens.models import Transaction

def fingerprint(tx:Transaction)->str:
 description=re.sub(r"\W+"," ",tx.description.lower()).strip()
 payload="|".join((tx.transaction_date.isoformat(),str(tx.amount),tx.direction,description))
 return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def validate_and_report(transactions:list[Transaction],issues:list,prior_fingerprints:set[str]|None=None,statement_summary:dict|None=None):
 seen=set(); prior=prior_fingerprints or set(); duplicates=[]
 for index,tx in enumerate(transactions):
  key=fingerprint(tx)
  if key in seen:duplicates.append({"index":index,"kind":"within_import","source_location":tx.source_location})
  elif key in prior:duplicates.append({"index":index,"kind":"previous_import","source_location":tx.source_location})
  seen.add(key)
 debit=[tx for tx in transactions if tx.direction=="debit"]
 credit=[tx for tx in transactions if tx.direction=="credit"]
 debit_total=sum((tx.amount for tx in debit),Decimal("0.00"))
 credit_total=sum((tx.amount for tx in credit),Decimal("0.00"))
 errors=sum(1 for issue in issues if issue.severity=="error")
 reconciliation=None
 if statement_summary:
  checks=[]
  for key,actual in (("printed_debit_total",debit_total),("printed_credit_total",credit_total),("printed_debit_count",len(debit)),("printed_credit_count",len(credit))):
   if key in statement_summary:
    expected=Decimal(str(statement_summary[key])) if "total" in key else int(statement_summary[key])
    checks.append({"field":key,"printed":str(expected),"extracted":str(actual),"matches":expected==actual})
  reconciliation={"status":"matches" if all(c["matches"] for c in checks) else "differs_needs_review","checks":checks,"note":"A difference is not proof of parser failure: provider statement summaries may exclude certain transaction types. Review the source statement; no records are altered to force a match."}
 date_values=[tx.transaction_date for tx in transactions]
 range_warnings=[]
 if date_values:
  if max(date_values)>date.today():
   range_warnings.append("One or more transaction dates are in the future; verify the statement date and year.")
  if (max(date_values)-min(date_values)).days>366:
   range_warnings.append("Transactions span more than 12 months; verify that the imported statement range is expected.")
 return {
  "total_extracted":len(transactions)+errors,"valid_records":len(transactions),"invalid_records":errors,
  "duplicate_records":len(duplicates),"duplicates":duplicates,
  "debit_count":len(debit),"debit_total":str(debit_total),
  "credit_count":len(credit),"credit_total":str(credit_total),
  "warnings":[i.message for i in issues if i.severity in ("warning","info")]+range_warnings,
  "unresolved_errors":[{"message":i.message,"location":i.location} for i in issues if i.severity=="error"],
  "statement_reconciliation":reconciliation
}
