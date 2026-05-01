"""流式聊天机器人 —— 真正的逐字打印（token-by-token streaming）

本示例与 09_chat_bot_qwen_local.py 的区别：
    • 使用 LocalQwenClient.generate_stream() 的异步流
    • example 层自己消费增量 chunk 并逐字 print(..., flush=True)
    • 完整处理 agent 循环：流式 LLM → 工具调用 → 再流式 LLM → ...
    • 支持 Ctrl+C / ESC 取消

⚠️ 本脚本会对 Agent 的调试 print 做一层"静音"，避免运行时把 message
   history 整段 JSON dump 出来污染流式输出（问题根源在 agent._summarize_messages
   中遗留了大段 print，改 example 最小侵入地静音即可）。
"""

import asyncio
import builtins
import json
import logging
import os
import sys
import termios
import tty
from asyncio.exceptions import TimeoutError
from select import select
from time import perf_counter

from dotenv import load_dotenv

load_dotenv()

from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient
from mini_agent.schema import FunctionCall, Message, ToolCall
from mini_agent.statistics_wrapper import ToolStatsTracker, wrap_tools_with_statistics
from mini_agent.tools.bash_tool import BashKillTool, BashOutputTool, BashTool
from mini_agent.tools.file_tools import EditTool, ReadTool, WriteTool
from mini_agent.tools.note_tool import RecallNoteTool, SessionNoteTool


# =====================================================================
# 屏蔽 Agent 内部"调试级"的冗长 print（message history dump 等）
# 只过滤特征字符串，不影响步骤框、工具调用、错误、摘要状态等必要输出。
# =====================================================================
_ORIG_PRINT = builtins.print
_NOISY_PREFIXES = (
    "step:",                 # step:0, msg:..., api_total_tokens:..., tool_list:...
    "run_start_time:",
    "✓ before Summary completed",
    "✓ after Summary completed",
)


def _quiet_print(*args, **kwargs):
    if args:
        first = str(args[0])
        for noise in _NOISY_PREFIXES:
            if noise in first:
                return  # 静音
    _ORIG_PRINT(*args, **kwargs)


builtins.print = _quiet_print

# ======================
# 从 .env 安全加载
# ======================
LLM_API_KEY = os.getenv("LOCAL_MODEL_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("API_LLM_BASE_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "pre-qwen35-35B-A3B").strip()

logging.basicConfig(level=logging.WARNING)  # 示例中减少 info 日志干扰


class Colors:
    """终端颜色定义"""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_CYAN = "\033[96m"


# =====================================================================
# 1. 取消监听：Ctrl+C / ESC
# =====================================================================
def setup_terminal():
    """把 stdin 切到 raw 模式，便于单键捕获"""
    try:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)  # cbreak 比 raw 友好，不吞换行
        except Exception:
            pass
        return old
    except Exception:
        return None


def restore_terminal(old_settings):
    if old_settings is None:
        return
    try:
        termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_settings)
    except Exception:
        pass


def read_key_nonblocking() -> bytes:
    """非阻塞读一个字节"""
    try:
        fd = sys.stdin.fileno()
        rlist, _, _ = select([fd], [], [], 0)
        if rlist:
            return os.read(fd, 1)
    except Exception:
        pass
    return b""


async def cancel_listener(cancel_event: asyncio.Event):
    """后台监听 Ctrl+C / ESC，按下即 set(cancel_event)"""
    old = setup_terminal()
    try:
        while not cancel_event.is_set():
            key = read_key_nonblocking()
            if key == b"\x03":  # Ctrl+C
                print(f"\n{Colors.BRIGHT_RED}⌨️  收到 Ctrl+C，请求取消...{Colors.RESET}")
                cancel_event.set()
                break
            if key == b"\x1b":  # ESC
                print(f"\n{Colors.BRIGHT_RED}⌨️  收到 ESC，请求取消...{Colors.RESET}")
                cancel_event.set()
                break
            await asyncio.sleep(0.02)
    finally:
        restore_terminal(old)


