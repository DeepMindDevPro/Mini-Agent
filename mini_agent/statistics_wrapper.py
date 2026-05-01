"""
Statistics Wrapper Module - Solution 1

A lightweight, non-intrusive approach to tracking tool usage statistics.
Uses a wrapper function (wrap_tools_with_statistics) to track basic metrics
like call count, duration, and success rate without modifying existing agent logic.

Key Features:
- Zero code modification to existing agent logic
- Standalone statistics tracking module
- Simple wrapper function for easy integration
- Minimal performance overhead

Usage Example:
    from statistics_wrapper import wrap_tools_with_statistics, ToolStatsTracker
    
    # Create a tracker instance
    tracker = ToolStatsTracker()
    
    # Wrap your tools
    wrapped_tools = wrap_tools_with_statistics(your_tools, tracker)
    
    # Use wrapped tools with your existing agent
    agent = Agent(llm_client=llm, system_prompt=prompt, tools=wrapped_tools)
    
    # After execution, view statistics
    tracker.print_report()
"""

import asyncio
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

"""
Statistics Wrapper Module - Solution 1

A lightweight, non-intrusive approach to tracking tool usage statistics.
Uses a wrapper function (wrap_tools_with_statistics) to track basic metrics
like call count, duration, and success rate without modifying existing agent logic.

Key Features:
- Zero code modification to existing agent logic
- Standalone statistics tracking module
- Simple wrapper function for easy integration
- Minimal performance overhead

Usage Example:
    from mini_agent import wrap_tools_with_statistics, ToolStatsTracker
    
    # Create a tracker instance
    tracker = ToolStatsTracker()
    
    # Wrap your tools
    wrapped_tools = wrap_tools_with_statistics(your_tools, tracker)
    
    # Use wrapped tools with your existing agent
    agent = Agent(llm_client=llm, system_prompt=prompt, tools=wrapped_tools)
    
    # After execution, view statistics
    tracker.print_report()
"""

from .tools.base import Tool, ToolResult


@dataclass
class ToolExecutionRecord:
    """Records a single tool execution."""
    tool_name: str
    timestamp: datetime
    execution_time: float  # seconds
    success: bool
    args: dict[str, Any] = field(default_factory=dict)
    error_message: str = ""
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "tool_name": self.tool_name,
            "timestamp": self.timestamp.isoformat(),
            "execution_time": self.execution_time,
            "success": self.success,
            "args": self.args,
            "error_message": self.error_message,
        }


@dataclass
class ToolStat:
    """Statistics for a single tool."""
    name: str
    call_count: int = 0
    total_time: float = 0.0  # seconds
    min_time: float = float('inf')
    max_time: float = 0.0
    successful_calls: int = 0
    failed_calls: int = 0
    
    @property
    def avg_time(self) -> float:
        """Calculate average execution time."""
        if self.call_count == 0:
            return 0.0
        return self.total_time / self.call_count
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.call_count == 0:
            return 0.0
        return (self.successful_calls / self.call_count) * 100


