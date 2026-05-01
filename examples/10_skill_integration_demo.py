"""
Superpowers Skill 功能集成演示
演示如何在 Agent 中集成和使用 Superpowers Skills
支持：Anthropic Skills + Superpowers Skills + 自定义技能

技能目录结构：
- /mini_agent/skills/superpowers/skills/ - Superpowers 技能库
- /mini_agent/skills/zhangxuefeng-perspective/ - 张雪峰视角技能
- 其他自定义技能
"""

import argparse
import asyncio
import logging
import os
from asyncio.exceptions import TimeoutError
from pathlib import Path
from typing import Dict, List

from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient
from mini_agent.tools.bash_tool import BashTool, BashOutputTool, BashKillTool
from mini_agent.tools.file_tools import ReadTool, WriteTool, EditTool
from mini_agent.tools.skill_tool import GetSkillTool
from mini_agent.tools.skill_loader import SkillLoader
from mini_agent.tools.note_tool import SessionNoteTool, RecallNoteTool

logging.basicConfig(level=logging.INFO)

# 默认配置
DEFAULT_SKILLS_DIR = str(Path(__file__).parent.parent / "mini_agent/skills")
DEFAULT_API_KEY = ""
DEFAULT_API_BASE = ""
DEFAULT_MODEL = "pre-qwen35-35B-A3B"
DEFAULT_WORKSPACE = "./workspace"
DEFAULT_MEMORY_FILE = "./workspace/agent_memory.json"


