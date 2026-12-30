"""분석 결과를 SQLite에 저장하고 조회한다."""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from pydantic import TypeAdapter

from app.schemas import Analysis, AnalysisResult, AnalysisSummary, Answer, TextCount
from app.text import count_chars

_answers = TypeAdapter(list[Answer])


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(os.getenv("DATABASE_PATH") or "resume.db")
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    answers TEXT NOT NULL,
                    result TEXT NOT NULL
                )
                """
            )
            yield connection
    finally:
        connection.close()


def save(title: str, answers: list[Answer], result: AnalysisResult) -> Analysis:
    created_at = datetime.now(UTC)
    with _connect() as connection:
        cursor = connection.execute(
            "INSERT INTO analyses (title, created_at, answers, result) VALUES (?, ?, ?, ?)",
            (
                title,
                created_at.isoformat(),
                _answers.dump_json(answers).decode(),
                result.model_dump_json(),
            ),
        )
    return _build(cursor.lastrowid, title, created_at, answers, result)


def list_all() -> list[AnalysisSummary]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id, title, created_at FROM analyses ORDER BY id DESC"
        ).fetchall()
    return [AnalysisSummary(**row) for row in rows]


def get(analysis_id: int) -> Analysis | None:
    with _connect() as connection:
        row = connection.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if row is None:
        return None
    return _build(
        row["id"],
        row["title"],
        datetime.fromisoformat(row["created_at"]),
        _answers.validate_json(row["answers"]),
        AnalysisResult.model_validate_json(row["result"]),
    )


def delete(analysis_id: int) -> bool:
    with _connect() as connection:
        cursor = connection.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
    return cursor.rowcount > 0


def _build(
    analysis_id: int,
    title: str,
    created_at: datetime,
    answers: list[Answer],
    result: AnalysisResult,
) -> Analysis:
    counts = [count_chars(answer.text) for answer in answers]
    return Analysis(
        id=analysis_id,
        title=title,
        created_at=created_at,
        answers=answers,
        counts=[TextCount(with_spaces=a, without_spaces=b) for a, b in counts],
        result=result,
    )
