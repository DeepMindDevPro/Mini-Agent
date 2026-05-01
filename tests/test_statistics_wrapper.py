#!/usr/bin/env python3
"""
Comprehensive Test Suite for statistics_wrapper.py

This script validates all functionality of the statistics tracking module,
including:
- Tool wrapping
- Statistics recording
- JSON export
- Report generation
- Error handling
"""

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mini_agent import (
    Agent,
    ToolStatsTracker,
    StatisticsWrapper,
    wrap_tools_with_statistics,
    create_tracked_agent,
    ToolExecutionRecord,
    ToolStat,
)
from mini_agent.tools import ReadTool, WriteTool, BashTool


async def test_basic_wrapping():
    """Test 1: Basic tool wrapping and execution."""
    print("\n🧪 TEST 1: Basic Wrapping")
    print("-" * 60)
    
    tracker = ToolStatsTracker()
    tool = ReadTool()
    wrapped = StatisticsWrapper(tool, tracker)
    
    assert wrapped.name == "read_file", f"Expected 'read_file', got '{wrapped.name}'"
    assert wrapped.description == tool.description
    assert wrapped.parameters == tool.parameters
    
    # Execute wrapped tool
    result = await wrapped.execute(path=__file__)
    assert result.success, f"Expected success, got error: {result.error}"
    
    stats = tracker.get_tool_stats("read_file")
    assert stats is not None, "Expected stats for 'read_file' tool"
    assert stats.call_count == 1, f"Expected 1 call, got {stats.call_count}"
    assert stats.successful_calls == 1
    
    print("✅ PASSED: Basic wrapping works correctly")
    return True


async def test_multiple_tools():
    """Test 2: Track multiple tools simultaneously."""
    print("\n🧪 TEST 2: Multiple Tools")
    print("-" * 60)
    
    tracker = ToolStatsTracker()
    tools = [ReadTool(), WriteTool(), BashTool()]
    wrapped_tools = wrap_tools_with_statistics(tools, tracker)
    
    assert len(wrapped_tools) == 3, f"Expected 3 wrapped tools, got {len(wrapped_tools)}"
    
    # Execute different tools
    await wrapped_tools[0].execute(path=__file__)
    await wrapped_tools[2].execute(command="echo 'test'")
    
    all_stats = tracker.get_all_stats()
    assert len(all_stats) == 2, f"Expected 2 tools with stats (read_file, bash), got {len(all_stats)}"
    
    read_stats = tracker.get_tool_stats("read_file")
    bash_stats = tracker.get_tool_stats("bash")
    
    assert read_stats.call_count == 1
    assert bash_stats.call_count == 1
    
    print("✅ PASSED: Multiple tools tracked correctly")
    return True


async def test_error_handling():
    """Test 3: Error handling and failure tracking."""
    print("\n🧪 TEST 3: Error Handling")
    print("-" * 60)
    
    tracker = ToolStatsTracker()
    tool = ReadTool()
    wrapped = StatisticsWrapper(tool, tracker)
    
    # Execute with invalid path (should fail)
    try:
        await wrapped.execute(path="/nonexistent/path/file.txt")
    except Exception:
        pass  # Expected to fail
    
    # Verify error was recorded
    stats = tracker.get_tool_stats("read_file")
    assert stats is not None, "Expected stats even for failed execution"
    assert stats.call_count == 1
    assert stats.failed_calls == 1
    assert stats.successful_calls == 0
    
    records = tracker.get_execution_records("read_file")
    assert len(records) == 1
    assert not records[0].success
    assert "error_message" in str(records[0])
    
    print("✅ PASSED: Errors recorded correctly")
    return True


