"""AI 서버(GY-ai) 호출. 분석은 AI 서버가 하고 여기서는 응답 형식만 확인한다."""

import os

import httpx
from pydantic import ValidationError

from app.schemas import AnalysisResult, Answer

TIMEOUT = httpx.Timeout(200, connect=5)


class AiError(Exception):
    """클라이언트에 전달할 상태 코드와 메시지."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def analyze(answers: list[Answer], transport: httpx.BaseTransport | None = None) -> AnalysisResult:
    base_url = os.getenv("AI_SERVER_URL", "").strip().rstrip("/")
    if not base_url:
        raise AiError(503, "AI 서버 주소가 설정되지 않았습니다.")

    try:
        with httpx.Client(timeout=TIMEOUT, transport=transport) as client:
            response = client.post(
                f"{base_url}/analyze",
                json={"answers": [answer.model_dump() for answer in answers]},
            )
    except httpx.ConnectError as e:
        raise AiError(503, "AI 서버에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.") from e
    except httpx.TimeoutException as e:
        raise AiError(504, "AI 분석이 너무 오래 걸립니다. 잠시 후 다시 시도해 주세요.") from e
    except httpx.HTTPError as e:
        raise AiError(502, "AI 서버와 통신하지 못했습니다. 잠시 후 다시 시도해 주세요.") from e

    if response.status_code == 429:
        raise AiError(429, "AI 사용 한도를 넘었습니다. 잠시 후 다시 시도해 주세요.")
    if not response.is_success:
        raise AiError(502, "AI 서버에서 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.")

    try:
        result = AnalysisResult.model_validate_json(response.content)
    except ValidationError as e:
        raise AiError(502, "AI 서버의 응답 형식이 올바르지 않습니다.") from e
    if len(result.answers) != len(answers):
        raise AiError(502, "AI가 일부 문항을 분석하지 못했습니다. 다시 시도해 주세요.")
    return result
