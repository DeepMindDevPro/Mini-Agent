#!/usr/bin/env python3
"""
验证 Superpowers 技能集成

验证所有 Superpowers 技能是否正确加载到 Mini-Agent 中
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from mini_agent.tools.skill_loader import SkillLoader


def main():
    """验证技能集成"""
    print("=" * 70)
    print("🔍 验证 Superpowers 技能集成")
    print("=" * 70)
    
    # 加载所有技能
    skills_dir = Path(__file__).parent.parent / "mini_agent" / "skills"
    loader = SkillLoader(str(skills_dir))
    skills = loader.discover_skills()
    
    print(f"\n📚 发现技能总数：{len(skills)}")
    
    # 筛选 Superpowers 技能
    superpowers_skills = [s for s in skills if "superpowers" in str(s.skill_path).lower()]
    
    print(f"🤖 Superpowers 技能数：{len(superpowers_skills)}")
    
    if not superpowers_skills:
        print("❌ 错误：未找到任何 Superpowers 技能")
        return 1
    
    # 列出所有 Superpowers 技能
    print("\n📋 已加载的 Superpowers 技能:")
    print("-" * 70)
    
    skill_categories = {}
    
    for skill in sorted(superpowers_skills, key=lambda s: s.name):
        print(f"\n✅ {skill.name}")
        print(f"   描述：{skill.description[:80]}...")
        print(f"   路径：{skill.skill_path.parent.name}")
        
        # 分类统计
        parent_name = skill.skill_path.parent.name
        if parent_name not in skill_categories:
            skill_categories[parent_name] = []
        skill_categories[parent_name].append(skill)
    
    # 按分类统计
    print("\n" + "=" * 70)
    print("📂 技能分类统计:")
    print("-" * 70)
    
    for category, skills_list in sorted(skill_categories.items()):
        print(f"\n📁 {category}/:")
        for skill in skills_list:
            print(f"   └─ {skill.name}: {skill.description[:50]}")
    
    # 关键技能验证
    print("\n" + "=" * 70)
    print("🎯 关键技能验证:")
    print("-" * 70)
    
    critical_skills = {
        "brainstorming": "需求探索与设计",
        "test-driven-development": "测试驱动开发",
        "systematic-debugging": "系统化调试",
        "subagent-driven-development": "子代理驱动开发",
        "writing-plans": "编写实现计划",
        "executing-plans": "执行计划",
        "finishing-a-development-branch": "完成开发分支",
        "using-git-worktrees": "Git 工作区管理",
    }
    
    all_valid = True
    for skill_name, description in critical_skills.items():
        skill = loader.get_skill(skill_name)
        if skill:
            print(f"✅ {skill_name}: {description}")
        else:
            print(f"❌ {skill_name}: 未找到")
            all_valid = False
    
    # 汇总
    print("\n" + "=" * 70)
    if all_valid and len(superpowers_skills) >= 10:
        print("✅ 集成验证成功！")
        print(f"\n📊 统计信息:")
        print(f"   - 总技能数：{len(skills)}")
        print(f"   - Superpowers 技能数：{len(superpowers_skills)}")
        print(f"   - 技能分类数：{len(skill_categories)}")
        print(f"   - 关键技能：全部加载")
        print("\n🎉 Superpowers 已成功集成到 Mini-Agent！")
        return 0
    else:
        print("❌ 集成验证失败！")
        print("\n⚠️  请检查上述错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