async def test_json_export():
    """Test 4: Export statistics to JSON."""
    print("\n🧪 TEST 4: JSON Export")
    print("-" * 60)
    
    tracker = ToolStatsTracker()
    tool = ReadTool()
    wrapped = StatisticsWrapper(tool, tracker)
    
    # Execute tool
    await wrapped.execute(path=__file__)
    
    # Create temp file for export
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        temp_path = f.name
    
    try:
        saved_path = tracker.save_statistics(temp_path)
        assert saved_path == temp_path, "Expected saved path to match"
        assert os.path.exists(temp_path), "Expected JSON file to exist"
        
        # Verify JSON content
        with open(temp_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert "total_calls" in data
        assert "tools" in data
        assert data["total_calls"] == 1
        assert data["total_successful"] == 1
        assert "read_file" in data["tools"] or "read" in data["tools"]
        
        print("✅ PASSED: JSON export works correctly")
        return True
        
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


async def test_report_generation():
    """Test 5: Generate formatted text report."""
    print("\n🧪 TEST 5: Report Generation")
    print("-" * 60)
    
    tracker = ToolStatsTracker()
    tool = ReadTool()
    wrapped = StatisticsWrapper(tool, tracker)
    
    # Execute tool
    await wrapped.execute(path=__file__)
    
    # Capture report output
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        tracker.print_report()
    
    report = f.getvalue()
    assert "TOOL USAGE STATISTICS REPORT" in report
    assert "Total Tool Calls: 1" in report
    assert "read_file" in report
    assert "Success Rate" in report
    
    print("✅ PASSED: Report generation works correctly")
    return True


async def test_convenience_function():
    """Test 6: Test create_tracked_agent convenience function."""
    print("\n🧪 TEST 6: Convenience Function")
    print("-" * 60)
    
    tools = [ReadTool(), BashTool()]
    wrapped_tools, tracker = create_tracked_agent(tools, auto_save=False)
    
    assert isinstance(wrapped_tools, list)
    assert len(wrapped_tools) == 2
    assert isinstance(tracker, ToolStatsTracker)
    
    # Execute wrapped tool
    await wrapped_tools[0].execute(path=__file__)
    
    stats = tracker.get_tool_stats("read_file")
    assert stats.call_count == 1
    
    print("✅ PASSED: create_tracked_agent works correctly")
    return True


async def test_record_dataclasses():
    """Test 7: Verify dataclass structures."""
    print("\n🧪 TEST 7: Dataclass Structures")
    print("-" * 60)
    
    import datetime
    # Test ToolExecutionRecord
    record = ToolExecutionRecord(
        tool_name="test_tool",
        timestamp=datetime.datetime.now(),
        execution_time=1.5,
        success=True,
        args={"param": "value"}
    )
    
    record_dict = record.to_dict()
    assert record_dict["tool_name"] == "test_tool"
    assert record_dict["execution_time"] == 1.5
    assert record_dict["success"] == True
    
    # Test ToolStat
    stat = ToolStat(name="test")
    stat.call_count = 5
    stat.total_time = 10.0
    
    assert stat.avg_time == 2.0
    assert stat.success_rate == 0.0  # No successful calls set
    
    print("✅ PASSED: Dataclass structures work correctly")
    return True


async def main():
    """Run all tests."""
    print("=" * 60)
    print("🚀 STATISTICS WRAPPER TEST SUITE")
    print("=" * 60)
    
    tests = [
        ("Basic Wrapping", test_basic_wrapping),
        ("Multiple Tools", test_multiple_tools),
        ("Error Handling", test_error_handling),
        ("JSON Export", test_json_export),
        ("Report Generation", test_report_generation),
        ("Convenience Function", test_convenience_function),
        ("Dataclass Structures", test_record_dataclasses),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results.append((name, result, None))
            print(f"✅ PASSED: {name}")
        except Exception as e:
            import traceback
            results.append((name, False, str(e)))
            print(f"❌ FAILED: {name} - {e}")
            traceback.print_exc()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result, _ in results if result)
    total = len(results)
    
    for name, result, error in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status}: {name}")
        if error:
            print(f"  Error: {error}")
    
    print("-" * 60)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
