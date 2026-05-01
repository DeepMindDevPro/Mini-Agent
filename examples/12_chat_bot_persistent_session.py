"""Persistent-session chat bot demo — resume conversations across process restarts.

This example builds on [`09_chat_bot_qwen_local_stream.py`](09_chat_bot_qwen_local_stream.py)
but focuses on the **cross-process persistence** feature introduced by
`mini_agent.session_store.JsonFileSessionStore`. The chat loop itself is
intentionally simple (non-streaming `agent.run()`) so that the persistence
story remains the star.

Key demo features
-----------------
1. A JSON file backing store under `./.mini_agent/sessions/`.
2. `session_id` is taken from the first CLI arg, or `$MINI_AGENT_SESSION_ID`,
   or defaults to `"default"`.
3. On startup, the bot **auto-resumes** the session if a file exists, printing
   the last few messages so the user can see what was restored.
4. In-chat slash commands:
     /sessions          list all stored sessions
     /resume <id>       switch to another session (saves current one first)
     /new [id]          start a brand-new empty session
     /show              print the current message history
     /delete <id>       delete a session file
     /bye               exit
5. Every `agent.run()` call automatically snapshots state at each step
   boundary, so a `Ctrl+C` mid-task is also safely resumable next launch.

Run:
    # first launch
    python examples/12_chat_bot_persistent_session.py alice
    你：我叫 Alice，请记住我最喜欢的颜色是蓝色。
    ...

    # kill the process (Ctrl+C), then re-launch with the SAME id
    python examples/12_chat_bot_persistent_session.py alice
    你：我最喜欢的颜色是什么？
    # → the bot remembers from the resumed history.
"""

from __future__ import annotations

import asyncio
import builtins
import json
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

import tiktoken

from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient
from mini_agent.session_store import JsonFileSessionStore
from mini_agent.tools.file_tools import ReadTool, WriteTool
from mini_agent.tools.note_tool import RecallNoteTool, SessionNoteTool

# --------------------------------------------------------------------------- #
# Silence Agent's verbose debug prints (raw message dumps, step traces, etc.)
# without touching core code. Only filter by noisy signatures.
# --------------------------------------------------------------------------- #
_ORIG_PRINT = builtins.print
_NOISY_NEEDLES = (
    "step:",                           # step:0, msg:[...], api_total_tokens, tool_list
    "run_start_time:",
    "✓ before Summary completed",      # dumps entire message list (huge)
    "✓ after Summary completed",
    "📝 Log file:",
    "Structure: system +",             # summary post-stats line
    "API token count will update",     # summary post-stats line
)


def _quiet_print(*args, **kwargs):
    if args:
        # Check only the first 200 chars to keep filter cheap but robust
        # against leading ANSI color codes / emoji.
        head = str(args[0])[:200]
        for noise in _NOISY_NEEDLES:
            if noise in head:
                return
    _ORIG_PRINT(*args, **kwargs)


builtins.print = _quiet_print

# --------------------------------------------------------------------------- #
# env & logging
# --------------------------------------------------------------------------- #
LLM_API_KEY = os.getenv("LOCAL_MODEL_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("API_LLM_BASE_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "pre-qwen35-35B-A3B").strip()

logging.basicConfig(level=logging.WARNING)

# Anchor session store to this script's directory so cwd-independent:
# users can launch from project root or examples/ and see the same history.
SESSIONS_ROOT = (Path(__file__).resolve().parent / ".mini_agent" / "sessions").resolve()


# --------------------------------------------------------------------------- #
# Qwen 32K hard-limit guard (ported from 09_chat_bot_qwen_local_stream.py)
# --------------------------------------------------------------------------- #
# Resuming a persisted session can easily bring back >32K tokens of history
# (huge tool results from prior turns). The client's built-in trimmer is too
# naive, so we patch `_make_api_request` / `_make_stream_request` with a
# smarter trimmer that:
#   • always keeps system + the first user message
#   • truncates any single message >MAX_PER_MSG_TOKENS (head + tail preserved)
#   • back-fills newest→oldest within INPUT_LIMIT_TOKENS budget
#   • keeps assistant(tool_calls) ↔ tool pairs together
# --------------------------------------------------------------------------- #
INPUT_LIMIT_TOKENS = 26000
OUTPUT_RESERVE_TOKENS = 4000
MAX_PER_MSG_TOKENS = 8000

_enc = tiktoken.get_encoding("cl100k_base")