# =====================================================================
# 2. 流式运行一步：调 generate_stream，逐字打印思考/正文，聚合 tool_calls
# =====================================================================
async def stream_one_step(
    agent: Agent,
    cancel_event: asyncio.Event,
) -> tuple[str, str, list[ToolCall] | None, str | None]:
    """
    消费 LLM 流式输出，**逐字**打印到终端。

    Returns:
        (content, thinking, tool_calls, finish_reason)
    """
    tools_list = list(agent.tools.values())

    printed_think = 0  # 已经打印的 thinking 字符数
    printed_content = 0  # 已经打印的 content 字符数
    thinking_header_shown = False
    assistant_header_shown = False

    content = ""
    thinking = ""
    tool_calls: list[ToolCall] | None = None
    finish_reason: str | None = None

    # tool_calls 增量聚合容器：按 index 聚合 name / arguments 片段
    tc_buffer: dict[int, dict] = {}

    async for snapshot, chunk, choice in agent.llm.generate_stream(
        messages=agent.messages, tools=tools_list
    ):
        # ---- 取消检查：一旦按下 Esc/Ctrl+C，立即停止消费 ----
        if cancel_event.is_set():
            print(f"\n{Colors.BRIGHT_YELLOW}⏹️  流式输出被取消{Colors.RESET}")
            break

        # ---- 思考流逐字打印 ----
        if snapshot.thinking and len(snapshot.thinking) > printed_think:
            if not thinking_header_shown:
                _ORIG_PRINT(
                    f"\n{Colors.BOLD}{Colors.MAGENTA}🧠 Thinking:{Colors.RESET}"
                )
                thinking_header_shown = True
            delta = snapshot.thinking[printed_think:]
            sys.stdout.write(f"{Colors.DIM}{delta}{Colors.RESET}")
            sys.stdout.flush()
            printed_think = len(snapshot.thinking)
            thinking = snapshot.thinking

        # ---- 正文流逐字打印 ----
        if snapshot.content and len(snapshot.content) > printed_content:
            if not assistant_header_shown:
                # 正文开始前换行一下（如果刚打印过思考）
                if thinking_header_shown:
                    sys.stdout.write("\n")
                sys.stdout.write(
                    f"{Colors.BOLD}{Colors.BRIGHT_BLUE}🤖 Assistant:{Colors.RESET} "
                )
                sys.stdout.flush()
                assistant_header_shown = True
            delta = snapshot.content[printed_content:]
            sys.stdout.write(delta)
            sys.stdout.flush()
            printed_content = len(snapshot.content)
            content = snapshot.content

        # 让出事件循环一次，让下一个 chunk 及时被消费，避免 SDK 缓冲聚合
        await asyncio.sleep(0)

        # ---- 工具调用增量聚合（OpenAI 协议按 index 分片） ----
        if chunk is not None:
            try:
                delta = choice.delta
                if getattr(delta, "tool_calls", None):
                    for tc in delta.tool_calls:
                        idx = tc.index
                        slot = tc_buffer.setdefault(
                            idx, {"id": "", "name": "", "arguments": ""}
                        )
                        if tc.id:
                            slot["id"] = tc.id
                        fn = getattr(tc, "function", None)
                        if fn is not None:
                            if getattr(fn, "name", None):
                                slot["name"] += fn.name
                            if getattr(fn, "arguments", None):
                                slot["arguments"] += fn.arguments
            except Exception:
                # 某些 chunk 可能没有 delta 字段（如最后一块只带 usage），忽略
                pass

        # ---- finish_reason ----
        if snapshot.finish_reason and snapshot.finish_reason not in ("continue", None):
            finish_reason = snapshot.finish_reason

        # ---- API 上报 token 使用 ----
        if snapshot.usage:
            agent.api_total_tokens = snapshot.usage.total_tokens

    # 换行收尾，让后续日志另起一行
    if assistant_header_shown or thinking_header_shown:
        sys.stdout.write("\n")
        sys.stdout.flush()

    # ---- 把聚合好的 tool_calls 转成标准 ToolCall 列表 ----
    if tc_buffer:
        tool_calls = []
        for idx in sorted(tc_buffer.keys()):
            slot = tc_buffer[idx]
            try:
                args = json.loads(slot["arguments"]) if slot["arguments"] else {}
            except json.JSONDecodeError:
                args = {"_raw": slot["arguments"]}
            tool_calls.append(
                ToolCall(
                    id=slot["id"] or f"call_{idx}",
                    type="function",
                    function=FunctionCall(name=slot["name"], arguments=args),
                )
            )

    return content, thinking, tool_calls, finish_reason


