#!/usr/bin/env python3
"""
Superpowers Skill 快速演示
展示如何使用 Superpowers 技能完成开发任务
"""

import asyncio
from mini_agent.tools.skill_loader import SkillLoader
from mini_agent.tools.skill_tool import GetSkillTool
from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient


async def quick_demo():
    """快速演示 Superpowers 技能"""
    
    print("=" * 70)
    print("🚀 Superpowers Skill 快速演示")
    print("=" * 70)
    
    # 1. 加载技能
    print("\n📚 加载技能...")
    skills_dir = "/Users/gechunfa1/Documents/ai-code/Mini-Agent/mini_agent/skills"
    loader = SkillLoader(skills_dir)
    skills = loader.discover_skills()
    
    superpowers = [s for s in skills if 'superpowers' in str(s.skill_path).lower()]
    print(f"✅ 已加载 {len(superpowers)} 个 Superpowers 技能")
    
    # 2. 创建系统 Prompt
    system_prompt = f"""你是专业 AI 助手。
    思考过程放在 <thinking>...</thinking> 内，再给回答。
    可生成文件、执行命令。

    ## 可用技能
    当你需要使用某个技能时，调用 `get_skill` 工具获取完整的指导内容。

    {loader.get_skills_metadata_prompt()}
    """
    
    # 3. 创建 Agent
    print("🤖 创建 Agent...")
    qwen_client = LocalQwenClient(
        api_key="",
        api_base="",
        model="pre-qwen35-35B-A3B",
        timeout=180,
    )
    
    from mini_agent.tools.bash_tool import BashTool, BashOutputTool, BashKillTool
    from mini_agent.tools.file_tools import ReadTool, WriteTool, EditTool
    from mini_agent.tools.note_tool import SessionNoteTool, RecallNoteTool
    
    agent = Agent(
        llm_client=qwen_client,
        tools=[
            BashTool(), 
            BashOutputTool(), 
            BashKillTool(), 
            ReadTool(), 
            WriteTool(), 
            EditTool(),
            SessionNoteTool(),
            RecallNoteTool(memory_file="/Users/gechunfa1/Documents/ai-code/Mini-Agent/examples/workspace/agent_memory.json"),
            GetSkillTool(loader)
        ],
        max_steps=50,
        system_prompt=system_prompt,
        workspace_dir="./workspace",
    )
    
    print("=" * 70)
    print("演示场景:")
    print("1. 使用 test-driven-development 技能")
    print("2. 使用 brainstorming 技能")
    print("3. 使用 writing-plans 技能")
    print("=" * 70)
    print()
    
    # 演示 1: TDD
    print("\n🧪 演示 1: Test-Driven Development")
    print("-" * 70)
    user_message = "请使用 test-driven-development 技能，为 '计算两个数之和' 的功能编写测试用例"
    print(f"用户：{user_message}")
    agent.add_user_message(user_message)
    
    try:
        response = await asyncio.wait_for(agent.run(), timeout=300)
        print(f"\n✅ 响应 (前 500 字符):")
        print(response[:500] + "..." if len(response) > 500 else response)
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")
    
    print("\n" + "=" * 70)
    print("✅ 演示完成!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(quick_demo())
