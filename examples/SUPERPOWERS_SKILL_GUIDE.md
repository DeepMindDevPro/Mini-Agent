# Superpowers Skill 集成指南

## 📋 概述

本示例演示了如何在 Mini-Agent 中集成和使用 Superpowers Skills（包含 Superpowers + 张雪峰视角技能 + 其他自定义技能）。

## ✅ 集成状态

- **总技能数**: 31 个
- **Superpowers Skills**: 14 个
- **张雪峰视角技能**: 1 个
- **其他技能**: 16 个

## 🔧 核心文件

### 1. 主演示脚本
**路径**: `examples/10_skill_integration_demo.py`

**功能**:
- 交互式演示所有 Superpowers 技能
- 支持多轮对话
- 实时查看技能内容
- 分类显示技能列表

**演示场景**:
1. `test-driven-development` - 测试驱动开发
2. `writing-plans` - 编写实现计划
3. `zhangxuefeng-perspective` - 张雪峰视角分析
4. 手动查看任意技能内容
5. 查看所有可用技能
6. `brainstorming` - 需求探索

### 2. 测试脚本
**路径**: `examples/test_superpowers_skills.py`

**功能**:
- 验证技能加载
- 测试 GetSkillTool 功能
- 验证技能元数据 Prompt 生成
- 确认 Agent 集成

## 📚 可用技能列表

### 🏆 Superpowers Skills (14 个)

| # | 技能名称 | 功能描述 |
|---|----------|----------|
| 1 | `brainstorming` | 需求探索与设计 |
| 2 | `dispatching-parallel-agents` | 并行代理调度 |
| 3 | `executing-plans` | 执行实现计划 |
| 4 | `finishing-a-development-branch` | 完成开发分支 |
| 5 | `receiving-code-review` | 接收代码审查 |
| 6 | `requesting-code-review` | 请求代码审查 |
| 7 | `subagent-driven-development` | 子代理驱动开发 |
| 8 | `systematic-debugging` | 系统化调试 |
| 9 | `test-driven-development` | 测试驱动开发 (TDD) |
| 10 | `using-git-worktrees` | Git 工作区管理 |
| 11 | `using-superpowers` | Superpowers 使用说明 |
| 12 | `verification-before-completion` | 完成前验证 |
| 13 | `writing-plans` | 编写实现计划 |
| 14 | `writing-skills` | 编写技能 |

### 🎓 张雪峰视角技能 (1 个)

| # | 技能名称 | 功能描述 |
|---|----------|----------|
| 1 | `zhangxuefeng-perspective` | 张雪峰教育/职业规划视角 |

### 🔧 其他技能 (16 个)

包括：`docx`, `artifacts-builder`, `pptx`, `pdf-tools`, `text-generator` 等

## 🚀 使用方法

### 方式 1: 运行交互式演示

```bash
cd /Users/gechunfa1/Documents/ai-code/Mini-Agent/examples
python3 10_skill_integration_demo.py
```

然后在交互界面输入:
- `1` - 使用 TDD 技能
- `2` - 使用 writing-plans 技能
- `3` - 张雪峰视角分析 (多轮对话)
- `4` - 手动查看技能内容
- `5` - 查看所有技能
- `6` - 使用 brainstorming 技能
- `技能名称` - 直接查看技能详情
- `/bye` - 退出

### 方式 2: 运行测试脚本

```bash
cd /Users/gechunfa1/Documents/ai-code/Mini-Agent/examples
python3 test_superpowers_skills.py
```

## 🔍 核心实现

### 1. SkillLoader 配置

```python
from mini_agent.tools.skill_loader import SkillLoader

skills_dir = "/Users/gechunfa1/Documents/ai-code/Mini-Agent/mini_agent/skills"
loader = SkillLoader(skills_dir)
skills = loader.discover_skills()
```

### 2. 系统 Prompt 生成

```python
system_prompt = f"""你是专业 AI 助手。
    思考过程放在 <thinking>...</thinking> 内，再给回答。
    可生成文件、执行命令。

    ## 可用技能
    你可以使用专业技能来执行特定任务。每个技能提供专家级的任务指导。
    当你需要使用某个技能时，调用 `get_skill` 工具获取完整的指导内容。

    {loader.get_skills_metadata_prompt()}
    """
```

