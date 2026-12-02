from __future__ import annotations
import re
from pathlib import Path
import pdfplumber
from ledgerlens.parsers.base import DATE_RE, AMOUNT_RE, TIME_RE, ParseIssue, ParseResult, clean_description, infer_statement_year, make_transaction, parse_money, parse_transaction_date, parse_transaction_time

class PDFStatementParser:
    source="unknown"
    date_aliases={"date","transaction date","txn date","date & time","datetime","date/time"}
    description_aliases={"details","description","narration","transaction details","particulars","remarks"}
    amount_aliases={"amount","txn amount","transaction amount","amount (inr)"}
    debit_aliases={"debit","withdrawal","amount (dr)","dr amount"}
    credit_aliases={"credit","deposit","amount (cr)","cr amount"}
    type_aliases={"type","txn type","transaction type","cr/dr","dr/cr"}
    def parse(self,path:str|Path)->ParseResult:
        result=ParseResult(source=self.source)
        with pdfplumber.open(str(path)) as pdf:
            result.pages=len(pdf.pages)
            texts=[page.extract_text() or "" for page in pdf.pages]
            all_text="\n".join(texts)
            result.pages_with_text=sum(bool(t.strip()) for t in texts)
            year=infer_statement_year(all_text)
            result.statement_summary=self._extract_summary(all_text)
            for page_no,page in enumerate(pdf.pages,1):
                page_text=texts[page_no-1]
                parsed_count=0
                try: tables=page.extract_tables() or []
                except Exception:
                    tables=[]
                    result.issues.append(ParseIssue("Table extraction failed on this page.","warning",f"page {page_no}"))
                for table in tables:
                    rows,issues=self._parse_table(table,year,page_no)
                    result.transactions.extend(rows); result.issues.extend(issues); parsed_count+=len(rows)
                if parsed_count==0 and page_text.strip():
                    rows,issues=self._parse_text_blocks(page_text,year,page_no)
                    result.transactions.extend(rows); result.issues.extend(issues)
            if result.pages and result.pages_with_text==0:
                result.issues.append(ParseIssue("Image-only PDF detected. OCR is not supported in Milestone 1.","error"))
            elif result.pages_with_text<result.pages:
                result.issues.append(ParseIssue(f"Text unavailable on {result.pages-result.pages_with_text} page(s); extraction may be incomplete."))
        return result

    def _extract_summary(self,text):
        summary={}
        patterns={
            "printed_debit_total":r"total\s+(?:money\s+)?paid\s*[:\-]?\s*(?:₹|INR|Rs\.?\s*)?([\d,]+(?:\.\d{1,2})?)",
            "printed_credit_total":r"total\s+(?:money\s+)?received\s*[:\-]?\s*(?:₹|INR|Rs\.?\s*)?([\d,]+(?:\.\d{1,2})?)",
        }
        for key,pattern in patterns.items():
            match=re.search(pattern,text,re.I)
            if match:
                amount=parse_money(match.group(1))
                if amount is not None: summary[key]=str(abs(amount))
        for key,pattern in {
            "printed_debit_count":r"(?:payments|payment count)\s*[:\-]?\s*(\d+)",
            "printed_credit_count":r"(?:receipts|receipt count)\s*[:\-]?\s*(\d+)",
        }.items():
            match=re.search(pattern,text,re.I)
            if match: summary[key]=int(match.group(1))
        return summary or None

    def _column(self,header,aliases):
        normalise=lambda s:re.sub(r"[^a-z0-9]","",s.lower())
        wanted={normalise(a) for a in aliases}
        for i,value in enumerate(header):
            if normalise(value) in wanted:return i
        for i,value in enumerate(header):
            candidate=normalise(value)
            if any(alias in candidate or candidate in alias for alias in wanted if len(alias)>3):return i
        return None

    def _parse_table(self,table,year,page_no):
        transactions,issues=[],[]
        if not table or len(table)<2:return transactions,issues
        header=[str(cell or "").strip().lower() for cell in table[0]]
        di=self._column(header,self.date_aliases); xi=self._column(header,self.description_aliases)
        ai=self._column(header,self.amount_aliases); dri=self._column(header,self.debit_aliases)
        cri=self._column(header,self.credit_aliases); ti=self._column(header,self.type_aliases)
        if di is None or (xi is None and ai is None and dri is None and cri is None):return transactions,issues
        for row_no,row in enumerate(table[1:],2):
            cells=[str(c or "").strip() for c in row]
            if not any(cells):continue
            def cell(index):return cells[index] if index is not None and index<len(cells) else ""
            raw_date,description,raw_type=cell(di),cell(xi),cell(ti).lower()
            tx_date=parse_transaction_date(raw_date,year)
            debit=parse_money(cell(dri)) if dri is not None else None
            credit=parse_money(cell(cri)) if cri is not None else None
            amount=parse_money(cell(ai)) if ai is not None else None
            if debit is not None and credit is not None:
                issues.append(ParseIssue("Both debit and credit columns contain values; direction is ambiguous.","error",f"page {page_no}, row {row_no}"));continue
            if debit is not None:amount,direction=debit,"debit"
            elif credit is not None:amount,direction=credit,"credit"
            elif amount is not None:
                if any(k in raw_type for k in ("credit","cr","received")):direction="credit"
                elif any(k in raw_type for k in ("debit","dr","paid","sent")):direction="debit"
                elif amount<0:direction="debit"
                else:direction=self._direction(description)
            else:
                issues.append(ParseIssue("Row has no valid amount.","error",f"page {page_no}, row {row_no}"));continue
            if direction is None:
                issues.append(ParseIssue("Debit/credit direction is ambiguous.","error",f"page {page_no}, row {row_no}"));continue
            if not tx_date:
                issues.append(ParseIssue("Date is missing or has no reliable year.","error",f"page {page_no}, row {row_no}"));continue
            if not description:
                issues.append(ParseIssue("Description is missing.","error",f"page {page_no}, row {row_no}"));continue
            try:
                transactions.append(make_transaction(tx_date=tx_date,description=description,amount=amount,direction=direction,source=self.source,location=f"page {page_no}, row {row_no}",tx_time=parse_transaction_time(raw_date),payment_method="UPI" if "upi" in description.lower() else None))
            except ValueError as exc:issues.append(ParseIssue(str(exc),"error",f"page {page_no}, row {row_no}"))
        return transactions,issues

    def _direction(self,text):
        lowered=text.lower()
        if any(k in lowered for k in ("received","credited","refund","cashback","reversal","deposit")):return "credit"
        if any(k in lowered for k in ("paid","payment to","pay to","debited","debit","money sent","sent to","withdrawal","purchase")):return "debit"
        return None

    def _parse_text_blocks(self,text,year,page_no):
        transactions,issues=[],[]
        lines=[line.strip() for line in text.splitlines() if line.strip()]
        starts=[i for i,line in enumerate(lines) if DATE_RE.search(line)]
        for idx,start in enumerate(starts):
            block=lines[start:(starts[idx+1] if idx+1<len(starts) else len(lines))]
            date_match=DATE_RE.search(block[0])
            tx_date=parse_transaction_date(date_match.group(1),year) if date_match else None
            block_text=" ".join(block)
            amounts=list(AMOUNT_RE.finditer(block_text))
            amount=parse_money(amounts[-1].group(1)) if amounts else None
            description=clean_description(" ".join(block[1:]))
            description=re.sub(r"(?:₹|INR|Rs\.?\s*)[+-]?\s*[\d,]+(?:\.\d{1,2})?","",description,flags=re.I).strip()
            time_match=TIME_RE.search(block_text)
            direction=self._direction(block_text)
            if not tx_date or amount is None or not description or direction is None:
                issues.append(ParseIssue("Could not confidently parse date, amount, direction or description; review the source page.","error",f"page {page_no}, card {idx+1}"));continue
            try:
                transactions.append(make_transaction(tx_date=tx_date,description=description,amount=amount,direction=direction,source=self.source,location=f"page {page_no}, card {idx+1}",tx_time=parse_transaction_time(time_match.group(1)) if time_match else None,payment_method="UPI" if "upi" in block_text.lower() else None))
            except ValueError as exc:issues.append(ParseIssue(str(exc),"error",f"page {page_no}, card {idx+1}"))
        if not starts and any(k in text.lower() for k in ("transaction","payment","debit","credit")):
            issues.append(ParseIssue("Transaction-like text found but no transaction dates were recognised.","warning",f"page {page_no}"))
        return transactions,issues

class PaytmParser(PDFStatementParser):
    source="Paytm"
    description_aliases=PDFStatementParser.description_aliases|{"payment details"}
    type_aliases=PDFStatementParser.type_aliases|{"transaction status"}

class PhonePeParser(PDFStatementParser):
    source="PhonePe"
    debit_aliases=PDFStatementParser.debit_aliases|{"amount debited"}
    credit_aliases=PDFStatementParser.credit_aliases|{"amount credited"}
