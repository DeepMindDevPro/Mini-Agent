"""
测试 Superpowers 技能集成

验证 Superpowers 技能是否正确加载并可用
"""

import unittest
from pathlib import Path

# 添加项目路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from mini_agent.tools.skill_loader import SkillLoader


class TestSuperpowersIntegration(unittest.TestCase):
    """测试 Superpowers 技能集成"""
    
    def setUp(self):
        """设置测试环境"""
        self.skills_dir = Path(__file__).parent.parent / "mini_agent" / "skills"
        self.loader = SkillLoader(str(self.skills_dir))
        self.skills = self.loader.discover_skills()
    
    def test_superpowers_skills_found(self):
        """测试找到 Superpowers 技能"""
        superpowers_skills = [
            s for s in self.skills 
            if "superpowers" in str(s.skill_path).lower()
        ]
        
        self.assertGreater(
            len(superpowers_skills), 0,
            "未找到任何 Superpowers 技能"
        )
    
    def test_key_skills_loaded(self):
        """测试关键技能已加载"""
        critical_skills = {
            "brainstorming",
            "test-driven-development",
            "systematic-debugging",
            "subagent-driven-development",
            "writing-plans",
            "executing-plans",
            "finishing-a-development-branch",
            "using-git-worktrees",
        }
        
        for skill_name in critical_skills:
            skill = self.loader.get_skill(skill_name)
            with self.subTest(skill_name=skill_name):
                self.assertIsNotNone(
                    skill,
                    f"技能 {skill_name} 未加载"
                )
    
    def test_skill_metadata(self):
        """测试技能元数据正确"""
        superpowers_skills = [
            s for s in self.skills 
            if "superpowers" in str(s.skill_path).lower()
        ]
        
        for skill in superpowers_skills[:3]:  # 检查前 3 个技能
            # 验证基本字段
            self.assertIsNotNone(skill.name)
            self.assertIsNotNone(skill.description)
            self.assertIsNotNone(skill.content)
            
            # 验证描述不为空
            self.assertGreater(
                len(skill.description.strip()), 10,
                f"技能 {skill.name} 描述太短"
            )
            
            # 验证内容包含技能名称
            self.assertIn(
                skill.name.lower(), 
                skill.content.lower(),
                f"技能 {skill.name} 内容不包含技能名称"
            )
    
    def test_skill_path_structure(self):
        """测试技能路径结构正确"""
        superpowers_skills = [
            s for s in self.skills 
            if "superpowers" in str(s.skill_path).lower()
        ]
        
        for skill in superpowers_skills:
            # 验证路径包含 superpowers
            self.assertIn(
                "superpowers", 
                str(skill.skill_path),
                f"技能 {skill.name} 路径不包含 superpowers"
            )
            
            # 验证 SKILL.md 存在
            self.assertTrue(
                skill.skill_path.exists(),
                f"技能 {skill.name} 的 SKILL.md 文件不存在"
            )
    
    def test_skill_content_format(self):
        """测试技能内容格式正确"""
        # 检查 brainstorming 技能，因为它有特殊的 HARD-GATE 机制
        brainstorming = self.loader.get_skill("brainstorming")
        self.assertIsNotNone(brainstorming)
        
        # 验证包含 HARD-GATE 机制
        self.assertIn(
            "HARD-GATE",
            brainstorming.content,
            "brainstorming 技能应包含 HARD-GATE 机制"
        )
    
    def test_skill_tdd_rules(self):
        """测试 TDD 技能包含铁律"""
        tdd = self.loader.get_skill("test-driven-development")
        self.assertIsNotNone(tdd)
        
        # 验证包含 TDD 核心规则
        content_lower = tdd.content.lower()
        self.assertTrue(
            any(keyword in content_lower for keyword in [
                "test first",
                "red-green-refactor",
                "failing test",
                "no production code without test"
            ]),
            "TDD 技能应包含核心规则"
        )
    
    def test_skill_count(self):
        """测试技能数量符合预期"""
        superpowers_skills = [
            s for s in self.skills 
            if "superpowers" in str(s.skill_path).lower()
        ]
        
        # 预期至少有 10 个技能（实际上应该有 14 个）
        self.assertGreaterEqual(
            len(superpowers_skills), 10,
            f"预期至少 10 个 Superpowers 技能，实际 {len(superpowers_skills)}"
        )
    
    def test_skill_descriptions_unique(self):
        """测试技能描述不重复"""
        superpowers_skills = [
            s for s in self.skills 
            if "superpowers" in str(s.skill_path).lower()
        ]
        
        descriptions = [s.description.lower().strip() for s in superpowers_skills]
        unique_descriptions = set(descriptions)
        
        # 所有技能应该有唯一描述
        self.assertEqual(
            len(descriptions), 
            len(unique_descriptions),
            "存在重复的技能描述"
        )


class TestSuperpowersWorkflow(unittest.TestCase):
    """测试 Superpowers 工作流技能组合"""
    
    def setUp(self):
        """设置测试环境"""
        self.loader = SkillLoader(
            str(Path(__file__).parent.parent / "mini_agent" / "skills")
        )
        self.loader.discover_skills()
    
    def test_complete_dev_flow(self):
        """测试完整开发流程的技能可用性"""
        # 开发流程的 7 个关键步骤
        workflow_skills = {
            "brainstorming": "需求探索",
            "writing-plans": "计划制定",
            "subagent-driven-development": "实施执行",
            "test-driven-development": "TDD 执行",
            "systematic-debugging": "系统调试",
            "requesting-code-review": "请求审查",
            "finishing-a-development-branch": "分支完成",
        }
        
        for skill_name, purpose in workflow_skills.items():
            skill = self.loader.get_skill(skill_name)
            with self.subTest(skill_name=skill_name):
                self.assertIsNotNone(
                    skill,
                    f"开发工作流需要 {skill_name} 技能 ({purpose})"
                )
    
    def test_skill_coverage(self):
        """测试技能覆盖主要开发场景"""
        superpowers_skills = [
            s for s in self.loader.loaded_skills.values()
            if "superpowers" in str(s.skill_path).lower()
        ]
        
        # 覆盖的开发场景
        scenarios = {
            "需求分析": "brainstorming",
            "计划制定": "writing-plans",
            "代码实施": "subagent-driven-development",
            "测试": "test-driven-development",
            "调试": "systematic-debugging",
            "代码审查": ["requesting-code-review", "receiving-code-review"],
            "Git 管理": "using-git-worktrees",
            "分支完成": "finishing-a-development-branch",
        }
        
        skill_names = [s.name for s in superpowers_skills]
        
        for scenario, required_skills in scenarios.items():
            if isinstance(required_skills, list):
                any_found = any(s in skill_names for s in required_skills)
            else:
                any_found = required_skills in skill_names
            
            with self.subTest(scenario=scenario):
                self.assertTrue(
                    any_found,
                    f"{scenario} 场景未覆盖"
                )


if __name__ == "__main__":
    # 运行测试
    unittest.main(verbosity=2)
