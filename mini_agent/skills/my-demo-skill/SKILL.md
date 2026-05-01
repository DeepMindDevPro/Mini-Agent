---
name: my-demo-skill
description: 演示如何创建和使用自定义技能
license: MIT
---

# My Demo Skill

这是一个演示技能，展示如何创建和使用自定义技能。

## 概述

这个技能用于演示 Claude Skills 系统的功能，包括：
- 文件创建和编辑
- Bash 命令执行
- 渐进式内容披露

## 何时使用

当你需要：
1. 创建一个新文件
2. 修改现有文件
3. 执行系统命令
4. 了解技能系统的工作原理

## 执行步骤

### 1. 获取技能内容
Agent 首先需要调用 `get_skill` 工具来获取完整技能内容。

### 2. 读取相关资源
技能目录中可能包含辅助文件：
- `README.md` - 详细说明
- `examples/` - 示例代码
- `scripts/` - 可执行脚本

### 3. 执行任务
根据技能指导完成任务，可以使用的工具包括：
- BashTool - 执行命令
- ReadTool - 读取文件
- WriteTool - 写入文件
- EditTool - 编辑文件

## 示例

### 创建文件
```bash
# 创建一个简单的 Python 文件
echo "print('Hello, Skill!')" > hello.py
```

### 读取文件
```python
# 使用 ReadTool 读取文件内容
from mini_agent.tools.file_tools import ReadTool
read_tool = ReadTool()
result = read_tool.execute("hello.py")
```

## 注意事项

1. 所有文件路径相对于技能目录
2. 确保必要的工具可用
3. 遵循安全最佳实践

## 参考

- [Claude Skills 规范](https://agentskills.io/specification)
- [技能加载器](../../tools/skill_loader.py)
- [技能工具](../../tools/skill_tool.py)
