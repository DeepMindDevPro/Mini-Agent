# Mini-Agent Superpowers 技能集成指南

## 🎉 集成成功！

Superpowers 已成功集成到 Mini-Agent 项目中，提供完整的 AI 软件开发方法论框架。

---

## 📚 什么是 Superpowers？

**Superpowers** 是一个为 AI 编程代理设计的**完整软件开发方法论框架**，包含 16 个核心技能，涵盖从需求分析到代码完成的完整开发流程。

### 核心特性

- ✅ **强制工程最佳实践** - 测试驱动开发、系统化调试
- 🧠 **设计先行** - HARD-GATE 机制确保不跳过设计直接进入编码
- 🤖 **子代理驱动开发** - 两阶段审查保证代码质量
- 📋 **完整工作流** - 从头脑风暴到代码审查的 7 步流程
- 🔧 **零依赖设计** - 轻量级，易于集成

---

## 🚀 快速开始

### 1. 查看可用技能

```bash
# 运行验证脚本查看已加载的技能
python verify_superpowers_integration.py
```

### 2. 在对话中使用技能

#### 单个技能

```
使用 superpowers:brainstorming 技能帮我设计新功能
使用 superpowers:test-driven-development 实现这个功能
使用 superpowers:subagent-driven-development 执行开发计划
```

#### 完整工作流

```
请按 Superpowers 完整流程进行：
1. 先使用 brainstorming 技能进行需求分析和设计
2. 使用 writing-plans 技能制定详细计划
3. 使用 subagent-driven-development 技能执行实施
4. 最后使用 finishing-a-development-branch 技能完成分支
```

---

## 📋 技能清单

### 核心开发技能 (16 个)

| 技能 | 用途 | 描述 |
|------|------|------|
| `brainstorming` | 需求探索 | 需求分析和设计方案生成 |
| `writing-plans` | 计划制定 | 将需求分解为可执行任务 |
| `executing-plans` | 计划执行 | 在隔离会话中执行计划 |
| `subagent-driven-development` | 实施执行 | 子代理驱动开发 + 两阶段审查 |
| `test-driven-development` | TDD 执行 | 强制执行测试驱动开发 |
| `systematic-debugging` | 系统调试 | 4 阶段根因分析方法 |
| `using-git-worktrees` | Git 管理 | 隔离工作区创建和管理 |
| `finishing-a-development-branch` | 分支完成 | 验证、合并和清理 |
| `requesting-code-review` | 请求审查 | 发起代码审查流程 |
| `receiving-code-review` | 接收审查 | 处理代码审查反馈 |
| `dispatching-parallel-agents` | 并行执行 | 并发处理独立任务 |
| `verification-before-completion` | 验证检查 | 完成前的最终验证 |
| `writing-skills` | 技能编写 | 创建自定义技能 |
| `using-superpowers` | 技能发现 | 学习如何使用技能 |

### 完整技能列表

```
brainstorming
dispatching-parallel-agents
executing-plans
finishing-a-development-branch
receiving-code-review
requesting-code-review
subagent-driven-development
systematic-debugging
test-driven-development
using-git-worktrees
using-superpowers
verification-before-completion
writing-plans
writing-skills
```

---

## 🎯 核心机制详解

### 1. HARD-GATE 强制机制

```markdown
<HARD-GATE>
Do NOT invoke any implementation skill, write any code, 
scaffold any project, or take any implementation action 
until you have presented a design and the user has approved it.
</HARD-GATE>
```

**作用**:
- 确保**绝不跳过设计直接进入编码**
- 必须先呈现设计方案并获得用户批准
- 防止未经规划的开发

**实际效果**: 当你要求实现功能时，系统会先问：
1. 需求是什么？
2. 设计方案是什么？
3. 用户是否批准？

### 2. TDD 铁律

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
```

**规则**:
1. 先写测试，看到测试失败
2. 写最小代码使测试通过
3. 重构代码
4. **删除任何在测试前编写的代码**
5. 不允许例外

### 3. 系统化调试 (4 阶段)

```
阶段 1: 根因调查
  - 阅读错误信息
  - 复现问题
  - 检查最近的变更
  - 收集所有相关证据

阶段 2: 模式分析  
  - 查找参考实现
  - 对比差异
  - 理解依赖关系

阶段 3: 假设和测试
  - 提出单一假设
  - 设计最小测试验证
  - 执行并记录结果

阶段 4: 实现
  - 创建测试（如有必要）
  - 实施单一修复
  - 验证修复效果
```

**重要**: 3 次修复失败后必须**重新思考架构**，而非继续修补。

### 4. 子代理驱动开发 (两阶段审查)

```
每个任务流程:
1. 实现子代理 → 实施任务
2. 规范审查子代理 → 代码是否符合规范？
3. 代码质量审查子代理 → 代码质量如何？
4. 标记任务完成
```

**优势**:
- 每个任务独立审查
- 减少上下文污染
- 高质量可审计代码

---

## 💡 实际使用示例

### 示例 1: 新功能开发完整流程

```
用户：我需要一个用户管理系统

