"""Multi-Agent Orchestrator-Worker collaboration framework.

Architecture:
    User -> Orchestrator (decomposes via plan_tasks tool)
         -> Dispatcher (asyncio.gather + Semaphore)
         -> Worker1 / Worker2 / WorkerN (parallel, isolated Agent)
         -> aggregate -> Orchestrator (synthesizes) -> User

This module reuses the existing `Agent` / `Tool` / `LLMClient` infrastructure
without modifying any existing code.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .agent import Agent, Colors
from .llm import LLMClient
from .tools.base import Tool, ToolResult


# ---------- 1. Data structures ----------

@dataclass
class SubTask:
    """A single decomposed subtask."""

    id: str
    description: str
    expected_output: str = ""
    status: str = "pending"        # pending | running | done | failed
    result: Optional[str] = None
    error: Optional[str] = None


@dataclass
class Blackboard:
    """Shared state board - concurrency-safe via asyncio.Lock."""

    main_task: str = ""
    subtasks: dict[str, SubTask] = field(default_factory=dict)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def add(self, task: SubTask) -> None:
        async with self._lock:
            self.subtasks[task.id] = task

    async def update(self, task_id: str, **kwargs) -> None:
        async with self._lock:
            if task_id in self.subtasks:
                for k, v in kwargs.items():
                    setattr(self.subtasks[task_id], k, v)

    def snapshot(self) -> list[dict]:
        return [
            {
                "id": t.id,
                "desc": t.description,
                "status": t.status,
                "result": (t.result or "")[:200],
                "error": t.error,
            }
            for t in self.subtasks.values()
        ]


# ---------- 2. plan_tasks tool used by the Orchestrator's planner LLM ----------

class PlanTasksTool(Tool):
    """Tool the Orchestrator LLM calls exactly once to emit a structured subtask list.

    Why a tool? Forcing a function call is far more reliable than asking the LLM
    to emit JSON text and parsing it ourselves.
    """

    def __init__(self, holder: dict):
        self._holder = holder

    @property
    def name(self) -> str:
        return "plan_tasks"

    @property
    def description(self) -> str:
        return (
            "Decompose the main task into independent, parallelizable subtasks. "
            "Each subtask must be self-contained and runnable by a worker agent "
            "without depending on other subtasks' outputs. Call this tool exactly ONCE."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "subtasks": {
                    "type": "array",
                    "description": "List of independent subtasks",
                    "items": {
                        "type": "object",
                        "properties": {
                            "description": {
                                "type": "string",
                                "description": "Clear, self-contained instruction for one worker",
                            },
                            "expected_output": {
                                "type": "string",
                                "description": "What the worker should return",
                            },
                        },
                        "required": ["description"],
                    },
                }
            },
            "required": ["subtasks"],
        }

    async def execute(self, subtasks: list[dict]) -> ToolResult:
        tasks: list[SubTask] = []
        for st in subtasks:
            tasks.append(
                SubTask(
                    id=f"st_{uuid.uuid4().hex[:6]}",
                    description=st["description"],
                    expected_output=st.get("expected_output", ""),
                )
            )
        self._holder["subtasks"] = tasks
        return ToolResult(
            success=True,
            content=f"Plan accepted. {len(tasks)} subtasks scheduled for parallel execution.",
        )


# ---------- 3. Worker Agent ----------

WORKER_SYSTEM_PROMPT = """You are a Worker Agent in a multi-agent system.
You will receive ONE focused subtask. Use the available tools to complete it.
Return a concise, factual result. Do not ask the user questions.
When finished, output the final answer as plain text without any further tool call.
"""


class WorkerAgent:
    """Wraps an `Agent` to execute a single subtask in isolation."""

    def __init__(
        self,
        worker_id: str,
        llm_client: LLMClient,
        tools: list[Tool],
        workspace_dir: str = "./workspace",
        max_steps: int = 15,
        system_prompt: Optional[str] = None,
    ):
        self.worker_id = worker_id
        self.agent = Agent(
            llm_client=llm_client,
            system_prompt=system_prompt or WORKER_SYSTEM_PROMPT,
            tools=tools,
            max_steps=max_steps,
            workspace_dir=workspace_dir,
        )

    async def run(self, subtask: SubTask) -> SubTask:
        prompt = (
            f"Subtask: {subtask.description}\n"
            f"Expected output: {subtask.expected_output or '(free-form)'}\n"
            f"Please complete it now."
        )
        print(
            f"\n{Colors.BRIGHT_MAGENTA}🛠  [{self.worker_id}] 启动子任务: "
            f"{subtask.description[:60]}...{Colors.RESET}"
        )
        try:
            self.agent.add_user_message(prompt)
            result = await self.agent.run()
            subtask.status = "done"
            subtask.result = result
            print(
                f"{Colors.BRIGHT_GREEN}✅ [{self.worker_id}] 子任务完成{Colors.RESET}"
            )
        except Exception as e:
            subtask.status = "failed"
            subtask.error = str(e)
            print(
                f"{Colors.BRIGHT_RED}❌ [{self.worker_id}] 失败: {e}{Colors.RESET}"
            )
        return subtask


# ---------- 4. Orchestrator Agent ----------

ORCHESTRATOR_PLANNER_PROMPT = """You are an Orchestrator Agent.
Your job: decompose the user's main task into a set of INDEPENDENT, PARALLELIZABLE
subtasks, then call the `plan_tasks` tool exactly ONCE with the list.

