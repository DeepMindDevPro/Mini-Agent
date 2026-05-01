"""Mini Agent - Minimal single agent with basic tools and MCP support."""

from .agent import Agent
from .llm import LLMClient
from .multi_agent import (
    Blackboard,
    OrchestratorAgent,
    PlanTasksTool,
    SubTask,
    WorkerAgent,
)
from .schema import FunctionCall, LLMProvider, LLMResponse, Message, ToolCall
from .statistics_wrapper import (
    ToolStatsTracker,
    StatisticsWrapper,
    wrap_tools_with_statistics,
    create_tracked_agent,
    ToolExecutionRecord,
    ToolStat,
)

__version__ = "0.1.0"

__all__ = [
    "Agent",
    "LLMClient",
    "LLMProvider",
    "Message",
    "LLMResponse",
    "ToolCall",
    "FunctionCall",
    # Multi-agent collaboration
    "OrchestratorAgent",
    "WorkerAgent",
    "SubTask",
    "Blackboard",
    "PlanTasksTool",
    # Statistics tracking components
    "ToolStatsTracker",
    "StatisticsWrapper",
    "wrap_tools_with_statistics",
    "create_tracked_agent",
    "ToolExecutionRecord",
    "ToolStat",
]