AI（激活 superpowers:brainstorming）:
1. 问需求：需要哪些功能？用户角色？权限级别？
2. 设计方案：数据库模型、API 设计、UI 设计
3. 等待用户批准

用户：批准设计方案

AI（激活 superpowers:writing-plans）:
1. 分解任务：
   - 任务 1: 数据库模型设计
   - 任务 2: API 端点实现
   - 任务 3: 前端组件开发
   - 任务 4: 集成测试

AI（激活 superpowers:subagent-driven-development）:
1. 对每个任务：
   - 创建子代理
   - 实施 + 测试
   - 两阶段审查
   - 完成并推进

AI（激活 superpowers:test-driven-development）:
- 强制执行 RED-GREEN-REFACTOR 循环

AI（激活 superpowers:finishing-a-development-branch）:
1. 验证所有测试
2. 决定合并策略
3. 清理工作区
```

### 示例 2: 系统调试

```
用户：这个功能报错了

AI（激活 superpowers:systematic-debugging）:
1. Phase 1 - 根因调查:
   - 让我看看错误信息...
   - 复现问题...
   - 检查最近的代码变更...

2. Phase 2 - 模式分析:
   - 查找类似的修复案例
   - 对比正确和错误的实现
   - 理解依赖关系

3. Phase 3 - 假设和测试:
   - 我假设问题是 X
   - 让我设计一个最小测试验证
   - 测试结果：验证成功/失败

4. Phase 4 - 实现:
   - 实施修复
   - 验证修复效果
   - 添加回归测试
```

---

## 🔧 技术细节

### 集成方式

- **Git Submodule**: `mini_agent/skills/superpowers`
- **技能加载**: 自动从 `SKILL.md` 文件加载
- **路径处理**: 相对路径自动转换为绝对路径

### 更新 Superpowers

```bash
cd mini_agent/skills/superpowers
git pull origin main
cd ../../..
git add superpowers
git commit -m "Update superpowers submodule to latest"
git push
```

### 验证集成

```bash
# 运行验证脚本
python verify_superpowers_integration.py

# 或使用 Mini-Agent
mini-agent
# 在对话中输入：/stats 查看已加载技能数
```

### 技能配置文件

```python
# mini_agent/config.py
Config:
    enable_skills: true
    skills_dir: "./mini_agent/skills"
```

---

## 📊 集成统计

```
总技能数：31
├─ Mini-Agent 原生技能：17
└─ Superpowers 技能：14

Superpowers 技能分类：
├─ 头脑风暴 (brainstorming): 1
├─ 计划制定 (writing-plans): 1
├─ 计划执行 (executing-plans): 1
├─ 子代理开发 (subagent-driven-development): 1
├─ TDD 执行 (test-driven-development): 1
├─ 系统调试 (systematic-debugging): 1
├─ Git 管理 (using-git-worktrees): 1
├─ 分支完成 (finishing-a-development-branch): 1
├─ 代码审查 (requesting/receiving-code-review): 2
├─ 并行执行 (dispatching-parallel-agents): 1
├─ 验证检查 (verification-before-completion): 1
├─ 技能编写 (writing-skills): 1
└─ 技能使用 (using-superpowers): 1
```

---

## 🎓 学习资源

- [Superpowers 官方文档](https://github.com/obra/superpowers)
- [Superpowers Release Notes](https://github.com/obra/superpowers/blob/main/RELEASE-NOTES.md)
- [Agent Skills Specification](https://agentskills.io/)
- [Mini-Agent 使用指南](https://github.com/obra/mini-agent)

---

## ⚠️ 注意事项

1. **技能优先级**: 当多个技能可能适用时，选择最具体的技能
2. **性能影响**: 技能加载是懒加载的，只加载实际使用的技能
3. **学习曲线**: Superpowers 有完整的方法论，建议先了解核心理念
4. **HARD-GATE**: 不要跳过设计阶段，这是质量保证的关键

---

## 🐛 故障排除

### 问题：技能未加载

```bash
# 检查技能目录
ls mini_agent/skills/superpowers/skills/

# 运行验证脚本
python verify_superpowers_integration.py

# 检查配置文件
cat mini_agent/config.py | grep enable_skills
```

### 问题：技能不工作

1. 确认技能名称正确（查看技能列表）
2. 在对话中明确提及技能名称
3. 重启 Mini-Agent 以重新加载技能

### 问题：版本过旧

```bash
cd mini_agent/skills/superpowers
git pull origin main
cd ../../..
git add superpowers
git commit -m "Update superpowers"
```

---

## 📝 未来优化

- [ ] 创建中文使用说明
- [ ] 添加实际使用示例视频
- [ ] 工作流技能组合（如 `superpowers:full-dev-flow`）
- [ ] 项目特定技能扩展
- [ ] 性能优化（懒加载大型技能）

---

**创建日期**: 2026-04-26  
**集成方式**: Git Submodule  
**版本**: Superpowers v5.0.7  
**Mini-Agent 版本**: 0.1.0
