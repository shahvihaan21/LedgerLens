import pytest

@pytest.fixture
def csv_file(tmp_path):
    path=tmp_path/"statement.csv"
    path.write_text("""Date,Description,Amount,Type
2026-11-01,Paid to Sample Cafe,125.50,Debit
2026-11-02,Salary credited,25000,Credit
""",encoding="utf-8")
    return path
