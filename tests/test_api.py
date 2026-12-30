import pytest
from fastapi.testclient import TestClient

from app import ai_client, main
from tests.samples import ANSWERS, RESULT
from tests.test_text import make_pdf

client = TestClient(main.app)
BODY = {"title": "지원서", "answers": [a.model_dump() for a in ANSWERS]}


@pytest.fixture
def ai(monkeypatch):
    monkeypatch.setattr(ai_client, "analyze", lambda answers: RESULT)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_analysis_lifecycle(ai):
    created = client.post("/api/analyses", json=BODY)
    assert created.status_code == 201
    analysis = created.json()
    assert analysis["result"] == RESULT.model_dump()

    url = f"/api/analyses/{analysis['id']}"
    assert [item["title"] for item in client.get("/api/analyses").json()] == ["지원서"]
    assert client.get(url).json() == analysis
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404


def test_blank_title_gets_default(ai):
    response = client.post("/api/analyses", json={**BODY, "title": "  "})
    assert response.json()["title"] == "제목 없음"


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"answers": []}, "하나 이상"),
        ({"answers": [{"text": "  "}]}, "답변을 입력"),
        ({"answers": [{"text": "가" * 10_001}]}, "10,000자"),
        ({"answers": [{"text": "가"}] * 11}, "10개까지"),
        ({**BODY, "title": "가" * 101}, "100자"),
        ({**BODY, "title": 1}, "요청 형식"),
    ],
)
def test_invalid_request_returns_message(ai, body, message):
    response = client.post("/api/analyses", json=body)
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_cors_allows_expo_client():
    headers = {"Origin": "http://localhost:8081", "Access-Control-Request-Method": "DELETE"}
    response = client.options("/api/analyses/1", headers=headers)
    assert response.headers["access-control-allow-origin"] == "http://localhost:8081"


def test_ai_failure_is_reported_and_not_saved(monkeypatch):
    def fail(answers):
        raise ai_client.AiError(503, "연결 실패")

    monkeypatch.setattr(ai_client, "analyze", fail)
    response = client.post("/api/analyses", json=BODY)
    assert (response.status_code, response.json()) == (503, {"detail": "연결 실패"})
    assert client.get("/api/analyses").json() == []


def test_extract_pdf():
    response = client.post("/api/pdf-text", files={"file": ("a.pdf", make_pdf("협업 경험"))})
    assert response.json() == {
        "text": "협업 경험",
        "count": {"with_spaces": 5, "without_spaces": 4},
    }


def test_extract_broken_pdf():
    response = client.post("/api/pdf-text", files={"file": ("a.pdf", b"broken")})
    assert response.status_code == 400


def test_extract_too_large_pdf(monkeypatch):
    monkeypatch.setattr(main, "MAX_PDF_BYTES", 3)
    response = client.post("/api/pdf-text", files={"file": ("a.pdf", b"1234")})
    assert response.status_code == 413
