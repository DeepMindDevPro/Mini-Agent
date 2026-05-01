"""Tests for JSON file-based session persistence + Agent integration."""

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from mini_agent.agent import Agent
from mini_agent.schema import FunctionCall, Message, ToolCall
from mini_agent.session_store import (
    CURRENT_SCHEMA_VERSION,
    JsonFileSessionStore,
    SessionState,
)


# --------------------------------------------------------------------------- #
# JsonFileSessionStore: raw CRUD
# --------------------------------------------------------------------------- #
@pytest.mark.asyncio
async def test_store_save_load_roundtrip(tmp_path: Path):
    store = JsonFileSessionStore(root=tmp_path / "sessions")

    state = SessionState(
        session_id="abc",
        messages=[
            Message(role="system", content="You are helpful."),
            Message(role="user", content="hi"),
            Message(role="assistant", content="hello!"),
        ],
        system_prompt="You are helpful.",
        api_total_tokens=123,
        skip_next_token_check=True,
        model="gpt-4o",
        provider="openai",
        workspace_dir="/tmp/ws",
    )
    await store.save(state)

    loaded = await store.load("abc")
    assert loaded is not None
    assert loaded.session_id == "abc"
    assert len(loaded.messages) == 3
    assert loaded.messages[-1].content == "hello!"
    assert loaded.api_total_tokens == 123
    assert loaded.skip_next_token_check is True
    assert loaded.model == "gpt-4o"
    assert loaded.schema_version == CURRENT_SCHEMA_VERSION
    assert loaded.updated_at > 0


@pytest.mark.asyncio
async def test_store_load_missing(tmp_path: Path):
    store = JsonFileSessionStore(root=tmp_path)
    assert await store.load("nonexistent") is None


@pytest.mark.asyncio
async def test_store_delete_and_list(tmp_path: Path):
    store = JsonFileSessionStore(root=tmp_path)

    for sid in ["a", "b", "c"]:
        await store.save(SessionState(
            session_id=sid, messages=[], system_prompt="",
        ))

    sessions = await store.list_sessions()
    assert set(sessions) == {"a", "b", "c"}

    await store.delete("b")
    sessions = await store.list_sessions()
    assert set(sessions) == {"a", "c"}
    # Delete missing should be a no-op
    await store.delete("nonexistent")


@pytest.mark.asyncio
async def test_store_atomic_save_no_corruption(tmp_path: Path):
    """Saving should either fully succeed or leave the file untouched."""
    store = JsonFileSessionStore(root=tmp_path)
    good = SessionState(session_id="x", messages=[], system_prompt="v1")
    await store.save(good)

    # Simulate a later save succeeding
    good.system_prompt = "v2"
    await store.save(good)

    loaded = await store.load("x")
    assert loaded.system_prompt == "v2"
    # No .tmp leftovers
    tmps = list(tmp_path.glob("*.tmp"))
    assert tmps == []


@pytest.mark.asyncio
async def test_store_rejects_unsafe_session_id(tmp_path: Path):
    store = JsonFileSessionStore(root=tmp_path)
    state = SessionState(session_id="../evil", messages=[], system_prompt="")
    with pytest.raises(ValueError):
        await store.save(state)


@pytest.mark.asyncio
async def test_store_schema_migration(tmp_path: Path):
    """Older file without schema_version should still load."""
    root = tmp_path / "sessions"
    root.mkdir()
    # Simulate a legacy file
    legacy = {
        "session_id": "legacy",
        "messages": [{"role": "user", "content": "hi"}],
        "system_prompt": "sp",
    }
    (root / "legacy.json").write_text(json.dumps(legacy), encoding="utf-8")

    store = JsonFileSessionStore(root=root)
    loaded = await store.load("legacy")
    assert loaded is not None
    assert loaded.schema_version == CURRENT_SCHEMA_VERSION
    assert loaded.messages[0].content == "hi"