def _count_tokens(s) -> int:
    if s is None:
        return 0
    return len(_enc.encode(s if isinstance(s, str) else str(s)))


def _msg_tokens(m: dict) -> int:
    t = 4  # metadata overhead
    t += _count_tokens(m.get("content") or "")
    if m.get("tool_calls"):
        t += _count_tokens(json.dumps(m["tool_calls"], ensure_ascii=False))
    return t


def _truncate_huge(m: dict) -> dict:
    """Collapse a single oversized message to head + tail."""
    c = m.get("content") or ""
    if not c or not isinstance(c, str):
        return m
    toks = _enc.encode(c)
    if len(toks) <= MAX_PER_MSG_TOKENS:
        return m
    head = _enc.decode(toks[: MAX_PER_MSG_TOKENS // 2])
    tail = _enc.decode(toks[-MAX_PER_MSG_TOKENS // 2:])
    new = dict(m)
    new["content"] = (
        f"{head}\n\n[... truncated {len(toks) - MAX_PER_MSG_TOKENS} tokens ...]\n\n{tail}"
    )
    return new


def _smart_trim(api_messages: list) -> list:
    if not api_messages:
        return []

    # 1) per-message truncation first, so one giant message can't eat the budget
    msgs = [_truncate_huge(m) for m in api_messages]

    # 2) partition
    system_msg = None
    first_user = None
    rest: list[dict] = []
    for m in msgs:
        if m["role"] == "system" and system_msg is None:
            system_msg = m
        elif m["role"] == "user" and first_user is None:
            first_user = m
        else:
            rest.append(m)

    used = 0
    if system_msg:
        used += _msg_tokens(system_msg)
    if first_user:
        used += _msg_tokens(first_user)

    # 3) back-fill newest→oldest, keeping assistant(tool_calls)↔tool pairs
    kept_rev: list[dict] = []
    i = len(rest) - 1
    while i >= 0:
        m = rest[i]

        if m["role"] == "tool":
            tcid = m.get("tool_call_id")
            pair_idx = -1
            for j in range(i - 1, -1, -1):
                a = rest[j]
                if a["role"] == "assistant" and a.get("tool_calls"):
                    if any(tc.get("id") == tcid for tc in a["tool_calls"]):
                        pair_idx = j
                        break
            if pair_idx == -1:
                i -= 1
                continue
            group = rest[pair_idx:i + 1]
            group_tok = sum(_msg_tokens(x) for x in group)
            if used + group_tok > INPUT_LIMIT_TOKENS:
                break
            for x in reversed(group):
                kept_rev.append(x)
            used += group_tok
            i = pair_idx - 1
            continue

        tok = _msg_tokens(m)
        if used + tok > INPUT_LIMIT_TOKENS:
            break
        kept_rev.append(m)
        used += tok
        i -= 1

    kept = list(reversed(kept_rev))
    final = []
    if system_msg:
        final.append(system_msg)
    if first_user:
        final.append(first_user)
    final.extend(kept)

    logging.getLogger(__name__).info(
        f"📉 smart trim: {len(api_messages)} → {len(final)} msgs, "
        f"~{used}/{INPUT_LIMIT_TOKENS} tokens"
    )
    return final


def apply_qwen_32k_guard(llm: LocalQwenClient) -> None:
    """Patch LocalQwenClient so every request is smart-trimmed to 32K ceiling."""
    llm.INPUT_LIMIT_TOKENS = INPUT_LIMIT_TOKENS
    llm.OUTPUT_RESERVE_TOKENS = OUTPUT_RESERVE_TOKENS

    _orig_api = llm._make_api_request
    _orig_stream = llm._make_stream_request

    async def _safe_api(api_messages, tools=None, stream=False):
        api_messages = _smart_trim(api_messages)
        return await _orig_api(api_messages, tools, stream=stream)

    async def _safe_stream(api_messages, tools=None):
        api_messages = _smart_trim(api_messages)
        async for chunk, choice in _orig_stream(api_messages, tools):
            yield chunk, choice

    llm._make_api_request = _safe_api
    llm._make_stream_request = _safe_stream


# --------------------------------------------------------------------------- #
# colors
# --------------------------------------------------------------------------- #
class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def build_agent(session_id: str, store: JsonFileSessionStore) -> Agent:
    """Assemble a fresh Agent bound to the given session_id."""
    system_prompt = (
        "你是一个具有长期记忆能力的 AI 助手。\n"
        "• 你可以读写用户工作目录下的文件。\n"
        "• 你会记住用户在同一 session 中告诉你的偏好与事实，即使进程重启也不会遗忘。\n"
        "• 回答简洁、直接、不啰嗦。"
    )

    llm = LocalQwenClient(
        api_key=LLM_API_KEY,
        api_base=LLM_BASE_URL,
        model=LLM_MODEL,
        timeout=180,
    )
    apply_qwen_32k_guard(llm)

    tools = [
        ReadTool(),
        WriteTool(),
        SessionNoteTool(),
        RecallNoteTool(
            memory_file=str(Path("./workspace/agent_memory.json").absolute())
        ),
    ]

    agent = Agent(
        llm_client=llm,
        tools=tools,
        max_steps=1000,
        system_prompt=system_prompt,
        workspace_dir="./workspace",
        session_id=session_id,
        session_store=store,
    )
    # Align Agent-level summarizer with the client-side 32K guard so both
    # layers converge to a safe size before hitting Qwen's hard limit.
    agent.token_limit = 20000
    agent.HARD_TOKEN_LIMIT = 26000
    return agent


def print_banner(session_id: str, resumed: bool, agent: Agent) -> None:
    border = "═" * 60
    print(f"\n{C.CYAN}{border}{C.RESET}")
    print(f"{C.BOLD}🤖 Persistent-Session Chat Bot{C.RESET}")
    print(f"{C.CYAN}{border}{C.RESET}")
    print(f"  {C.DIM}session_id :{C.RESET} {C.BOLD}{session_id}{C.RESET}")
    print(f"  {C.DIM}store path :{C.RESET} {SESSIONS_ROOT.resolve()}")
    if resumed:
        user_turns = sum(
            1 for m in agent.messages
            if m.role == "user"
            and m.content
            and isinstance(m.content, str)
            and not m.content.startswith("[Assistant Execution Summary]")
        )
        print(
            f"  {C.DIM}resumed    :{C.RESET} {C.GREEN}yes{C.RESET} "
            f"({len(agent.messages)} msgs, {user_turns} user turns)"
        )
    else:
        print(f"  {C.DIM}resumed    :{C.RESET} {C.YELLOW}no (new session){C.RESET}")
    print()
    print(f"  {C.DIM}commands   :{C.RESET} /sessions  /resume <id>  /new [id]  /show  /delete <id>  /bye")
    print(f"{C.CYAN}{border}{C.RESET}\n")


def print_recent_history(agent: Agent, limit: int = 4) -> None:
    """Show the tail of resumed history so the user sees what was restored.

    Note: Agent's built-in summarizer (mini_agent/agent.py) collapses each
    round of assistant+tool execution into a message with role="user" and
    content prefixed by "[Assistant Execution Summary]". We detect that
    prefix here and render it as an assistant turn for readability.
    """
    SUMMARY_PREFIX = "[Assistant Execution Summary]"

    def _effective_role(m) -> str:
        if m.role == "user" and isinstance(m.content, str) and m.content.startswith(SUMMARY_PREFIX):
            return "assistant_summary"
        return m.role

    dialog = [
        m for m in agent.messages
        if _effective_role(m) in ("user", "assistant", "assistant_summary")
        and m.content
    ]
    if not dialog:
        return
    tail = dialog[-limit:]
    print(f"{C.DIM}--- 上次对话（最近 {len(tail)} 条）---{C.RESET}")
    for m in tail:
        role = _effective_role(m)
        content = m.content if isinstance(m.content, str) else str(m.content)
        if role == "user":
            tag = f"{C.BLUE}你{C.RESET}"
        elif role == "assistant":
            tag = f"{C.MAGENTA}助手{C.RESET}"
        else:  # assistant_summary
            tag = f"{C.MAGENTA}助手{C.DIM}(摘要){C.RESET}"
            content = content[len(SUMMARY_PREFIX):].lstrip("\n")
        # one-line preview
        first_line = content.splitlines()[0] if content else ""
        if len(first_line) > 160:
            first_line = first_line[:160] + "…"
        print(f"{tag}：{first_line}")
    print(f"{C.DIM}--- 续接开始 ---{C.RESET}\n")


def pick_session_id(argv: list[str]) -> str:
    if len(argv) > 1 and not argv[1].startswith("-"):
        return argv[1]
    env_sid = os.getenv("MINI_AGENT_SESSION_ID", "").strip()
    return env_sid or "default"


async def handle_slash(cmd: str, agent: Agent, store: JsonFileSessionStore) -> Agent | None:
    """Run an in-chat slash command. Returns a possibly-new Agent instance."""
    parts = cmd.split(maxsplit=1)
    op = parts[0].lower()

    if op == "/sessions":
        ids = await store.list_sessions()
        if not ids:
            print(f"{C.DIM}(no stored sessions){C.RESET}")
        else:
            print(f"{C.BOLD}Stored sessions:{C.RESET}")
            for sid in ids:
                marker = " ← current" if sid == agent.session_id else ""
                print(f"  • {sid}{marker}")
        return agent

    if op == "/show":
        for i, m in enumerate(agent.messages):
            content = m.content if isinstance(m.content, str) else str(m.content)
            is_summary = (
                m.role == "user"
                and isinstance(m.content, str)
                and m.content.startswith("[Assistant Execution Summary]")
            )
            role_label = "asst-sum" if is_summary else m.role
            if len(content) > 200:
                content = content[:200] + "…"
            tc = f" +{len(m.tool_calls)}tool_calls" if m.tool_calls else ""
            print(f"{C.DIM}[{i:02d}] {role_label:9s}{tc}{C.RESET} {content}")
        return agent

    if op == "/delete":
        if len(parts) < 2:
            print(f"{C.RED}用法：/delete <session_id>{C.RESET}")
            return agent
        target = parts[1].strip()
        await store.delete(target)
        print(f"{C.GREEN}✓ deleted session '{target}'{C.RESET}")
        return agent

    if op == "/resume":
        if len(parts) < 2:
            print(f"{C.RED}用法：/resume <session_id>{C.RESET}")
            return agent
        target = parts[1].strip()
        # save current first (best effort)
        await agent._snapshot()
        new_agent = build_agent(target, store)
        resumed = await new_agent.load_session()
        print(
            f"{C.GREEN}✓ switched to '{target}'{C.RESET} "
            f"({'resumed' if resumed else 'new'})"
        )
        if resumed:
            print_recent_history(new_agent)
        return new_agent

    if op == "/new":
        target = parts[1].strip() if len(parts) > 1 else agent.session_id
        await store.delete(target)
        new_agent = build_agent(target, store)
        print(f"{C.GREEN}✓ started new session '{target}'{C.RESET}")
        return new_agent

    print(f"{C.RED}未知命令：{op}{C.RESET}")
    return agent


# --------------------------------------------------------------------------- #
# main loop
# --------------------------------------------------------------------------- #
async def main() -> None:
    session_id = pick_session_id(sys.argv)
    SESSIONS_ROOT.mkdir(parents=True, exist_ok=True)
    store = JsonFileSessionStore(root=SESSIONS_ROOT)

    agent = build_agent(session_id, store)
    resumed = await agent.load_session()
    print_banner(session_id, resumed, agent)
    if resumed:
        print_recent_history(agent)

    while True:
        try:
            user_input = input(f"{C.BOLD}你：{C.RESET}").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue

        # slash commands
        if user_input.startswith("/"):
            low = user_input.lower()
            if low in ("/bye", "/exit", "/quit"):
                break
            next_agent = await handle_slash(user_input, agent, store)
            if next_agent is not None:
                agent = next_agent
            continue

        # normal chat turn
        agent.add_user_message(user_input)
        cancel_event = asyncio.Event()
        try:
            result = await agent.run(cancel_event=cancel_event)
            print(f"\n{C.GREEN}✓ done{C.RESET} (messages now: {len(agent.messages)})\n")
        except KeyboardInterrupt:
            # Allow graceful cancel; the agent persists state at each step
            # boundary so the next launch resumes cleanly.
            cancel_event.set()
            print(f"\n{C.YELLOW}⏹ cancelled; state saved — next run will resume.{C.RESET}\n")
        except Exception as e:
            print(f"\n{C.RED}✗ error: {e}{C.RESET}\n")

    # final bye snapshot (belt & suspenders)
    await agent._snapshot()
    print(
        f"{C.DIM}session '{agent.session_id}' saved → "
        f"{SESSIONS_ROOT / (agent.session_id + '.json')}{C.RESET}"
    )
    print(f"{C.GREEN}👋 再见！下次用同一 session_id 启动即可继续。{C.RESET}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass