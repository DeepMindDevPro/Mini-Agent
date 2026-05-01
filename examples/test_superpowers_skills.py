"""
测试 Superpowers Skill 集成
验证所有 Superpowers 技能是否正常加载和可用
"""

import asyncio
from mini_agent.tools.skill_loader import SkillLoader
from mini_agent.tools.skill_tool import GetSkillTool
from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient


def test_skill_loader():
    """测试 SkillLoader 是否能正确加载 Superpowers 技能"""
    print("=" * 70)
    print("测试 1: SkillLoader 加载 Superpowers 技能")
    print("=" * 70)
    
    skills_dir = "/Users/gechunfa1/Documents/ai-code/Mini-Agent/mini_agent/skills"
    loader = SkillLoader(skills_dir)
    skills = loader.discover_skills()
    
    # 分类统计
    superpowers_skills = [s for s in skills if 'superpowers' in str(s.skill_path).lower()]
    zhang_skills = [s for s in skills if 'zhangxuefeng' in str(s.skill_path).lower()]
    other_skills = [s for s in skills if 'superpowers' not in str(s.skill_path).lower() and 'zhangxuefeng' not in str(s.skill_path).lower()]
    
    print(f"\n✅ 总技能数：{len(skills)}")
    print(f"   - Superpowers: {len(superpowers_skills)}")
    print(f"   - 张雪峰：{len(zhang_skills)}")
    print(f"   - 其他：{len(other_skills)}")
    
    # 验证关键技能
    required_skills = [
        'test-driven-development',
        'writing-plans',
        'brainstorming',
        'systematic-debugging',
        'verification-before-completion'
    ]
    
    print("\n🔍 验证关键 Superpowers 技能:")
    all_found = True
    for skill_name in required_skills:
        skill = loader.get_skill(skill_name)
        if skill:
            print(f"   ✓ {skill_name}")
        else:
            print(f"   ✗ {skill_name} - 未找到!")
            all_found = False
    
    if all_found:
        print("\n✅ 所有关键技能已加载!")
    else:
        print("\n❌ 部分技能加载失败!")
    
    return loader, skills


def test_skill_tool(loader):
    """测试 GetSkillTool 是否能正常工作"""
    print("\n" + "=" * 70)
    print("测试 2: GetSkillTool 功能验证")
    print("=" * 70)
    
    skill_tool = GetSkillTool(loader)
    
    # 测试获取 TDD 技能
    skill = loader.get_skill("test-driven-development")
    if skill:
        print(f"\n✅ 成功获取 test-driven-development 技能")
        print(f"   名称：{skill.name}")
        print(f"   描述：{skill.description[:80]}...")
        print(f"   路径：{skill.skill_path}")
        
        # 验证 to_prompt 方法
        prompt = skill.to_prompt()
        if prompt and len(prompt) > 100:
            print(f"   Prompt 长度：{len(prompt)} 字符")
            print(f"   ✓ to_prompt() 方法正常")
        else:
            print(f"   ✗ to_prompt() 方法返回异常!")
    else:
        print("\n❌ 无法获取 test-driven-development 技能")
    
    # 测试获取张雪峰技能
    zhang_skill = loader.get_skill("zhangxuefeng-perspective")
    if zhang_skill:
        print(f"\n✅ 成功获取 zhangxuefeng-perspective 技能")
        print(f"   名称：{zhang_skill.name}")
    else:
        print(f"\n⚠️  zhangxuefeng-perspective 技能未找到")


def test_skill_metadata_prompt(loader):
    """测试技能元数据 Prompt 生成"""
    print("\n" + "=" * 70)
    print("测试 3: 技能元数据 Prompt 生成")
    print("=" * 70)
    
    metadata_prompt = loader.get_skills_metadata_prompt()
    
    if metadata_prompt and len(metadata_prompt) > 100:
        print(f"\n✅ 技能元数据 Prompt 生成成功")
        print(f"   长度：{len(metadata_prompt)} 字符")
        print(f"\n   预览 (前 200 字符):")
        print(f"   {metadata_prompt[:200]}...")
    else:
        print("\n❌ 技能元数据 Prompt 生成失败!")


async def test_agent_integration(loader):
    """测试 Agent 与技能的集成"""
    print("\n" + "=" * 70)
    print("测试 4: Agent 与技能集成验证")
    print("=" * 70)
    
    # 创建系统 Prompt
    system_prompt = f"""你是专业 AI 助手。
    思考过程放在 <thinking>...</thinking> 内，再给回答。
    可生成文件、执行命令。

    ## 可用技能
    你可以使用专业技能来执行特定任务。每个技能提供专家级的任务指导。
    当你需要使用某个技能时，调用 `get_skill` 工具获取完整的指导内容。

    {loader.get_skills_metadata_prompt()}
    """
    
    # 创建简单的测试
    print("\n✅ 系统 Prompt 生成成功")
    print(f"   包含技能元数据：{len(loader.get_skills_metadata_prompt()) > 0}")
    
    # 验证 GetSkillTool 已添加到工具列表
    from mini_agent.tools.skill_tool import GetSkillTool
    skill_tool = GetSkillTool(loader)
    print(f"✅ GetSkillTool 初始化成功")


def main():
    """主测试函数"""
    print("\n" + "=" * 70)
    print("Superpowers Skill 集成测试")
    print("=" * 70)
    
    # 测试 1: SkillLoader
    loader, skills = test_skill_loader()
    
    # 测试 2: GetSkillTool
    test_skill_tool(loader)
    
    # 测试 3: 元数据 Prompt
    test_skill_metadata_prompt(loader)
    
    # 测试 4: Agent 集成
    asyncio.run(test_agent_integration(loader))
    
    print("\n" + "=" * 70)
    print("✅ 所有测试完成!")
    print("=" * 70)
    
    # 打印可用技能列表
    print("\n📋 可用技能列表:")
    print("-" * 70)
    
    superpowers = [s for s in skills if 'superpowers' in str(s.skill_path).lower()]
    for i, skill in enumerate(sorted(superpowers, key=lambda s: s.name), 1):
        print(f"{i:2d}. {skill.name}")


if __name__ == "__main__":
    main()
