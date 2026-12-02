import io
from ledgerlens.web import create_app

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