Rules:
- Each subtask MUST be runnable independently (no dependency on other subtasks' outputs).
- Prefer 2-5 subtasks. Avoid trivial splits.
- Each subtask description should be self-contained and clear enough for a worker.
- After calling plan_tasks, stop. Do NOT execute the subtasks yourself.
"""

ORCHESTRATOR_SYNTHESIZER_PROMPT = """You are an Orchestrator Agent finalizing results.
Given the original user task and a list of subtask results from worker agents,
produce ONE coherent, high-quality final answer for the user.
Be concise, integrate insights, and resolve any conflicts. Output plain text.
"""


class OrchestratorAgent:
    """Three-phase pipeline: plan -> dispatch -> synthesize."""

    def __init__(
        self,
        llm_client: LLMClient,
        worker_factory: Callable[[str], WorkerAgent],
        max_workers: int = 5,
        workspace_dir: str = "./workspace",
        planner_prompt: Optional[str] = None,
        synthesizer_prompt: Optional[str] = None,
    ):
        self.llm = llm_client
        self.worker_factory = worker_factory
        self.max_workers = max_workers
        self.workspace_dir = workspace_dir
        self.planner_prompt = planner_prompt or ORCHESTRATOR_PLANNER_PROMPT
        self.synthesizer_prompt = synthesizer_prompt or ORCHESTRATOR_SYNTHESIZER_PROMPT
        self.blackboard = Blackboard()

    # ---- Phase 1: decompose ----
    async def _plan(self, main_task: str) -> list[SubTask]:
        holder: dict = {"subtasks": []}
        planner = Agent(
            llm_client=self.llm,
            system_prompt=self.planner_prompt,
            tools=[PlanTasksTool(holder)],
            max_steps=3,
            workspace_dir=self.workspace_dir,
        )
        planner.add_user_message(f"Main task:\n{main_task}")
        await planner.run()

        subtasks: list[SubTask] = holder["subtasks"]
        if not subtasks:
            # Fallback: treat the entire task as a single subtask
            subtasks = [
                SubTask(
                    id=f"st_{uuid.uuid4().hex[:6]}",
                    description=main_task,
                    expected_output="",
                )
            ]
        return subtasks[: self.max_workers]

    # ---- Phase 2: parallel dispatch ----
    async def _dispatch(self, subtasks: list[SubTask]) -> list[SubTask]:
        sem = asyncio.Semaphore(self.max_workers)

        async def _run_one(st: SubTask, idx: int) -> SubTask:
            async with sem:
                worker = self.worker_factory(f"worker-{idx + 1}")
                await self.blackboard.update(st.id, status="running")
                done = await worker.run(st)
                await self.blackboard.update(
                    st.id,
                    status=done.status,
                    result=done.result,
                    error=done.error,
                )
                return done

        # Persist all subtasks to the blackboard up-front
        for st in subtasks:
            await self.blackboard.add(st)

        results = await asyncio.gather(
            *[_run_one(st, i) for i, st in enumerate(subtasks)],
            return_exceptions=True,
        )

        # Normalize exceptions into failed SubTasks
        normalized: list[SubTask] = []
        for r, st in zip(results, subtasks):
            if isinstance(r, Exception):
                st.status = "failed"
                st.error = str(r)
                normalized.append(st)
            else:
                normalized.append(r)
        return normalized

    # ---- Phase 3: synthesize ----
    async def _synthesize(self, main_task: str, subtasks: list[SubTask]) -> str:
        bullets: list[str] = []
        for i, st in enumerate(subtasks, 1):
            tag = "✅" if st.status == "done" else "❌"
            body = st.result if st.status == "done" else f"(failed: {st.error})"
            bullets.append(
                f"{tag} Subtask {i}: {st.description}\n   Result: {body}\n"
            )
        synthesis_prompt = (
            f"Main task: {main_task}\n\n"
            f"Worker results:\n" + "\n".join(bullets)
            + "\n\nPlease produce the final integrated answer."
        )
        synthesizer = Agent(
            llm_client=self.llm,
            system_prompt=self.synthesizer_prompt,
            tools=[],  # Pure synthesis, no tools needed
            max_steps=2,
            workspace_dir=self.workspace_dir,
        )
        synthesizer.add_user_message(synthesis_prompt)
        return await synthesizer.run()

    # ---- Public entry ----
    async def run(self, main_task: str) -> dict:
        print(
            f"\n{Colors.BOLD}{Colors.BRIGHT_CYAN}════ Orchestrator 启动 ════"
            f"{Colors.RESET}"
        )
        print(f"📌 主任务: {main_task}\n")
        self.blackboard.main_task = main_task

        # Phase 1
        print(f"{Colors.BRIGHT_YELLOW}🧩 [Phase 1] 任务分解...{Colors.RESET}")
        subtasks = await self._plan(main_task)
        print(f"   → 共拆分出 {len(subtasks)} 个子任务:")
        for i, st in enumerate(subtasks, 1):
            print(f"     {i}. {st.description}")

        # Phase 2
        print(
            f"\n{Colors.BRIGHT_YELLOW}🚀 [Phase 2] 并行派发 "
            f"(并发上限={self.max_workers})...{Colors.RESET}"
        )
        completed = await self._dispatch(subtasks)

        # Phase 3
        print(f"\n{Colors.BRIGHT_YELLOW}🧠 [Phase 3] 聚合结果...{Colors.RESET}")
        final_answer = await self._synthesize(main_task, completed)

        print(
            f"\n{Colors.BOLD}{Colors.BRIGHT_GREEN}════ 完成 ════{Colors.RESET}\n"
        )
        return {
            "final_answer": final_answer,
            "subtasks": [s.__dict__ for s in completed],
            "blackboard": self.blackboard.snapshot(),
        }


__all__ = [
    "SubTask",
    "Blackboard",
    "PlanTasksTool",
    "WorkerAgent",
    "OrchestratorAgent",
    "WORKER_SYSTEM_PROMPT",
    "ORCHESTRATOR_PLANNER_PROMPT",
    "ORCHESTRATOR_SYNTHESIZER_PROMPT",
]