class ToolStatsTracker:
    """
    Lightweight statistics tracker for tool usage.
    
    This is Solution 1: A simple, independent module that provides
    basic statistics tracking without modifying existing agent logic.
    
    Features:
    - Track call count and execution time
    - Calculate average, min, max execution times
    - Track success/failure rates
    - Store execution records for detailed analysis
    - Export to JSON or print formatted reports
    """
    
    def __init__(self, auto_save: bool = False, save_path: str | None = None):
        """
        Initialize the statistics tracker.
        
        Args:
            auto_save: If True, automatically save statistics after each call
            save_path: Path to save statistics when auto_save is enabled
        """
        self._stats: dict[str, ToolStat] = {}
        self._records: list[ToolExecutionRecord] = []
        self._auto_save = auto_save
        self._save_path = save_path
        if save_path and auto_save:
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    
    def record_execution(self, record: ToolExecutionRecord):
        """
        Record a tool execution.
        
        Args:
            record: ToolExecutionRecord object with execution details
        """
        tool_name = record.tool_name
        
        if tool_name not in self._stats:
            self._stats[tool_name] = ToolStat(name=tool_name)
        
        stat = self._stats[tool_name]
        stat.call_count += 1
        stat.total_time += record.execution_time
        stat.min_time = min(stat.min_time, record.execution_time)
        stat.max_time = max(stat.max_time, record.execution_time)
        
        if record.success:
            stat.successful_calls += 1
        else:
            stat.failed_calls += 1
        
        self._records.append(record)
        
        if self._auto_save and self._save_path:
            self.save_statistics()
    
    def get_tool_stats(self, tool_name: str) -> ToolStat | None:
        """
        Get statistics for a specific tool.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            ToolStat object or None if tool not found
        """
        return self._stats.get(tool_name)
    
    def get_all_stats(self) -> dict[str, ToolStat]:
        """
        Get statistics for all tools.
        
        Returns:
            Dictionary mapping tool names to their statistics
        """
        return self._stats.copy()
    
    def get_execution_records(self, tool_name: str | None = None) -> list[ToolExecutionRecord]:
        """
        Get execution records, optionally filtered by tool name.
        
        Args:
            tool_name: Optional tool name to filter by
            
        Returns:
            List of ToolExecutionRecord objects
        """
        if tool_name is None:
            return self._records.copy()
        return [r for r in self._records if r.tool_name == tool_name]
    
    def get_summary(self) -> dict[str, Any]:
        """
        Get a summary of all tool statistics.
        
        Returns:
            Dictionary containing summary information
        """
        total_calls = sum(stat.call_count for stat in self._stats.values())
        total_time = sum(stat.total_time for stat in self._stats.values())
        total_successful = sum(stat.successful_calls for stat in self._stats.values())
        
        # Build tools dictionary with per-tool stats
        tools_dict = {}
        for name, stat in self._stats.items():
            tools_dict[name] = {
                "call_count": stat.call_count,
                "total_time_seconds": stat.total_time,
                "avg_time_seconds": stat.avg_time,
                "min_time_seconds": stat.min_time if stat.min_time != float('inf') else 0,
                "max_time_seconds": stat.max_time,
                "successful_calls": stat.successful_calls,
                "failed_calls": stat.failed_calls,
                "success_rate_percent": stat.success_rate,
            }
        
        return {
            "total_tools": len(self._stats),
            "total_calls": total_calls,
            "total_time_seconds": total_time,
            "average_time_per_call_seconds": total_time / total_calls if total_calls > 0 else 0,
            "total_successful": total_successful,
            "total_failed": total_calls - total_successful,
            "overall_success_rate": (total_successful / total_calls * 100) if total_calls > 0 else 0,
            "tools": tools_dict
        }
    
    def save_statistics(self, file_path: str | None = None) -> str:
        """
        Save statistics to a JSON file.
        
        Args:
            file_path: Optional path to save the file. Uses save_path if not provided.
            
        Returns:
            The path of the saved file
        """
        path = file_path or self._save_path
        if not path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = f"tool_stats_{timestamp}.json"
        
        data = {
            "exported_at": datetime.now().isoformat(),
            "auto_save": self._auto_save,
            **self.get_summary(),
            "records": [record.to_dict() for record in self._records],
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return path
    
    def print_report(self, show_records: bool = False):
        """
        Print a formatted report of tool statistics.
        
        Args:
            show_records: If True, also print individual execution records
        """
        summary = self.get_summary()
        
        print("\n" + "=" * 80)
        print("📊 TOOL USAGE STATISTICS REPORT (Solution 1)")
        print("=" * 80)
        
        print(f"\n📈 Overall Summary:")
        print(f"   Total Tools Used: {summary['total_tools']}")
        print(f"   Total Tool Calls: {summary['total_calls']}")
        print(f"   Total Time Spent: {summary['total_time_seconds']:.2f}s")
        print(f"   Average per Call: {summary['average_time_per_call_seconds']:.3f}s")
        print(f"   Success Rate: {summary['overall_success_rate']:.1f}%")
        
        print("\n" + "-" * 80)
        print(f"{'Tool Name':<25} {'Calls':>8} {'Success %':>10} {'Total Time':>12} {'Avg Time':>12} {'Min':>10} {'Max':>10}")
        print("-" * 80)
        
        # Sort by call count (descending)
        sorted_tools = sorted(
            self._stats.items(),
            key=lambda x: x[1].call_count,
            reverse=True
        )
        
        for name, stat in sorted_tools:
            print(f"{name:<25} {stat.call_count:>8} {stat.success_rate:>10.1f}% "
                  f"{stat.total_time:>12.2f}s {stat.avg_time:>12.3f}s "
                  f"{stat.min_time:>10.3f}s {stat.max_time:>10.3f}s")
        
        print("-" * 80)
        
        if show_records and self._records:
            print("\n📝 DETAILED EXECUTION RECORDS:")
            print("-" * 80)
            for record in self._records[-10:]:  # Show last 10 records
                status = "✓" if record.success else "✗"
                print(f"{status} {record.tool_name}: {record.execution_time:.3f}s "
                      f"({record.timestamp.strftime('%H:%M:%S')})")
        
        print("=" * 80 + "\n")


class StatisticsWrapper(Tool):
    """
    Wrapper that adds statistics tracking to any tool.
    
    This wrapper preserves all original tool attributes and behavior
    while adding transparent statistics tracking.
    
    Usage:
        wrapped_tool = StatisticsWrapper(original_tool, tracker)
    """
    
    def __init__(self, tool: Tool, tracker: ToolStatsTracker):
        """
        Initialize the wrapper.
        
        Args:
            tool: Original tool instance
            tracker: ToolStatsTracker instance to record to
        """
        self._tool = tool
        self._tracker = tracker
        # Preserve original tool attributes
        self._tool_name = tool.name
        self._description = tool.description
        self._parameters = tool.parameters
    
    @property
    def name(self) -> str:
        """Get tool name."""
        return self._tool_name
    
    @property
    def description(self) -> str:
        """Get tool description."""
        return self._description
    
    @property
    def parameters(self) -> dict[str, Any]:
        """Get tool parameters schema."""
        return self._parameters
    
    async def execute(self, *args, **kwargs) -> ToolResult:
        """Execute the tool and record statistics."""
        start_time = time.perf_counter()
        
        # Prepare execution record
        execution_args = {}
        if kwargs:
            # Convert kwargs to a JSON-serializable dict
            for key, value in kwargs.items():
                try:
                    execution_args[key] = value
                except TypeError:
                    execution_args[key] = str(value)
        
        record = ToolExecutionRecord(
            tool_name=self.name,
            timestamp=datetime.now(),
            execution_time=0.0,
            success=False,
            args=execution_args,
        )
        
        try:
            result = await self._tool.execute(*args, **kwargs)
            record.execution_time = time.perf_counter() - start_time
            record.success = result.success
            
            if result.error:
                record.error_message = result.error
            
            self._tracker.record_execution(record)
            return result
            
        except Exception as e:
            execution_time = time.perf_counter() - start_time
            record.execution_time = execution_time
            record.error_message = f"{type(e).__name__}: {str(e)}"
            
            self._tracker.record_execution(record)
            raise
    
    def to_schema(self) -> dict[str, Any]:
        """Convert tool to Anthropic tool schema."""
        return self._tool.to_schema()
    
    def to_openai_schema(self) -> dict[str, Any]:
        """Convert tool to OpenAI tool schema."""
        return self._tool.to_openai_schema()


def wrap_tools_with_statistics(
    tools: list[Tool], 
    tracker: ToolStatsTracker
) -> list[StatisticsWrapper]:
    """
    Wrap all tools with statistics tracking.
    
    This is the main entry point for Solution 1. It takes a list of tools
    and wraps them with statistics tracking using the provided tracker.
    
    Args:
        tools: List of original tools to wrap
        tracker: ToolStatsTracker instance to record statistics to
        
    Returns:
        List of wrapped tools (StatisticsWrapper instances)
        
    Example:
        >>> tracker = ToolStatsTracker()
        >>> wrapped_tools = wrap_tools_with_statistics([ReadTool(), WriteTool()], tracker)
        >>> # Use wrapped_tools with your agent
        >>> result = agent.ask("Do something")
        >>> tracker.print_report()
    """
    return [StatisticsWrapper(tool, tracker) for tool in tools]


# Convenience function for quick setup
def create_tracked_agent(
    tools: list[Tool], 
    auto_save: bool = False, 
    save_path: str | None = None
) -> tuple[list[StatisticsWrapper], ToolStatsTracker]:
    """
    Create a statistics-tracked version of tools with a ready-to-use tracker.
    
    This is a convenience function for quick setup without needing to manually
    create both the tracker and wrapped tools.
    
    Args:
        tools: List of original tools to wrap
        auto_save: If True, automatically save statistics after each call
        save_path: Path to save statistics when auto_save is enabled
        
    Returns:
        Tuple of (wrapped_tools, tracker)
        
    Example:
        >>> from statistics_wrapper import create_tracked_agent
        >>> from mini_agent.tools import ReadTool, WriteTool
        >>> 
        >>> tools = [ReadTool(), WriteTool()]
        >>> wrapped_tools, tracker = create_tracked_agent(tools, auto_save=True)
        >>> # Use wrapped_tools with your agent
        >>> result = agent.ask("List files")
        >>> # Statistics automatically saved
    """
    tracker = ToolStatsTracker(auto_save=auto_save, save_path=save_path)
    wrapped_tools = wrap_tools_with_statistics(tools, tracker)
    return wrapped_tools, tracker
