"""Basic smoke tests — run: python -m pytest tests/ -v  (install pytest first)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import app

@pytest_fixture = None
def client():
    app.config["TESTING"] = True
    return app.test_client()

def test_home():
    assert client().get("/").status_code == 200

def test_register_login_book():
    c = client()
    assert c.post("/register", data={"name":"T","email":"t@t.com","password":"secret123"}).status_code == 302
    assert c.post("/login", data={"email":"t@t.com","password":"secret123"}).status_code == 302
    assert c.get("/movie/m1").status_code == 200
    r = c.post("/book/m1", data={"seats":"A1,A2"})
    assert r.status_code == 302
    body = c.get("/my-bookings").get_data(as_text=True)
    assert "A1" in body

def test_wrong_password_rejected():
    c = client()
    c.post("/register", data={"name":"T2","email":"t2@t.com","password":"secret123"})
    r = c.post("/login", data={"email":"t2@t.com","password":"wrong"})
    assert b"Invalid" in r.get_data()