# =====================================================================
# 3. 一整轮 Agent 执行：流式 → 工具 → 流式 → ... 直到无 tool_calls
# =====================================================================
async def run_agent_streaming(agent: Agent, cancel_event: asyncio.Event) -> str:
    """手动实现的流式 agent 循环，替代 agent.run() / agent.run_stream()"""
    agent.logger.start_new_run()

    step = 0
    run_start = perf_counter()

    while step < agent.max_steps:
        if cancel_event.is_set():
            agent._cleanup_incomplete_messages()
            return "Task cancelled by user."

        # 上下文摘要（复用 Agent 内已有机制）
        await agent._summarize_messages()

        step_start = perf_counter()

        # 步骤框
        print(
            f"\n{Colors.DIM}╭─────────────────────────────────────╮{Colors.RESET}"
        )
        print(
            f"{Colors.DIM}│{Colors.RESET} "
            f"{Colors.BOLD}{Colors.BRIGHT_CYAN}💭 Step {step + 1}/{agent.max_steps}"
            f"{Colors.RESET}"
        )
        print(
            f"{Colors.DIM}╰─────────────────────────────────────╯{Colors.RESET}"
        )

        agent.logger.log_request(messages=agent.messages, tools=list(agent.tools.values()))

        # ---- 流式拿回一次 LLM 响应 ----
        try:
            content, thinking, tool_calls, finish_reason = await stream_one_step(
                agent, cancel_event
            )
        except Exception as e:
            import traceback

            traceback.print_exc()
            return f"LLM streaming failed: {e}"

        if cancel_event.is_set():
            agent._cleanup_incomplete_messages()
            return "Task cancelled by user."

        # 写入 history
        agent.messages.append(
            Message(
                role="assistant",
                content=content,
                thinking=thinking or None,
                tool_calls=tool_calls,
            )
        )
        agent.logger.log_response(
            content=content,
            thinking=thinking,
            tool_calls=tool_calls,
            finish_reason=finish_reason,
        )

        # ---- 没有工具调用 = 任务结束 ----
        if not tool_calls:
            total = perf_counter() - run_start
            step_elapsed = perf_counter() - step_start
            print(
                f"\n{Colors.DIM}⏱️  Step {step + 1} done in "
                f"{step_elapsed:.2f}s (total: {total:.2f}s){Colors.RESET}"
            )
            return content

        # ---- 有工具调用：依次执行 ----
        for tool_call in tool_calls:
            if cancel_event.is_set():
                agent._cleanup_incomplete_messages()
                return "Task cancelled by user."

            name = tool_call.function.name
            args = tool_call.function.arguments

            print(
                f"\n{Colors.BRIGHT_YELLOW}🔧 Tool Call:{Colors.RESET} "
                f"{Colors.BOLD}{Colors.CYAN}{name}{Colors.RESET}"
            )
            truncated = {
                k: (str(v)[:200] + "...") if len(str(v)) > 200 else v
                for k, v in args.items()
            }
            print(f"{Colors.DIM}   Arguments:{Colors.RESET}")
            for line in json.dumps(truncated, indent=2, ensure_ascii=False).split("\n"):
                print(f"   {Colors.DIM}{line}{Colors.RESET}")

            if name not in agent.tools:
                ok, result_content, err = False, "", f"Unknown tool: {name}"
            else:
                try:
                    r = await agent.tools[name].execute(**args)
                    ok = r.success
                    result_content = r.content if r.success else ""
                    err = r.error if not r.success else None
                except Exception as e:
                    import traceback

                    ok = False
                    result_content = ""
                    err = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"

            agent.logger.log_tool_result(
                tool_name=name,
                arguments=args,
                result_success=ok,
                result_content=result_content if ok else None,
                result_error=err if not ok else None,
            )

            if ok:
                preview = result_content if len(result_content) <= 300 else result_content[:300] + "..."
                print(f"{Colors.BRIGHT_GREEN}✓ Result:{Colors.RESET} {preview}")
            else:
                print(f"{Colors.BRIGHT_RED}✗ Error:{Colors.RESET} {Colors.RED}{err}{Colors.RESET}")

            agent.messages.append(
                Message(
                    role="tool",
                    content=result_content if ok else f"Error: {err}",
                    tool_call_id=tool_call.id,
                    name=name,
                )
            )

        step_elapsed = perf_counter() - step_start
        total = perf_counter() - run_start
        print(
            f"\n{Colors.DIM}⏱️  Step {step + 1} done in "
            f"{step_elapsed:.2f}s (total: {total:.2f}s){Colors.RESET}"
        )
        step += 1

    return f"Task couldn't be completed after {agent.max_steps} steps."


