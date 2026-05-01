"""Example 11: Orchestrator-Worker multi-agent collaboration (Local Qwen).

Demonstrates a multi-agent system where:
- An Orchestrator decomposes a complex task via the `plan_tasks` tool
- A Dispatcher fans out subtasks to multiple Worker Agents in parallel
  using `asyncio.gather` with a concurrency-limiting Semaphore
- The Orchestrator synthesizes the worker outputs into a final answer

⚠️  This demo targets a LOCAL Qwen model exposed via OpenAI-compatible HTTP API.
    Therefore we use `LocalQwenClient` instead of the default `LLMClient`
    (which assumes Anthropic protocol -> would 404 on /v1/messages).

Run:
    python examples/11_multi_agent_demo.py
"""

import asyncio
import os
from pathlib import Path

# 🔥 加载 .env 环境变量（提交GitHub安全）
from dotenv import load_dotenv

from mini_agent import OrchestratorAgent, WorkerAgent
from mini_agent.llm.local_qwen_client import LocalQwenClient
from mini_agent.tools import BashTool, ReadTool, WriteTool

load_dotenv()  # 自动读取项目根目录的 .env 文件


# ======================
# 从 .env 安全加载
# ======================
LLM_API_KEY = os.getenv("LOCAL_MODEL_API_KEY", "EMPTY").strip() or "EMPTY"
LLM_BASE_URL = os.getenv("API_LLM_BASE_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "pre-qwen35-35B-A3B").strip()

# 32B 大模型推理慢，给单次推理留 3 分钟
LLM_TIMEOUT = 180


def build_llm() -> LocalQwenClient:
    """构造与本地 Qwen 模型对话的客户端（OpenAI 协议）。"""
    if not LLM_BASE_URL:
        raise RuntimeError(
            "未配置 API_LLM_BASE_URL，请在项目根目录 .env 中设置本地模型地址，"
            "例如：API_LLM_BASE_URL=http://127.0.0.1:8000/v1"
        )
    print(
        f"🔧 LLM Config -> base={LLM_BASE_URL}  model={LLM_MODEL}  "
        f"key={'<set>' if LLM_API_KEY and LLM_API_KEY != 'EMPTY' else '<empty>'}"
    )
    return LocalQwenClient(
        api_key=LLM_API_KEY,
        api_base=LLM_BASE_URL,
        model=LLM_MODEL,
        timeout=LLM_TIMEOUT,
    )


async def main() -> None:
    # 1. 构造共享的 LLM 客户端
    llm = build_llm()

    # 2. 使用固定 workspace（持久化，便于查看产物）
    ws = "/Users/gechunfa1/Documents/ai-code/Mini-Agent/examples/workspace"
    Path(ws).mkdir(parents=True, exist_ok=True)
    print(f"📁 Workspace: {ws}\n")

    # 3. Worker 工厂：每个 worker 独立 Agent + 独立工具实例（隔离上下文）
    def make_worker(worker_id: str) -> WorkerAgent:
        return WorkerAgent(
            worker_id=worker_id,
            llm_client=llm,
            tools=[
                ReadTool(workspace_dir=ws),
                WriteTool(workspace_dir=ws),
                BashTool(),
            ],
            workspace_dir=ws,
            max_steps=10,
        )

    # 4. 构造 Orchestrator
    orch = OrchestratorAgent(
        llm_client=llm,
        worker_factory=make_worker,
        max_workers=3,         # 并发上限（避免本地模型 OOM / 抖动）
        workspace_dir=ws,
    )

    # 5. 主任务（天然可并行的三段式）
    main_task = """
    请帮我准备一份《Python 异步编程入门》学习材料，包含三部分（请并行处理）：
    1) 写出 asyncio 的 5 个核心概念，并保存为 concepts.md
    2) 写一个能并发请求 3 个 URL 的示例代码（使用 aiohttp），保存为 demo.py
    3) 给出 3 道入门练习题（含答案要点），保存为 exercises.md
    """

    # 6. 跑！
    result = await orch.run(main_task)

    # 7. 输出结果
    print("\n========= 最终回答 =========")
    print(result["final_answer"])

    print("\n========= 子任务追踪 =========")
    for st in result["subtasks"]:
        print(f"- [{st['status']}] {st['description'][:80]}")

    print("\n========= Workspace 文件 =========")
    for p in sorted(Path(ws).iterdir()):
        print(f"  {p.name}  ({p.stat().st_size} B)")


if __name__ == "__main__":
    asyncio.run(main())