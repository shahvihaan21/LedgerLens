from __future__ import annotations
import tempfile
from pathlib import Path
from flask import Flask,jsonify,render_template,request
from werkzeug.exceptions import RequestEntityTooLarge
from ledgerlens.parsers import CSVParser,PaytmParser,PhonePeParser,detect_format
from ledgerlens.parsers.detector import UnsupportedStatementError
from ledgerlens.services.validation import fingerprint,validate_and_report
MAX_UPLOAD_BYTES=10*1024*1024

def create_app(test_config:dict|None=None)->Flask:
 root=Path(__file__).resolve().parent.parent
 app=Flask(__name__,template_folder=str(root/"templates"),static_folder=str(root/"static"))
 app.config.update(MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES)
 if test_config:app.config.update(test_config)
 known_fingerprints=set()
 @app.get("/")
 def index():return render_template("index.html")
 @app.get("/api/health")
 def health():return jsonify({"status":"ok","application":"LedgerLens","storage":"temporary","ai":"disabled"})
 @app.post("/api/import")
 def import_statement():
  uploaded=request.files.get("file")
  if not uploaded or not uploaded.filename:return jsonify({"error":"Choose a statement file first."}),400
  suffix=Path(uploaded.filename.replace("\\","/")).suffix.lower()
  if suffix not in {".pdf",".csv"}:return jsonify({"error":"Only PDF and CSV files are accepted."}),415
  data=uploaded.read(MAX_UPLOAD_BYTES+1)
  if len(data)>MAX_UPLOAD_BYTES:return jsonify({"error":"File exceeds the 10 MB upload limit."}),413
  if suffix==".pdf" and not data.startswith(b"%PDF-"):return jsonify({"error":"The uploaded file does not have a valid PDF signature."}),400
  if not data:return jsonify({"error":"The uploaded file is empty."}),400
  with tempfile.TemporaryDirectory(prefix="ledgerlens-") as temp_dir:
   path=Path(temp_dir)/("statement"+suffix);path.write_bytes(data)
   try:
    provider=detect_format(path,request.form.get("format") or None)
    if provider=="csv":parsed=CSVParser().parse(path)
    elif provider=="paytm":parsed=PaytmParser().parse(path)
    else:parsed=PhonePeParser().parse(path)
   except UnsupportedStatementError as exc:return jsonify({"error":str(exc)}),422
   except Exception:
    app.logger.exception("Statement extraction failed")
    return jsonify({"error":"The statement could not be processed. Check that it is a supported, readable export."}),422
  report=validate_and_report(parsed.transactions,parsed.issues,known_fingerprints,parsed.statement_summary)
  for tx in parsed.transactions:known_fingerprints.add(fingerprint(tx))
  return jsonify({"filename":Path(uploaded.filename.replace("\\","/")).name,"format":parsed.source,"pages":parsed.pages,"statement_summary":parsed.statement_summary,"transactions":[tx.model_dump(mode="json") for tx in parsed.transactions],"validation":report})
 @app.errorhandler(RequestEntityTooLarge)
 def too_large(_error):return jsonify({"error":"File exceeds the 10 MB upload limit."}),413
 return app
