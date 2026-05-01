#!/usr/bin/env python3
"""
测试 zhangxuefeng-perspective 技能集成
"""

import sys
sys.path.insert(0, '/Users/gechunfa1/Documents/ai-code/Mini-Agent')

from mini_agent.tools.skill_loader import SkillLoader

def main():
    print("=" * 70)
    print("测试 zhangxuefeng-perspective 技能集成")
    print("=" * 70)
    
    # 创建加载器，指向 mini_agent/skills 目录
    skills_dir = '/Users/gechunfa1/Documents/ai-code/Mini-Agent/mini_agent/skills'
    loader = SkillLoader(skills_dir)
    
    # 发现并加载所有技能
    skills = loader.discover_skills()
    
    print(f"\n✅ 成功加载 {len(skills)} 个技能:\n")
    
    # 列出所有技能
    for i, skill in enumerate(skills, 1):
        print(f"  {i}. {skill.name}: {skill.description[:60]}...")
    
    # 检查 zhangxuefeng-perspective 是否被加载
    zhang_skill = loader.get_skill("zhangxuefeng-perspective")
    
    if zhang_skill:
        print(f"\n✅ zhangxuefeng-perspective 技能加载成功！")
        print(f"\n技能信息:")
        print(f"  - 名称：{zhang_skill.name}")
        print(f"  - 描述：{zhang_skill.description}")
        print(f"  - 路径：{zhang_skill.skill_path}")
        print(f"  - License: {zhang_skill.license}")
        
        # 显示元数据 prompt
        print(f"\n元数据 Prompt 预览:")
        print("-" * 70)
        print(loader.get_skills_metadata_prompt())
        print("-" * 70)
        
    else:
        print(f"\n❌ 未找到 zhangxuefeng-perspective 技能")
        print("可用技能列表:")
        for skill_name in loader.list_skills():
            print(f"  - {skill_name}")
    
    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)

if __name__ == "__main__":
    main()
