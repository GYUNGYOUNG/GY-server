import json

import httpx
import pytest

from app.ai_client import AiError, analyze
from tests.samples import ANSWERS, RESULT


def reply(**kwargs) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(**kwargs))


def test_sends_answers_and_returns_result():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, content=RESULT.model_dump_json())

    assert analyze(ANSWERS, httpx.MockTransport(handler)) == RESULT
    assert str(requests[0].url) == "http://ai.test/analyze"
    assert json.loads(requests[0].content) == {"answers": [a.model_dump() for a in ANSWERS]}


@pytest.mark.parametrize(
    ("response", "status"),
    [
        ({"status_code": 429}, 429),
        ({"status_code": 500}, 502),
        ({"status_code": 302}, 502),
        ({"status_code": 200, "text": "not json"}, 502),
        ({"status_code": 200, "json": {}}, 502),
    ],
)
def test_bad_response(response, status):
    with pytest.raises(AiError) as error:
        analyze(ANSWERS, reply(**response))
    assert error.value.status_code == status


def test_missing_answer():
    with pytest.raises(AiError, match="일부 문항"):
        analyze(ANSWERS * 2, reply(status_code=200, content=RESULT.model_dump_json()))


@pytest.mark.parametrize(
    ("exception", "status"),
    [
        (httpx.ConnectError, 503),
        (httpx.ConnectTimeout, 504),
        (httpx.ReadTimeout, 504),
        (httpx.RemoteProtocolError, 502),
    ],
)
def test_network_error(exception, status):
    def handler(request):
        raise exception("failed")

    with pytest.raises(AiError) as error:
        analyze(ANSWERS, httpx.MockTransport(handler))
    assert error.value.status_code == status


def test_missing_url(monkeypatch):
    monkeypatch.delenv("AI_SERVER_URL")
    with pytest.raises(AiError) as error:
        analyze(ANSWERS)
    assert error.value.status_code == 503
