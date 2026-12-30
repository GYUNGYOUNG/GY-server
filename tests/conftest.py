import pytest


@pytest.fixture(autouse=True)
def environment(tmp_path, monkeypatch):
    """실제 DB와 AI 서버를 건드리지 않게 한다."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("AI_SERVER_URL", "http://ai.test")