# =====================================================================
# 4. 主入口：聊天循环
# =====================================================================
async def chatbot_stream():
    system_prompt = """
你是专业 AI 助手。可生成文件、执行命令。

## 可用技能
你可以使用专业技能来执行特定任务。每个技能提供专家级的任务指导。
当你需要使用某个技能时，调用 `get_skill` 工具获取完整的指导内容。
"""

    llm = LocalQwenClient(
        api_key=LLM_API_KEY,
        api_base=LLM_BASE_URL,
        model=LLM_MODEL,
        timeout=180,
    )

    # ======================================================================
    # 🔒 关键补丁：本地 Qwen 服务硬上限 32K tokens
    #
    # 内置 `_trim_messages_to_token_limit()` 的问题：
    #   1) 只 tokenize `content`，忽略 `tool_calls` 的 JSON arguments；
    #   2) 没有"保留原始 user 消息"的逻辑 → 一条超大 tool 结果就能把 user 挤掉，
    #      导致 Qwen 返回 "No user query found in messages."；
    #   3) 不会对单条超大消息做截断（比如 read_file 一次性返回 40K tokens）。
    #
    # 这里用一个更健壮的裁剪器取代之，规则：
    #   • system 永远保留
    #   • 第一条 user（原始任务）永远保留
    #   • 单条超大消息自动截断 content 到 MAX_PER_MSG_TOKENS
    #   • 倒序回填剩余预算，并保持 assistant(tool_calls) ↔ tool 配对
    # ======================================================================
    llm.INPUT_LIMIT_TOKENS = 26000
    llm.OUTPUT_RESERVE_TOKENS = 4000
    MAX_PER_MSG_TOKENS = 8000  # 任何单条消息不超过 8K tokens，超出截断

    import tiktoken as _tt

    _enc = _tt.get_encoding("cl100k_base")

    def _count(s) -> int:
        if s is None:
            return 0
        return len(_enc.encode(s if isinstance(s, str) else str(s)))

    def _msg_tokens(m: dict) -> int:
        t = 4  # 元数据 overhead
        t += _count(m.get("content") or "")
        if m.get("tool_calls"):
            t += _count(json.dumps(m["tool_calls"], ensure_ascii=False))
        return t

    def _truncate_huge(m: dict) -> dict:
        """单条消息超大 → 截断 content，保留头 + 尾"""
        c = m.get("content") or ""
        if not c or not isinstance(c, str):
            return m
        toks = _enc.encode(c)
        if len(toks) <= MAX_PER_MSG_TOKENS:
            return m
        head = _enc.decode(toks[: MAX_PER_MSG_TOKENS // 2])
        tail = _enc.decode(toks[-MAX_PER_MSG_TOKENS // 2 :])
        new = dict(m)
        new["content"] = (
            f"{head}\n\n[... truncated {len(toks) - MAX_PER_MSG_TOKENS} tokens ...]\n\n{tail}"
        )
        return new

    def _smart_trim(api_messages: list) -> list:
        if not api_messages:
            return []

        # 1) 先对每条做"单条截断"，防止某一条吃光预算
        msgs = [_truncate_huge(m) for m in api_messages]

        # 2) 分组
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

        budget = llm.INPUT_LIMIT_TOKENS
        used = 0
        if system_msg:
            used += _msg_tokens(system_msg)
        if first_user:
            used += _msg_tokens(first_user)

        # 3) 从最新向旧回填，保持 assistant(tool_calls) ↔ tool 配对
        kept_rev: list[dict] = []
        i = len(rest) - 1
        while i >= 0:
            m = rest[i]

            # tool 消息不能独立保留，必须配对前面的 assistant(tool_calls)
            if m["role"] == "tool":
                # 向前找对应的 assistant(tool_calls)
                tcid = m.get("tool_call_id")
                pair_idx = -1
                for j in range(i - 1, -1, -1):
                    a = rest[j]
                    if a["role"] == "assistant" and a.get("tool_calls"):
                        if any(
                            tc.get("id") == tcid for tc in a["tool_calls"]
                        ):
                            pair_idx = j
                            break
                if pair_idx == -1:
                    # 找不到配对，直接跳过这条 tool
                    i -= 1
                    continue
                # 收集 assistant 到 i 之间的所有 tool（多工具并行调用的情况）
                group = rest[pair_idx : i + 1]
                group_tok = sum(_msg_tokens(x) for x in group)
                if used + group_tok > budget:
                    break
                # 整组加入
                for x in reversed(group):
                    kept_rev.append(x)
                used += group_tok
                i = pair_idx - 1
                continue

            # 普通 assistant / user
            tok = _msg_tokens(m)
            if used + tok > budget:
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

        logger = logging.getLogger(__name__)
        logger.info(
            f"📉 smart trim: {len(api_messages)} → {len(final)} msgs, ~{used}/{budget} tokens"
        )
        return final

    _orig_make_api_request = llm._make_api_request
    _orig_make_stream_request = llm._make_stream_request

    async def _safe_make_api_request(api_messages, tools=None, stream=False):
        api_messages = _smart_trim(api_messages)
        return await _orig_make_api_request(api_messages, tools, stream=stream)

    async def _safe_make_stream_request(api_messages, tools=None):
        api_messages = _smart_trim(api_messages)
        async for chunk, choice in _orig_make_stream_request(api_messages, tools):
            yield chunk, choice

    llm._make_api_request = _safe_make_api_request
    llm._make_stream_request = _safe_make_stream_request

    stats = ToolStatsTracker(
        auto_save=True, save_path="examples/tool_stats_chatbot_stream.json"
    )
    tools = wrap_tools_with_statistics(
        tools=[
            BashTool(),
            BashOutputTool(),
            BashKillTool(),
            ReadTool(),
            WriteTool(),
            EditTool(),
            SessionNoteTool(),
            RecallNoteTool(
                memory_file=
                "/Users/gechunfa1/Documents/ai-code/Mini-Agent/examples/workspace/agent_memory.json"
            ),
        ],
        tracker=stats,
    )

    agent = Agent(
        llm_client=llm,
        tools=tools,
        max_steps=100,
        system_prompt=system_prompt,
        workspace_dir="./workspace",
    )

    # 放宽 token 触发摘要的阈值，避免聊几步就被截断 / 反复摘要
    # Qwen 32K 上下文，给输入预留 ~28K；实际 Agent.token_limit 控制"多大触发摘要"
    agent.token_limit = 20000         # 更早触发摘要，留给工具结果足够空间
    agent.HARD_TOKEN_LIMIT = 26000    # 与 client.INPUT_LIMIT_TOKENS 保持一致

    print(f"{Colors.GREEN}✅ 流式聊天机器人已启动（逐字输出）{Colors.RESET}")
    print(f"{Colors.GREEN}👉 输入消息开始，/bye 退出{Colors.RESET}")
    print(f"{Colors.DIM}   • 回答逐字打印，Thinking 内容也流式显示{Colors.RESET}")
    print(f"{Colors.DIM}   • 任务执行过程中按 Ctrl+C 或 ESC 可取消当前任务{Colors.RESET}\n")

    try:
        while True:
            try:
                user_input = input("你：").strip()
            except EOFError:
                break

            if user_input.lower() in ("/bye", "bye", "退出", "结束"):
                print(f"\n{Colors.GREEN}👋 再见！{Colors.RESET}")
                break
            if not user_input:
                continue

            # 每一轮新任务都重建 cancel_event + 监听协程
            cancel_event = asyncio.Event()
            agent.cancel_event = cancel_event
            listener = asyncio.create_task(cancel_listener(cancel_event))

            agent.add_user_message(user_input)
            print(f"\n{Colors.CYAN}🤖 思考中（按 Ctrl+C / ESC 可取消）...{Colors.RESET}")

            try:
                result = await asyncio.wait_for(
                    run_agent_streaming(agent, cancel_event),
                    timeout=600,
                )
                if cancel_event.is_set():
                    print(f"\n{Colors.YELLOW}⏹️  任务已取消{Colors.RESET}\n")
                else:
                    print(f"\n{Colors.GREEN}✅ 任务完成{Colors.RESET}\n")
            except TimeoutError:
                print(f"\n{Colors.RED}❌ 超时{Colors.RESET}")
            except Exception as e:
                import traceback

                print(f"\n{Colors.RED}❌ 错误: {e}{Colors.RESET}")
                traceback.print_exc()
            finally:
                cancel_event.set()  # 结束本轮监听
                listener.cancel()
                try:
                    await listener
                except (asyncio.CancelledError, Exception):
                    pass

    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}⚠️  收到 Ctrl+C，退出{Colors.RESET}")
    finally:
        print(f"\n{Colors.BRIGHT_CYAN}{'━' * 55}{Colors.RESET}")
        print(f"{Colors.BOLD}📊 会话统计{Colors.RESET}")
        print(f"{Colors.BRIGHT_CYAN}{'━' * 55}{Colors.RESET}")
        stats.print_report(show_records=True)


if __name__ == "__main__":
    asyncio.run(chatbot_stream())