# GY-server

AI 자기소개서 분석 서비스의 백엔드 서버입니다. 클라이언트의 요청을 받아 PDF 텍스트를 추출하고, AI 서버에 분석을 요청하고, 결과를 저장합니다.

```
GY-client  →  GY-server  →  GY-ai
  (화면)       (이 저장소)     (AI 분석)
                   ↓
                SQLite
```

AI 분석과 프롬프트는 이 저장소에 없습니다. `GY-ai`가 맡습니다.

## 기술 스택

Python 3.11+, FastAPI, SQLite, PyMuPDF, httpx, python-dotenv

## 실행 방법

Windows PowerShell 기준입니다.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

실행한 뒤 http://localhost:8000/docs 에서 API를 확인하고 호출해 볼 수 있습니다.

| 환경변수 | 설명 | 기본값 |
| --- | --- | --- |
| `AI_SERVER_URL` | AI 서버 주소. 없으면 분석 요청이 503을 반환 | 없음 |
| `CORS_ORIGINS` | 접근을 허용할 클라이언트 주소(쉼표로 구분) | `http://localhost:8081` |
| `DATABASE_PATH` | SQLite 파일 위치 | `resume.db` |

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `POST` | `/api/pdf-text` | PDF에서 텍스트 추출 (multipart 필드 `file`, 10MB·30쪽 이하) |
| `POST` | `/api/analyses` | 자기소개서를 분석하고 저장 |
| `GET` | `/api/analyses` | 분석 기록 목록 (최신순) |
| `GET` | `/api/analyses/{id}` | 분석 기록 상세 |
| `DELETE` | `/api/analyses/{id}` | 분석 기록 삭제 |
| `GET` | `/health` | 서버 상태 확인 |

분석 요청 예시:

```json
{
  "title": "○○기업 지원서",
  "answers": [
    { "question": "협업 경험을 작성해 주세요.", "text": "저는 매일 회의를 제안했습니다." }
  ]
}
```

문항은 10개, 답변은 문항마다 10,000자까지 보낼 수 있습니다. 글자 수는 줄바꿈을 공백 한 글자로 셉니다.

오류는 모두 `{"detail": "안내 메시지"}` 형식입니다.

| 코드 | 상황 |
| --- | --- |
| 400 / 413 | PDF를 읽을 수 없음 / 용량 초과 |
| 404 | 분석 기록이 없음 |
| 422 | 입력값 오류 |
| 429 | AI 사용 한도 초과 |
| 502 / 503 / 504 | AI 서버 오류 / 연결 실패 / 시간 초과 |

## AI 서버 연동 규격

`GY-ai`는 `POST {AI_SERVER_URL}/analyze`를 제공해야 합니다.

- **요청:** `{"answers": [{"question": "...", "text": "..."}]}`
- **응답:** `app/schemas.py`의 `AnalysisResult` 형식 JSON. `answers`는 요청한 문항과 순서와 개수가 같아야 합니다.
- **사용 한도 초과:** 429로 응답하면 클라이언트에도 429로 전달합니다.

## 테스트

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\ruff check .
```

## 주의

아직 로그인 기능이 없어 서버에 접근할 수 있는 사람은 저장된 모든 자기소개서를 볼 수 있습니다. 인증을 추가하기 전에는 외부에 공개하지 말고 로컬에서만 사용하세요.