### 3. 集成 GetSkillTool

```python
from mini_agent.tools.skill_tool import GetSkillTool

agent = Agent(
    llm_client=qwen_35b_llm_client,
    tools=[
        BashTool(), 
        BashOutputTool(), 
        BashKillTool(), 
        ReadTool(), 
        WriteTool(), 
        EditTool(),
        SessionNoteTool(),
        RecallNoteTool(memory_file="/path/to/memory.json"),
        GetSkillTool(loader)  # 👈 关键
    ],
    max_steps=100,
    system_prompt=system_prompt,
    workspace_dir="./workspace",
)
```

### 4. 手动获取技能

```python
# 获取技能
skill = loader.get_skill("test-driven-development")

# 查看技能详情
print(skill.name)
print(skill.description)
print(skill.to_prompt())
```

## 🎯 典型使用场景

### 场景 1: 测试驱动开发

```
用户输入："请使用 test-driven-development 技能，为 '计算两个数之和' 的功能编写测试用例"

Agent 行为:
1. 调用 get_skill 工具获取 TDD 指导
2. 按照 TDD 流程编写测试
3. 执行测试并验证
```

### 场景 2: 编写实现计划

```
用户输入："请使用 writing-plans 技能，为 '创建一个用户登录系统' 编写实现计划"

Agent 行为:
1. 调用 get_skill 工具获取计划编写指导
2. 分析需求和功能点
3. 生成详细的实现计划
4. 提供技术选型建议
```

### 场景 3: 张雪峰视角分析

```
用户输入："请用张雪峰的视角来分析：现在考研热，我该不该考研？"

Agent 行为:
1. 调用 get_skill 工具获取张雪峰思维框架
2. 按照其独特视角分析问题
3. 提供务实的建议
```

## 📊 验证结果

```bash
$ python3 test_superpowers_skills.py

======================================================================
Superpowers Skill 集成测试
======================================================================

✅ 总技能数：31
   - Superpowers: 14
   - 张雪峰：1
   - 其他：16

✅ 所有关键技能已加载!
✅ GetSkillTool 功能正常
✅ 技能元数据 Prompt 生成成功 (7221 字符)
✅ Agent 集成验证通过
```

## 🔧 Git Submodule 配置

```gitmodules
[submodule "mini_agent/skills"]
    path = mini_agent/skills
    url = https://github.com/anthropics/skills.git

[submodule "mini_agent/skills/superpowers"]
    path = mini_agent/skills/superpowers
    url = https://github.com/obra/superpowers.git
```

## 🔄 更新技能集

```bash
# 更新 Superpowers 技能到最新版本
cd /Users/gechunfa1/Documents/ai-code/Mini-Agent
git submodule update --remote mini_agent/skills/superpowers
git add mini_agent/skills/superpowers
git commit -m "Update Superpowers skills to latest version"
git push
```

## 📝 注意事项

1. **技能加载**: 确保 Git submodule 已正确初始化
2. **Prompt 管理**: 技能元数据会自动包含在系统 Prompt 中，但内容较长
3. **Token 消耗**: 调用 `get_skill` 会获取完整技能内容，注意 Token 限制
4. **多轮对话**: 张雪峰视角支持多轮对话，建议保持会话状态
5. **错误处理**: 当技能未找到时，会提示可用技能列表

## 📖 相关资源

- Superpowers 官方仓库：https://github.com/obra/superpowers
- Anthropic Skills: https://github.com/anthropics/skills
- Mini-Agent 文档：`/docs/`

## ✨ 扩展开发

如需添加自定义技能:

1. 在 `mini_agent/skills/` 下创建新技能目录
2. 添加 `SKILL.md` 文件描述技能功能
3. 技能会自动被 `SkillLoader` 发现
4. 重启应用即可使用

---

**版本**: v1.0  
**最后更新**: 2024  
**集成状态**: ✅ 已完成并测试通过
