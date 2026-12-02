from pathlib import Path

class UnsupportedStatementError(ValueError):
    pass

def detect_format(path: str | Path, manual_format: str | None = None) -> str:
    suffix = Path(path).suffix.lower()
    if manual_format:
        selected = manual_format.strip().lower()
        if selected not in {"paytm", "phonepe", "csv"}:
            raise UnsupportedStatementError("Choose Paytm, PhonePe or CSV as the import format.")
        if selected == "csv" and suffix != ".csv":
            raise UnsupportedStatementError("CSV selection requires a .csv file.")
        if selected in {"paytm", "phonepe"} and suffix != ".pdf":
            raise UnsupportedStatementError("Paytm and PhonePe imports require a PDF file.")
        return selected
    if suffix == ".csv": return "csv"
    if suffix != ".pdf":
        raise UnsupportedStatementError("Upload a Paytm PDF, PhonePe PDF or CSV file.")
    import pdfplumber
    try:
        with pdfplumber.open(str(path)) as pdf:
            text = " ".join((page.extract_text() or "") for page in pdf.pages[:3]).lower()
    except Exception as exc:
        raise UnsupportedStatementError("The PDF could not be opened. It may be encrypted or damaged.") from exc
    paytm = any(s in text for s in ("paytm", "one97", "passbook payments history", "paytm payments bank"))
    phonepe = any(s in text for s in ("phonepe", "phone pe", "phonepay", "ppbl"))
    if paytm and phonepe:
        raise UnsupportedStatementError("Provider is ambiguous. Select Paytm or PhonePe manually.")
    if paytm: return "paytm"
    if phonepe: return "phonepe"
    raise UnsupportedStatementError("Could not identify this PDF as Paytm or PhonePe. Select a provider manually.")
