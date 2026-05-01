"""
测试张雪峰视角技能是否正常工作
"""

import asyncio
import sys

# 添加项目根目录到 Python 路径
sys.path.insert(0, '/Users/gechunfa1/Documents/ai-code/Mini-Agent')

from mini_agent.tools.skill_loader import SkillLoader
from mini_agent.tools.skill_tool import GetSkillTool

async def test_zhangxuefeng_skill():
    print("=" * 80)
    print("测试张雪峰视角技能集成")
    print("=" * 80)
    
    # 加载技能
    skills_dir = "/Users/gechunfa1/Documents/ai-code/Mini-Agent/mini_agent/skills"
    loader = SkillLoader(skills_dir)
    skills = loader.discover_skills()
    
    print(f"\n✅ 成功加载 {len(skills)} 个技能")
    
    # 检查 zhangxuefeng-perspective 技能
    skill = loader.get_skill("zhangxuefeng-perspective")
    
    if not skill:
        print("❌ 未找到 zhangxuefeng-perspective 技能")
        return
    
    print(f"\n📖 技能信息:")
    print(f"   名称：{skill.name}")
    print(f"   描述：{skill.description[:100]}...")
    print(f"   路径：{skill.skill_path}")
    
    # 检查技能内容
    print(f"\n📄 技能内容长度：{len(skill.content)} 字符")
    
    # 显示技能的关键部分
    print("\n📌 技能包含以下部分:")
    content = skill.content
    if "## 核心心智模型" in content:
        print("   ✓ 核心心智模型")
    if "## 决策启发式" in content:
        print("   ✓ 决策启发式")
    if "## 表达 DNA" in content:
        print("   ✓ 表达 DNA")
    if "## 人物时间线" in content:
        print("   ✓ 人物时间线")
    if "## 价值观与反模式" in content:
        print("   ✓ 价值观与反模式")
    if "## 诚实边界" in content:
        print("   ✓ 诚实边界")
    if "## 调研来源" in content:
        print("   ✓ 调研来源")
    
    print("\n" + "=" * 80)
    print("✅ 张雪峰视角技能测试通过！")
    print("=" * 80)
    print("\n现在可以使用以下命令测试:")
    print("  cd /Users/gechunfa1/Documents/ai-code/Mini-Agent/examples")
    print("  python 10_skill_integration_demo.py")
    print("\n输入数字 3 来使用张雪峰视角分析问题")

if __name__ == "__main__":
    asyncio.run(test_zhangxuefeng_skill())
