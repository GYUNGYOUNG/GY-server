"""자기소개서 분석 서버 API."""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import ai_client, database
from app.schemas import Analysis, AnalysisCreate, AnalysisSummary, PdfText, TextCount
from app.text import PdfError, count_chars, extract_pdf_text

load_dotenv()

MAX_PDF_BYTES = 10 * 1024 * 1024
DEFAULT_ORIGIN = "http://localhost:8081"

app = FastAPI(title="자기소개서 분석 서버")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        o.strip() for o in (os.getenv("CORS_ORIGINS") or DEFAULT_ORIGIN).split(",") if o.strip()
    ],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(ai_client.AiError)
def handle_ai_error(request: Request, error: ai_client.AiError) -> JSONResponse:
    return JSONResponse({"detail": error.message}, status_code=error.status_code)


@app.exception_handler(RequestValidationError)
def handle_invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
    """기본 응답은 detail이 목록이라, 다른 오류처럼 문장 하나로 맞춘다."""
    return JSONResponse({"detail": _describe_invalid(error.errors()[0])}, status_code=422)


def _describe_invalid(error: dict) -> str:
    field = error["loc"][-1]
    too_long = error["type"] in ("string_too_long", "too_long")
    if field == "answers":
        return (
            "문항은 10개까지 입력할 수 있습니다." if too_long else "문항을 하나 이상 입력해 주세요."
        )
    if field == "text":
        return "답변은 10,000자까지 입력할 수 있습니다." if too_long else "답변을 입력해 주세요."
    if field == "question" and too_long:
        return "문항은 1,000자까지 입력할 수 있습니다."
    if field == "title" and too_long:
        return "제목은 100자까지 입력할 수 있습니다."
    return "요청 형식이 올바르지 않습니다."


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/pdf-text", summary="PDF에서 텍스트 추출")
def extract_pdf(file: UploadFile) -> PdfText:
    data = file.file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(413, "PDF는 10MB까지만 올릴 수 있습니다.")
    try:
        text = extract_pdf_text(data)
    except PdfError as e:
        raise HTTPException(400, str(e)) from e
    with_spaces, without_spaces = count_chars(text)
    return PdfText(
        text=text, count=TextCount(with_spaces=with_spaces, without_spaces=without_spaces)
    )


@app.post("/api/analyses", status_code=201, summary="자기소개서 분석 후 저장")
def create_analysis(body: AnalysisCreate) -> Analysis:
    result = ai_client.analyze(body.answers)
    return database.save(body.title.strip() or "제목 없음", body.answers, result)


@app.get("/api/analyses", summary="분석 기록 목록(최신순)")
def list_analyses() -> list[AnalysisSummary]:
    return database.list_all()


@app.get("/api/analyses/{analysis_id}", summary="분석 기록 상세")
def get_analysis(analysis_id: int) -> Analysis:
    analysis = database.get(analysis_id)
    if analysis is None:
        raise HTTPException(404, "분석 기록을 찾을 수 없습니다.")
    return analysis


@app.delete("/api/analyses/{analysis_id}", status_code=204, summary="분석 기록 삭제")
def delete_analysis(analysis_id: int) -> None:
    if not database.delete(analysis_id):
        raise HTTPException(404, "분석 기록을 찾을 수 없습니다.")