def create_agent(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> Agent:
    """创建 Agent 实例"""
    return Agent(
        llm_client=llm_client,
        tools=[
            BashTool(),
            BashOutputTool(),
            BashKillTool(),
            ReadTool(),
            WriteTool(),
            EditTool(),
            SessionNoteTool(),
            RecallNoteTool(memory_file=memory_file),
            GetSkillTool(loader)
        ],
        max_steps=100,
        system_prompt=system_prompt,
        workspace_dir=DEFAULT_WORKSPACE,
    )


async def demo_test_driven_development(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> None:
    """演示用例 1: 使用 TDD 技能"""
    print("\n🧪 演示：使用 test-driven-development 技能 (Superpowers TDD)")
    print("预期：Agent 会自动调用 get_skill 工具获取 TDD 指导")
    print("这是一个严格的开发流程，要求先写测试，再写实现代码")
    
    user_message = "请使用 test-driven-development 技能，为 '计算两个数之和' 的功能编写测试用例"
    agent = create_agent(llm_client, loader, memory_file, system_prompt)
    agent.add_user_message(user_message)
    
    try:
        print("\n🤖 思考中...")
        response = await asyncio.wait_for(agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print(f"\n✅ 结果：{response}\n")
    except TimeoutError:
        print("\n❌ 错误：请求超时")
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")


async def demo_writing_plans(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> None:
    """演示用例 2: 使用 writing-plans 技能"""
    print("\n📝 演示：使用 writing-plans 技能 (Superpowers)")
    print("预期：Agent 会自动调用 get_skill 工具获取计划编写指导")
    print("Superpowers 提供了结构化的计划编写方法")
    
    user_message = "请使用 writing-plans 技能，为 '创建一个用户登录系统' 编写实现计划"
    agent = create_agent(llm_client, loader, memory_file, system_prompt)
    agent.add_user_message(user_message)
    
    try:
        print("\n🤖 思考中...")
        response = await asyncio.wait_for(agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print(f"\n✅ 结果：{response}\n")
    except TimeoutError:
        print("\n❌ 错误：请求超时")
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")


async def demo_brainstorming(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> None:
    """演示用例 3: 使用 brainstorming 技能"""
    print("\n💡 演示：使用 brainstorming 技能 (Superpowers)")
    print("预期：Agent 会自动调用 get_skill 工具获取需求探索指导")
    print("Superpowers 提供了系统化的需求探索框架")
    
    user_message = "请使用 brainstorming 技能，探索 '开发一个个人博客系统' 的需求和设计"
    agent = create_agent(llm_client, loader, memory_file, system_prompt)
    agent.add_user_message(user_message)
    
    try:
        print("\n🤖 思考中...")
        response = await asyncio.wait_for(agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print(f"\n✅ 结果：{response}\n")
    except TimeoutError:
        print("\n❌ 错误：请求超时")
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")


async def demo_executing_plans(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> None:
    """演示用例 4: 使用 executing-plans 技能"""
    print("\n🚀 演示：使用 executing-plans 技能 (Superpowers)")
    print("预期：Agent 会自动调用 get_skill 工具获取计划执行指导")
    print("Superpowers 提供了高效的计划执行方法")
    
    user_message = "请使用 executing-plans 技能，执行 '实现一个待办事项管理应用' 的计划"
    agent = create_agent(llm_client, loader, memory_file, system_prompt)
    agent.add_user_message(user_message)
    
    try:
        print("\n🤖 思考中...")
        response = await asyncio.wait_for(agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print(f"\n✅ 结果：{response}\n")
    except TimeoutError:
        print("\n❌ 错误：请求超时")
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")


async def demo_zhangxuefeng_perspective(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> None:
    """演示用例 5: 使用张雪峰视角分析"""
    print(f"demo_zhangxuefeng_perspective system_prompt:{system_prompt}")
    print("\n🎓 演示：使用张雪峰视角分析教育/职业选择")
    print("预期：Agent 会自动调用 get_skill 工具获取张雪峰的思维框架")
    print("=" * 60)
    print("💡 提示：请输入你想要咨询的问题，输入 '/bye' 退出")
    print("示例问题:")
    print("  - 我应该考研吗？")
    print("  - 这个专业就业前景怎么样？")
    print("  - 普通本科生和 985 本科生差距大吗？")
    print("=" * 60)
    
    # 创建新的 Agent 实例用于多轮对话
    zhangxuefeng_agent = create_agent(llm_client, loader, memory_file, system_prompt)
    
    # 第一问
    initial_message = "请用张雪峰的视角来分析：张雪峰老师是一个什么样的人"
    zhangxuefeng_agent.add_user_message(initial_message)
    
    print("\n🤖 思考中...")
    try:
        response = await asyncio.wait_for(zhangxuefeng_agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print(f"\n✅ 张雪峰视角：{response}\n")
    except TimeoutError:
        print("\n❌ 错误：请求超时")
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")
    
    # 多轮对话循环
    while True:
        print("\n" + "=" * 60)
        print("💬 继续咨询 (输入问题，输入 '/bye' 退出): ", end="")
        follow_up = input().strip()
        
        if follow_up.lower() in ["/bye", "bye", "退出", "结束"]:
            print("\n👋 张雪峰视角咨询已结束，再见！")
            break
        
        if not follow_up:
            print("⚠️ 请输入有效问题")
            continue
        
        # 添加新问题
        zhangxuefeng_agent.add_user_message(follow_up)
        
        print("\n🤖 思考中...")
        try:
            response = await asyncio.wait_for(zhangxuefeng_agent.run(), timeout=TOTAL_TASK_TIMEOUT)
            print(f"\n✅ 张雪峰视角：{response}\n")
        except TimeoutError:
            print("\n❌ 错误：请求超时")
        except Exception as e:
            print(f"\n❌ 错误：{str(e)}")


def demo_list_skills(loader: SkillLoader) -> None:
    """演示用例 7: 查看所有可用技能"""
    print("\n📚 查看当前所有可用技能")
    print("=" * 60)
    
    # 获取所有技能
    skills = loader.discover_skills()
    
    if skills:
        print(f"✅ 当前共发现 {len(skills)} 个可用技能:\n")
        
        # 分类显示
        print("🏆 Superpowers Skills:")
        for i, skill in enumerate([s for s in skills if 'superpowers' in str(s.skill_path).lower()], 1):
            desc_preview = skill.description[:60] + "..." if len(skill.description) > 60 else skill.description
            print(f"  {i:2d}. {skill.name}")
            print(f"     {desc_preview}")
        
        print("\n🎓 张雪峰视角技能:")
        for i, skill in enumerate([s for s in skills if 'zhangxuefeng' in str(s.skill_path).lower()], 1):
            desc_preview = skill.description[:60] + "..." if len(skill.description) > 60 else skill.description
            print(f"  {i:2d}. {skill.name}")
            print(f"     {desc_preview}")
        
        print("\n🔧 其他技能:")
        for i, skill in enumerate([s for s in skills if 'superpowers' not in str(s.skill_path).lower() and 'zhangxuefeng' not in str(s.skill_path).lower()], 1):
            desc_preview = skill.description[:60] + "..." if len(skill.description) > 60 else skill.description
            print(f"  {i:2d}. {skill.name}")
            print(f"     {desc_preview}")
        
        print("=" * 60)
        print("💡 提示：使用命令 1-8 测试具体技能，输入技能名称直接查询详情")
    else:
        print("❌ 未找到任何技能")


def demo_show_skill(loader: SkillLoader, skill_name: str) -> None:
    """演示：查看指定技能内容"""
    print(f"\n📖 查看技能：{skill_name}")
    skill = loader.get_skill(skill_name)
    if skill:
        print("\n" + "=" * 60)
        print(f"📄 技能名称：{skill.name}")
        print(f"📝 技能描述：{skill.description}")
        print("=" * 60)
        print(skill.to_prompt())
        print("=" * 60)
    else:
        print(f"❌ 无法加载技能：{skill_name}")
        print(f"\n💡 提示：可用的技能包括:")
        for s_name in sorted(loader.list_skills()):
            print(f"   - {s_name}")


async def demo_subagent_driven_development(llm_client: LocalQwenClient, loader: SkillLoader, memory_file: str, system_prompt: str) -> None:
    """演示用例 8: 使用 subagent-driven-development 技能"""
    print("\n🤖 演示：使用 subagent-driven-development 技能 (Superpowers)")
    print("预期：Agent 会自动调用 get_skill 工具获取子代理开发指导")
    print("这是一个高级开发模式，使用子代理来完成开发任务")
    
    user_message = "请使用 subagent-driven-development 技能，开发一个 '简单的 HTTP 服务器' 功能"
    agent = create_agent(llm_client, loader, memory_file, system_prompt)
    agent.add_user_message(user_message)
    
    try:
        print("\n🤖 思考中...")
        response = await asyncio.wait_for(agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print(f"\n✅ 结果：{response}\n")
    except TimeoutError:
        print("\n❌ 错误：请求超时")
    except Exception as e:
        print(f"\n❌ 错误：{str(e)}")


async def skill_integration_demo(skills_dir: str, api_key: str, api_base: str, model: str, memory_file: str):
    """
    演示如何在 Agent 中集成 Superpowers Skill 功能
    
    步骤:
    1. 创建 SkillLoader 加载技能（包含 Superpowers）
    2. 将 GetSkillTool 添加到 Agent 工具列表
    3. 更新系统 Prompt，包含技能元数据
    4. Agent 可以按需调用技能获取完整指导
    """
    global TOTAL_TASK_TIMEOUT, LLM_TIMEOUT
    TOTAL_TASK_TIMEOUT = 600
    LLM_TIMEOUT = 180
    
    # 1️⃣ 创建 SkillLoader
    print("📚 正在加载 Skills...")
    print(f"📁 技能目录：{skills_dir}")
    loader = SkillLoader(skills_dir)
    skills = loader.discover_skills()
    
    # 分类统计技能
    superpowers_skills = [s for s in skills if 'superpowers' in str(s.skill_path).lower()]
    zhang_skills = [s for s in skills if 'zhangxuefeng' in str(s.skill_path).lower()]
    other_skills = [s for s in skills if 'superpowers' not in str(s.skill_path).lower() and 'zhangxuefeng' not in str(s.skill_path).lower()]
    
    print(f"✅ 发现 {len(skills)} 个 Skills:")
    print(f"   - 🏆 Superpowers Skills: {len(superpowers_skills)}")
    print(f"   - 🎓 张雪峰视角技能：{len(zhang_skills)}")
    print(f"   - 🔧 其他技能：{len(other_skills)}")
    print()
    
    # 显示 Superpowers 技能列表
    if superpowers_skills:
        print("🏆 Superpowers Skills 列表:")
        print("  " + "-" * 50)
        for i, skill in enumerate(sorted(superpowers_skills, key=lambda s: s.name), 1):
            print(f"  {i:2d}. {skill.name}")
            desc_preview = skill.description[:50] + "..." if len(skill.description) > 50 else skill.description
            print(f"     描述：{desc_preview}")
        print("  " + "-" * 50)
        print()

    # 2️⃣ 创建系统 Prompt，包含技能元数据
    # 这样可以避免占用 token，实现渐进式披露
    system_prompt = f"""你是专业 AI 助手。
    思考过程放在 <thinking>...</thinking> 内，再给回答。
    可生成文件、执行命令。

    ## 可用技能
    你可以使用专业技能来执行特定任务。每个技能提供专家级的任务指导。
    当你需要使用某个技能时，调用 `get_skill` 工具获取完整的指导内容。

    {loader.get_skills_metadata_prompt()}
    """

    # 3️⃣ 初始化 LLM 客户端
    qwen_35b_llm_client = LocalQwenClient(
        api_key=api_key,
        api_base=api_base,
        model=model,
        timeout=LLM_TIMEOUT,
    )

    # 4️⃣ 初始化 Agent，添加 GetSkillTool
    agent = create_agent(qwen_35b_llm_client, loader, memory_file, system_prompt)

    print("✅ Skill 功能集成演示启动！")
    print("=" * 60)
    print()

    # 演示用例菜单
    print("📋 演示场景:")
    print("1. 使用 test-driven-development 技能 (Superpowers TDD)")
    print("2. 使用 writing-plans 技能 (Superpowers 编写计划)")
    print("3. 使用 brainstorming 技能 (Superpowers 需求探索)")
    print("4. 使用 executing-plans 技能 (Superpowers 执行计划)")
    print("5. 使用 zhangxuefeng-perspective 视角分析问题 - 支持多轮对话")
    print("6. 手动查看技能内容")
    print("7. 查看所有可用技能列表")
    print("8. 使用 subagent-driven-development 技能 (Superpowers 子代理开发)")
    print("=" * 60)
    print()

    while True:
        print("\n" + "=" * 60)
        user_input = input("🔧 输入命令 (或输入示例数字 1-8，或 /bye 退出): ").strip()

        if user_input.lower() in ["/bye", "bye", "退出", "结束"]:
            print("\n👋 演示已结束，再见！")
            break

        if not user_input:
            print("⚠️ 请输入有效内容")
            continue

        # 演示用例 1: 使用 TDD 技能
        if user_input == "1":
            await demo_test_driven_development(qwen_35b_llm_client, loader, memory_file, system_prompt)

        # 演示用例 2: 使用 writing-plans 技能
        elif user_input == "2":
            await demo_writing_plans(qwen_35b_llm_client, loader, memory_file, system_prompt)

        # 演示用例 3: 使用 brainstorming 技能
        elif user_input == "3":
            await demo_brainstorming(qwen_35b_llm_client, loader, memory_file, system_prompt)

        # 演示用例 4: 使用 executing-plans 技能
        elif user_input == "4":
            await demo_executing_plans(qwen_35b_llm_client, loader, memory_file, system_prompt)

        # 演示用例 5: 使用张雪峰视角分析
        elif user_input == "5":
            await demo_zhangxuefeng_perspective(qwen_35b_llm_client, loader, memory_file, system_prompt)

        # 演示用例 6: 手动查看技能内容
        elif user_input == "6":
            print("\n📖 演示：手动查看技能内容")
            print("请输入技能名称，或输入 'test-driven-development' 查看 Superpowers TDD 技能:")
            
            skill_name = input("技能名称：").strip()
            if not skill_name:
                skill_name = "test-driven-development"
            
            demo_show_skill(loader, skill_name)

        # 演示用例 7: 查看所有可用技能
        elif user_input == "7":
            demo_list_skills(loader)

        # 演示用例 8: 使用 subagent-driven-development 技能
        elif user_input == "8":
            await demo_subagent_driven_development(qwen_35b_llm_client, loader, memory_file, system_prompt)

        else:
            # 检查是否输入了有效的技能名称
            if user_input in loader.list_skills():
                demo_show_skill(loader, user_input)
            else:
                print(f"⚠️ 无效输入，请输入 1-8 或 /bye，或直接输入技能名称查看")


def main():
    """主函数 - 支持命令行参数"""
    parser = argparse.ArgumentParser(description="Superpowers Skill 集成演示")
    parser.add_argument("--skills-dir", type=str, default=DEFAULT_SKILLS_DIR,
                        help=f"技能目录路径 (默认：{DEFAULT_SKILLS_DIR})")
    parser.add_argument("--api-key", type=str, default=DEFAULT_API_KEY,
                        help=f"API Key (默认：{DEFAULT_API_KEY})")
    parser.add_argument("--api-base", type=str, default=DEFAULT_API_BASE,
                        help=f"API Base URL (默认：{DEFAULT_API_BASE})")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL,
                        help=f"模型名称 (默认：{DEFAULT_MODEL})")
    parser.add_argument("--workspace", type=str, default=DEFAULT_WORKSPACE,
                        help=f"工作目录 (默认：{DEFAULT_WORKSPACE})")
    parser.add_argument("--memory-file", type=str, default=DEFAULT_MEMORY_FILE,
                        help=f"记忆文件路径 (默认：{DEFAULT_MEMORY_FILE})")
    
    args = parser.parse_args()
    
    # 确保 workspace 目录存在
    os.makedirs(args.workspace, exist_ok=True)
    
    asyncio.run(skill_integration_demo(
        skills_dir=args.skills_dir,
        api_key=args.api_key,
        api_base=args.api_base,
        model=args.model,
        memory_file=args.memory_file
    ))


if __name__ == "__main__":
    main()