# --------------------------------------------------------------------------- #
# Agent integration: simulate two "process lifetimes"
# --------------------------------------------------------------------------- #
def _make_fake_llm():
    """Build a LLMClient-shaped mock with async generate()."""
    llm = MagicMock()
    llm.model = "fake-model"
    llm.provider = "openai"
    llm.generate = AsyncMock()
    return llm


@pytest.mark.asyncio
async def test_agent_resume_across_processes(tmp_path: Path):
    """Process 1 runs once, process 2 resumes and sees prior messages."""
    store = JsonFileSessionStore(root=tmp_path / "sessions")
    sid = "user-42"

    # ---- process 1 ----
    llm1 = _make_fake_llm()
    # LLM returns a final answer with no tool calls -> loop exits cleanly
    llm1.generate.return_value = MagicMock(
        content="answer-1",
        thinking=None,
        tool_calls=None,
        finish_reason="stop",
        usage=MagicMock(total_tokens=42),
    )
    agent1 = Agent(
        llm_client=llm1,
        system_prompt="sys",
        tools=[],
        max_steps=3,
        workspace_dir=str(tmp_path / "ws"),
        session_id=sid,
        session_store=store,
    )
    # No prior session exists
    assert await agent1.load_session() is False
    agent1.add_user_message("first question")
    result1 = await agent1.run()
    assert result1 == "answer-1"

    # Session file should exist
    assert (tmp_path / "sessions" / f"{sid}.json").exists()

    # ---- process 2 (fresh Agent, fresh LLM) ----
    llm2 = _make_fake_llm()
    llm2.generate.return_value = MagicMock(
        content="answer-2",
        thinking=None,
        tool_calls=None,
        finish_reason="stop",
        usage=MagicMock(total_tokens=50),
    )
    agent2 = Agent(
        llm_client=llm2,
        system_prompt="sys",  # will be replaced by resumed prompt
        tools=[],
        max_steps=3,
        workspace_dir=str(tmp_path / "ws"),
        session_id=sid,
        session_store=store,
    )
    resumed = await agent2.load_session()
    assert resumed is True

    # History from process 1 must be visible
    roles = [m.role for m in agent2.messages]
    contents = [m.content for m in agent2.messages]
    assert "user" in roles and "first question" in contents
    assert "assistant" in roles and "answer-1" in contents
    assert agent2.api_total_tokens == 42

    # Continue the conversation
    agent2.add_user_message("second question")
    result2 = await agent2.run()
    assert result2 == "answer-2"

    # Final file now contains both turns
    final = await store.load(sid)
    user_msgs = [m.content for m in final.messages if m.role == "user"]
    assistant_msgs = [m.content for m in final.messages if m.role == "assistant"]
    assert "first question" in user_msgs
    assert "second question" in user_msgs
    assert "answer-1" in assistant_msgs
    assert "answer-2" in assistant_msgs


@pytest.mark.asyncio
async def test_agent_cleanup_dangling_tool_call_on_resume(tmp_path: Path):
    """A crash after assistant tool_calls (no tool result yet) → cleanup on load."""
    store = JsonFileSessionStore(root=tmp_path)
    # Simulate a corrupt-but-readable file: assistant requested a tool but no
    # tool result was ever persisted.
    dangling = SessionState(
        session_id="sid",
        messages=[
            Message(role="system", content="sp"),
            Message(role="user", content="do X"),
            Message(
                role="assistant",
                content="",
                tool_calls=[ToolCall(
                    id="call_1", type="function",
                    function=FunctionCall(name="foo", arguments={}),
                )],
            ),
            # <-- missing matching role=tool / tool_call_id=call_1
        ],
        system_prompt="sp",
    )
    await store.save(dangling)

    llm = _make_fake_llm()
    agent = Agent(
        llm_client=llm, system_prompt="sp", tools=[],
        workspace_dir=str(tmp_path / "ws"),
        session_id="sid", session_store=store,
    )
    assert await agent.load_session() is True
    # The dangling assistant message must have been dropped
    assert all(not (m.role == "assistant" and m.tool_calls) for m in agent.messages)
    assert agent._is_boundary_consistent()