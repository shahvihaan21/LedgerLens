import io
from pathlib import Path
from ledgerlens.web import create_app

FIXTURE=Path(__file__).parent/"fixtures"/"paytm_nov_2026_synthetic.csv"

def test_health_endpoint():
    client=create_app({"TESTING":True}).test_client()
    response=client.get("/api/health")
    assert response.status_code==200 and response.json["ai"]=="disabled"

def test_rejects_wrong_pdf_signature():
    client=create_app({"TESTING":True}).test_client()
    response=client.post("/api/import",data={"file":(io.BytesIO(b"not a pdf"),"statement.pdf")},content_type="multipart/form-data")
    assert response.status_code==400

def test_rejects_unsupported_extension():
    client=create_app({"TESTING":True}).test_client()
    response=client.post("/api/import",data={"file":(io.BytesIO(b"x"),"statement.exe")},content_type="multipart/form-data")
    assert response.status_code==415

def test_homepage_renders():
    client=create_app({"TESTING":True}).test_client()
    assert client.get("/").status_code==200

def test_successful_csv_import_through_flask_route():
    client=create_app({"TESTING":True}).test_client()
    with FIXTURE.open("rb") as file:
        response=client.post("/api/import",data={"file":(file,"synthetic-paytm-nov-2026.csv"),"format":"csv"},content_type="multipart/form-data")
    assert response.status_code==200
    report=response.json["validation"]
    assert report["valid_records"]==70
    assert report["invalid_records"]==0
    assert report["debit_count"]==57 and report["debit_total"]=="5413.00"
    assert report["credit_count"]==13 and report["credit_total"]=="5410.00"

def test_reimport_reports_cross_import_duplicates():
    client=create_app({"TESTING":True}).test_client()
    for _ in range(2):
        with FIXTURE.open("rb") as file:
            response=client.post("/api/import",data={"file":(file,"synthetic-paytm-nov-2026.csv"),"format":"csv"},content_type="multipart/form-data")
        assert response.status_code==200
    assert response.json["validation"]["duplicate_records"]==70
