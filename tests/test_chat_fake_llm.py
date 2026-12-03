from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.integrations.llm.dependencies import get_llm_provider
from app.main import app
from app.modules.flats.dependencies import get_flat_service
from app.modules.knowledge.dependencies import get_knowledge_service

client = TestClient(app)


class FakeLLM:
    """In-memory LLM fake: zero network calls, zero token cost."""

    def __init__(self) -> None:
        self.last_system: str = ""
        self.last_messages: list[Any] = []
        self.last_tools: list[Any] = []

    async def chat(self, *, system: str, messages: list[Any]) -> str:
        self.last_system = system
        self.last_messages = messages
        return f"Fake reply to: {messages[-1].content}"

    async def chat_with_tools(
        self,
        *,
        system: str,
        messages: list[Any],
        tools: list[Any],
        run_tool: Any,
    ) -> SimpleNamespace:
        self.last_system = system
        self.last_messages = messages
        self.last_tools = tools
        return SimpleNamespace(
            text="Fake agent: found 2 matching flats in Badda.",
            tool_calls=[],
        )


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def test_chat_user_uses_fake_llm():
    fake_llm = FakeLLM()
    app.dependency_overrides[get_llm_provider] = lambda: fake_llm

    res = client.post("/api/v1/chat/user", json={"content": "Hello Thikana"})

    assert res.status_code == 200
    assert res.json() == {"reply": "Fake reply to: Hello Thikana"}
    assert fake_llm.last_system == ""
    assert len(fake_llm.last_messages) == 1


def test_chat_turns_forwards_history_and_system_prompt():
    fake_llm = FakeLLM()
    app.dependency_overrides[get_llm_provider] = lambda: fake_llm

    payload = {
        "content": "What about Gulshan?",
        "history": [{"role": "user", "content": "Show flats in Badda"}],
    }
    res = client.post("/api/v1/chat/turns", json=payload)

    assert res.status_code == 200
    assert res.json()["reply"] == "Fake reply to: What about Gulshan?"
    assert fake_llm.last_system != ""
    assert len(fake_llm.last_messages) == 2


def test_agent_chat_calls_llm_with_tools():
    fake_llm = FakeLLM()
    app.dependency_overrides[get_llm_provider] = lambda: fake_llm
    app.dependency_overrides[get_flat_service] = lambda: SimpleNamespace()
    app.dependency_overrides[get_knowledge_service] = lambda: SimpleNamespace()

    payload = {"content": "Find 3-bed flats in Badda", "history": []}
    res = client.post("/api/v1/chat", json=payload)

    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == "Fake agent: found 2 matching flats in Badda."
    assert body["tool_calls"] == []
    assert len(fake_llm.last_tools) > 0