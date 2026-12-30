"""클라이언트, AI 서버와 주고받는 데이터 형식."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

AnswerText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
]


class Answer(BaseModel):
    question: str = Field(default="", max_length=1_000, description="자기소개서 문항")
    text: AnswerText = Field(description="문항에 대한 답변")


class SentenceFix(BaseModel):
    kind: Literal["맞춤법", "띄어쓰기", "표현"]
    original: str
    revised: str
    reason: str


class Competency(BaseModel):
    name: str
    evidence: list[str] = Field(description="역량을 보여주는 원문 문장")
    comment: str


class Check(BaseModel):
    level: Literal["충분", "보통", "부족"]
    comment: str


class Repetition(BaseModel):
    content: str
    suggestion: str


class Improvement(BaseModel):
    problem: str
    recommendation: str
    example: str


class AnswerAnalysis(BaseModel):
    sentence_fixes: list[SentenceFix]
    competencies: list[Competency]
    keywords: list[str]
    specificity: Check = Field(description="경험의 구체성")
    problem_solving: Check = Field(description="문제 해결 과정")
    support: Check = Field(description="주장에 대한 근거")
    question_fit: Check = Field(description="문항의 요구사항 충족 여부")
    repetitions: list[Repetition]
    improvements: list[Improvement]


class Overall(BaseModel):
    summary: str
    strengths: list[str]
    weaknesses: list[str]


class AnalysisResult(BaseModel):
    """AI 서버의 응답. answers는 요청한 문항과 순서와 개수가 같다."""

    answers: list[AnswerAnalysis]
    overall: Overall


class TextCount(BaseModel):
    with_spaces: int
    without_spaces: int


class PdfText(BaseModel):
    text: str
    count: TextCount


class AnalysisCreate(BaseModel):
    title: str = Field(default="", max_length=100, description="비우면 '제목 없음'으로 저장")
    answers: list[Answer] = Field(min_length=1, max_length=10)


class AnalysisSummary(BaseModel):
    id: int
    title: str
    created_at: datetime


class Analysis(AnalysisSummary):
    answers: list[Answer]
    counts: list[TextCount] = Field(description="문항별 글자 수")
    result: AnalysisResult
