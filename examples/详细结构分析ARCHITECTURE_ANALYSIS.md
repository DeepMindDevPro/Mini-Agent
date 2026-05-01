# Mini-Agent 架构设计分析

## 项目概述

Mini-Agent 是一个基于 MiniMax M2.5 模型构建的轻量级但功能完整的 AI Agent 框架，采用 Anthropic 兼容 API，支持 interleaved thinking（思维链）机制，为复杂长任务提供强大的推理能力。

---

## 一、整体分层架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                        接入层 (Entry Layer)                          │
│  ┌─────────────────────────────────────┐  ┌───────────────────────┐ │
│  │     CLI 模式 (cli.py)                │  │   ACP 服务器 (acp/)    │ │
│  │  - prompt_toolkit 交互式终端         │  │  - Zed Editor 集成     │ │
│  │  - 命令处理 (/help /clear /stats)    │  │  - Agent Communication │ │
│  │  - Esc 键取消监听                    │  │  Protocol 标准支持     │ │
│  └─────────────────────────────────────┘  └───────────────────────┘ │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                     Agent 核心执行层 (agent.py)                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    ReAct Execution Loop                       │   │
│  │  User Input → LLM Call → Tool Execution → Result → Iterate   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                       │
│  核心功能：                                                           │
│  - Token 管理与上下文摘要                                              │
│  - 异步任务取消控制 (asyncio.Event)                                   │
│  - 消息历史管理 (Message Queue)                                        │
│  - 步骤限制与超时控制                                                  │
└─────────────────────┬─────────────────────────────────────────────────┘
                      │
        ┌─────────────┴─────────────┐
        │                           │
┌───────▼──────────────┐    ┌──────▼─────────────────────────────┐
│    LLM 客户端层        │    │        工具系统层 (tools/)          │
│  (llm/*.py)          │    │                                    │
│  ┌─────────────────┐ │    │  ┌──────────────────────────────┐ │
│  │LLMClient (Wrapper)│ │    │  │  核心工具 (Core Tools)      │ │
│  └─────────────────┘ │    │  │  - FileTool (读写/编辑)     │ │
│  ┌─────────────────┐ │    │  │  - BashTool (终端命令)      │ │
│  │ AnthropicClient │ │    │  │  - NoteTool (记忆管理)      │ │
│  │ (支持 thinking) │ │    │  │  - SkillTool (技能调用)     │ │
│  └─────────────────┘ │    │  └──────────────────────────────┘ │
│  ┌─────────────────┐ │    │  ┌──────────────────────────────┐ │
│  │ OpenAIClient    │ │    │  │  扩展工具 (Extension Tools)  │ │
│  │ (HTTP 兼容)      │ │    │  │  - MCPTool (动态代理)       │ │
│  └─────────────────┘ │    │  │  - 自定义工具注册            │ │
│  ┌─────────────────┐ │    │  └──────────────────────────────┘ │
│  │ OllamaClient    │ │    │                                    │
│  │ (本地模型)       │ │    │  工具接口规范：                    │ │
│  └─────────────────┘ │    │  - name, description, parameters  │ │
└───────────────────────┘    │  - execute(**kwargs) → ToolResult│
        │                    │  - to_schema() / to_openai_schema()│
┌───────▼─────────────────────────────────────────────────────────┐
│              基础设施层 (Infrastructure)                          │
│  ┌──────────────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐  │
│  │ config.py        │ │ retry.py │ │logger.py │ │schema/     │  │
│  │ (Pydantic 配置)  │ │ (指数退避)│ │ (详细日志)│ │ (数据模型) │  │
│  └──────────────────┘ └──────────┘ └──────────┘ └────────────┘  │
│  ┌──────────────────┐                                              │
│  │ utils/           │                                              │
│  │ (终端工具)        │                                              │
│  └──────────────────┘                                              │
└───────────────────────────────────────────────────────────────────┘
```

---

## 二、核心组件详解

### 2.1 接入层 (Entry Layer)

#### 2.1.1 CLI 模式 (cli.py)

**主流程：**
```python
main()
  ├─ parse_args()                    # 解析 --workspace, --task, --log
  └─ asyncio.run(run_agent())
       ├─ Config.from_yaml()         # 加载配置（3 级优先级搜索）
       ├─ LLMClient()                # 初始化 LLM 客户端
       ├─ initialize_base_tools()    # 加载基础工具（file/bash/note）
       ├─ add_workspace_tools()      # 加载 workspace 相关工具
       ├─ Agent()                    # 创建 Agent 实例
       └─ 交互循环 (PromptSession)
            ├─ /help /clear /stats /log 命令处理
            ├─ Esc 键监听线程 (threading) → cancel_event
            └─ asyncio.create_task(agent.run())
```

**关键技术点：**
- **Prompt_toolkit**: 实现历史记录、自动补全、多行输入
- **非侵入式取消**: Esc 键通过独立线程监听，设置 `asyncio.Event` 实现优雅退出
- **异步集成**: 所有工具调用和 LLM 请求均使用 `async/await`

#### 2.1.2 ACP 模式 (acp/server.py)

支持 [Agent Communication Protocol (ACP)](https://github.com/modelcontextprotocol/protocol)，用于与 Zed Editor 等编辑器集成：

```python
run_acp_server()
  └─ AgentSideConnection(MiniMaxACPAgent)
       ├─ initialize()    # 协议握手
       ├─ newSession()    # 为每个会话创建独立 Agent 实例
       ├─ prompt()        # 处理用户输入，执行 _run_turn()
       └─ cancel()        # 设置取消标志
```

**优势：**
- 符合 MCP 标准协议，便于编辑器集成
- 每个会话隔离，避免状态污染
- 通过 stdio 与编辑器通信，轻量高效

---

### 2.2 Agent 核心执行层

#### 2.2.1 ReAct 执行循环

```python
async def run(self, cancel_event: Optional[asyncio.Event] = None) -> str:
    """执行 Agent 循环，直到任务完成或达到最大步数"""
    
    while step < self.max_steps:
        # 1. 检查取消
        if self._check_cancelled():
            self._cleanup_incomplete_messages()
            return "Task cancelled by user."
        
        # 2. Token 检查与上下文摘要
        await self._summarize_messages()
        
        # 3. LLM 调用
        response = await self.llm.generate(messages=self.messages, tools=tool_list)
        
        # 4. 若无 tool_calls → 任务完成
        if not response.tool_calls:
            return response.content
        
        # 5. 并行执行所有 tool_calls
        for tool_call in response.tool_calls:
            tool = self.tools[tool_call.function.name]
            result = await tool.execute(**tool_call.function.arguments)
            
            # 追加 ToolResult 到消息历史
            self.messages.append(Message(
                role="tool",
                content=result.content,
                tool_call_id=tool_call.id
            ))
```

**执行流程特性：**
- **并行工具执行**: 一次 LLM 调用可能返回多个 tool_calls，并发执行以提高效率
- **异常捕获**: 工具执行异常被捕获并转换为失败的 `ToolResult`，保证循环继续
- **日志记录**: 每个请求、响应、工具调用都有详细日志

#### 2.2.2 Token 管理与上下文摘要

**触发条件：**
- 本地估算 token 数 > `token_limit` (默认 24000)
- API 返回的 `total_tokens` > `token_limit`

**摘要策略：**
```python
async def _summarize_messages(self):
    """
    摘要策略 (Agent mode):
    - 保留所有 user 消息（用户意图）
    - 压缩每轮 user-user 之间的 agent 执行过程
    - 结构：system → user1 → summary1 → user2 → summary2 → ...
    """
    
    user_indices = [i for i, msg in enumerate(self.messages) if msg.role == "user"]
    
    for i, user_idx in enumerate(user_indices):
        # 提取本轮执行消息
        execution_messages = self.messages[user_idx+1 : next_user_idx]
        
        # 调用 LLM 生成摘要
        summary = await self._create_summary(execution_messages)
        new_messages.append(Message(role="user", content=f"[Summary]\n{summary}"))
```

**关键技术点：**
- **精确 Token 统计**: 使用 `tiktoken` (cl100k_base 编码器)，与 GPT-4/Claude/M2 兼容
- **双检查机制**: 本地估算 + API 返回双重验证
- **跳过连续摘要**: `_skip_next_token_check` 避免频繁触发摘要

#### 2.2.3 消息历史管理

**消息结构：**
```
[system] 
  → [user₁] 
  → [assistant] (content, thinking, tool_calls)
  → [tool] (result of tool_call_1)
  → [tool] (result of tool_call_2)
  → [user₂] 
  → [assistant]
  → ...
```

**消息类型 (schema.py):**
```python
@dataclass
class Message:
    role: str  # "system", "user", "assistant", "tool"
    content: str | list[dict]
    thinking: str | None = None
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None
    name: str | None = None
```

---

### 2.3 LLM 客户端层

#### 2.3.1 架构设计

```
LLMClient (llm_wrapper.py)  # 统一入口
  ├─ detect_domain(api_base) → 自动选择 API 格式
  └─ 路由到具体实现：
       ├─ AnthropicClient (anthropic_client.py)
       │  - 使用 anthropic SDK
       │  - 支持 thinking blocks（思维链）
       │  - 完整兼容 Claude API
       ├─ OpenAIClient (openai_client.py)
       │  - 使用 httpx 直接 HTTP 请求
       │  - 兼容 OpenAI 格式
       └─ OllamaClient (ollama_client.py)
          - 本地 Ollama 服务
          - 支持离线推理
```

#### 2.3.2 消息格式转换

**内部消息 → Anthropic 格式：**
```python
# 工具结果转换
Message(role="tool") 
  → Anthropic: role="user", content=[{type:"tool_result"}]

# 思考链转换
Message(thinking="...")
  → Anthropic: content=[
      {type:"thinking", text:"..."},
      {type:"text", text:"..."},
      {type:"tool_use", id: "..."}
    ]
```

#### 2.3.3 重试机制 (retry.py)

```python
@async_retry(
    max_retries=3,
    initial_delay=1.0,
    max_delay=60.0,
    exponential_base=2.0
)
async def generate(...):
    ...

# 指数退避策略
delay = initial_delay × (base ^ attempt)
# 示例：1.0, 2.0, 4.0, 8.0... (上限 60s)
```

---

### 2.4 工具系统层

#### 2.4.1 工具基类

```python
class Tool:
    @property
    def name(self) -> str: ...
    
    @property
    def description(self) -> str: ...
    
    @property
    def parameters(self) -> dict[str, Any]: ...
    
    async def execute(self, *args, **kwargs) -> ToolResult: ...
    
    def to_schema(self) -> dict[str, Any]: ...       # Anthropic 格式
    def to_openai_schema(self) -> dict[str, Any]: ... # OpenAI 格式
```

#### 2.4.2 工具分类

| 类别 | 工具 | 特点 |
|------|------|------|
| **文件操作** | `ReadTool`, `WriteTool`, `EditTool` | 相对路径基于 workspace_dir；读文件带行号；限制 32K token |
| **Shell** | `BashTool`, `BashOutputTool`, `BashKillTool` | 支持前台/后台进程；跨平台 (bash/PowerShell)；后台进程通过 bash_id 管理 |
| **记忆** | `SessionNoteTool`, `RecallNoteTool` | JSON 文件持久化到 `.agent_memory.json`；带时间戳和分类标签 |
| **技能** | `GetSkillTool` | 渐进式披露：System Prompt 注入摘要，按需加载完整 SKILL.md |
| **MCP** | `MCPTool` | 动态代理 MCP Server 工具；支持 stdio/SSE/HTTP 三种传输；超时保护 |

#### 2.4.3 MCP 工具加载流程

```python
load_mcp_tools_async(config_path)
  ├─ 读取 mcp.json (fallback: mcp-example.json)
  ├─ 对每个 server:
  │   └─ MCPServerConnection.connect()
  │       ├─ asyncio.timeout(connect_timeout)
  │       ├─ stdio_client / sse_client / streamablehttp_client
  │       ├─ ClientSession.initialize()
  │       └─ ClientSession.list_tools() → 生成 MCPTool 列表
  └─ 全局注册 _mcp_connections (用于 cleanup)
```

**支持的服务类型：**
- Git MCP: 代码仓库操作
- Web Search: 网络搜索
- File System: 文件系统访问
- 自定义 MCP Server

#### 2.4.4 Skills 加载流程

```python
SkillLoader.discover_skills()
  └─ 递归扫描 skills/ 目录中的 SKILL.md
       ├─ 解析 YAML frontmatter (name, description, allowed-tools)
       ├─ _process_skill_paths() 将相对路径替换为绝对路径
       └─ 生成 Skill 对象存入 loaded_skills 字典
```

**渐进式披露 (Progressive Disclosure):**
- **Level 1**: System Prompt 中注入所有技能的 `name + description`，让 Agent 知晓可用技能
- **Level 2**: 调用 `GetSkillTool(skill_name)` 时返回完整 `SKILL.md` 内容

---

## 三、配置系统

### 3.1 配置结构

```python
class Config(BaseModel):
    llm: LLMConfig
    agent: AgentConfig
    tools: ToolsConfig
    
    class LLMConfig(BaseModel):
        api_key: str
        api_base: str = "https://api.minimax.io"
        model: str = "MiniMax-M2.5"
        provider: str = "anthropic"  # "anthropic" or "openai"
        retry: RetryConfig
    
    class AgentConfig(BaseModel):
        max_steps: int = 50
        workspace_dir: str = "./workspace"
        system_prompt_path: str = "system_prompt.md"
    
    class ToolsConfig(BaseModel):
        enable_file_tools: bool = True
        enable_bash: bool = True
        enable_note: bool = True
        enable_skills: bool = True
        skills_dir: str = "./skills"
        enable_mcp: bool = True
        mcp_config_path: str = "mcp.json"
        mcp: MCPConfig
```

### 3.2 配置文件优先级

```python
find_config_file(filename):
  1. ./mini_agent/config/{filename}          # 开发模式（当前目录）
  2. ~/.mini-agent/config/{filename}         # 用户全局配置
  3. <package>/mini_agent/config/{filename}  # 已安装包
```

### 3.3 配置示例 (config.yaml)

```yaml
api_key: "YOUR_API_KEY_HERE"
api_base: "https://api.minimax.io"
model: "MiniMax-M2.5"
provider: "anthropic"

max_steps: 100
workspace_dir: "./workspace"

retry:
  enabled: true
  max_retries: 3
  initial_delay: 1.0
  max_delay: 60.0
  exponential_base: 2.0

tools:
  enable_file_tools: true
  enable_bash: true
  enable_note: true
  enable_skills: true
  skills_dir: "./skills"
  enable_mcp: true
  mcp_config_path: "mcp.json"
  
  mcp:
    connect_timeout: 10.0
    execute_timeout: 60.0
    sse_read_timeout: 120.0
```

---

## 四、数据流向总览

```
用户输入
   │
   ▼
┌──────────────────┐
│ CLI/ACP 接入层     │
└────────┬─────────┘
         │ Message(role="user", content=...)
         ▼
┌─────────────────────────────┐
│ Agent.run()                 │
│  ┌──────────────────────┐   │
│  │ 消息历史管理         │   │
│  │ - 追加 user 消息      │   │
│  │ - Token 检查 & 摘要    │   │
│  └──────────┬───────────┘   │
│             │               │
│             ▼               │
│  ┌──────────────────────┐   │
│  │ LLMClient.generate() │   │ ◄────────┐
│  │   LLMResponse        │   │          │
│  │   - content          │   │          │
│  │   - thinking         │   │          │
│  │   - tool_calls[]     │   │          │
│  │   - usage            │   │          │
│  └──────────┬───────────┘   │          │
└─────────────│────────────────┘          │
              │                           │
              ├─ 无 tool_calls?           │
              │    │                      │
              │    ├─ YES → 返回 content  │  │
              │    │                     │  │
              │    └─ NO ─────────┐      │  │
              │                   │      │  │
              ▼                   ▼      │  │
        ┌────────────────────────────┐   │  │
        │  并行执行 tool_calls[]     │   │  │
        │  ┌────────────────────┐   │   │  │
        │  │ Tool.execute()     │   │   │  │
        │  │ → ToolResult       │   │   │  │
        │  └────────┬───────────┘   │   │  │
        │           │               │   │  │
        │           ▼               │   │  │
        │  Message(role="tool") ────┘   │  │
        └───────────────────────────────┘  │
                                           │
                                    迭代到
                                    任务完成
```

---

## 五、关键设计决策

| 设计点 | 决策 | 原因 |
|--------|------|------|
| **消息摘要策略** | 按用户对话轮次分段摘要 | 保留用户意图，压缩执行过程 |
| **Token 计数** | tiktoken + API 上报双重检查 | 精确控制，避免超限 |
| **工具取消** | asyncio.Event + 独立线程 | 不阻塞事件循环，优雅退出 |
| **MCP 连接** | AsyncExitStack 全局管理 | 确保进程退出时资源释放 |
| **技能加载** | 渐进式披露（Level 1/2） | System Prompt 不膨胀，按需加载 |
| **LLM 路由** | 域名检测自动选择 API 格式 | 用户只需填 api_base，无需关心格式 |
| **并行工具** | 并发执行多个 tool_calls | 提高效率，减少等待时间 |
| **异常处理** | 工具异常 → 失败 ToolResult | 保证循环继续，不中断执行 |
| **日志系统** | 详细请求/响应/工具日志 | 便于调试和审计 |

---

## 六、技术栈

| 层次 | 技术选型 |
|------|----------|
| **语言** | Python 3.10+ |
| **异步** | asyncio / aiohttp |
| **配置** | Pydantic v2 + YAML |
| **LLM SDK** | anthropic, httpx |
| **CLI** | prompt_toolkit |
| **Token 统计** | tiktoken |
| **协议** | ACP / MCP |
| **测试** | pytest |
| **依赖管理** | uv / pip |

---

## 七、扩展性与定制

### 7.1 添加新工具

```python
from mini_agent.tools.base import Tool, ToolResult

class MyCustomTool(Tool):
    @property
    def name(self) -> str:
        return "my_custom_tool"
    
    @property
    def description(self) -> str:
        return "My custom tool description"
    
    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "param1": {"type": "string"}
            },
            "required": ["param1"]
        }
    
    async def execute(self, param1: str) -> ToolResult:
        # 实现业务逻辑
        result = "Success"
        return ToolResult(success=True, content=result)
```

### 7.2 自定义 LLM 客户端

```python
from mini_agent.llm.base import LLMClientBase
from mini_agent.schema import LLMResponse, Message

class MyLLMClient(LLMClientBase):
    async def generate(self, messages: list[Message], tools=None) -> LLMResponse:
        # 实现自定义 LLM 调用
        ...
    
    def _prepare_request(self, messages, tools) -> dict:
        ...
    
    def _convert_messages(self, messages) -> tuple:
        ...
```

### 7.3 集成 Skills

在 `skills/` 目录下创建 `SKILL.md`：

```markdown
---
name: My Skill
description: 执行某项特定任务
allowed-tools:
  - read_file
  - write_file
---

# My Skill Guide

这里是技能的具体使用指南...
```

---

## 八、测试与验证

### 8.1 测试覆盖

- ✅ **单元测试**: Tool 类、LLM 客户端
- ✅ **功能测试**: Session Note、MCP 加载
- ✅ **集成测试**: Agent 端到端执行
- ✅ **外部服务**: Git MCP Server 加载

### 8.2 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行核心功能测试
pytest tests/test_agent.py tests/test_note_tool.py -v
```

---

## 九、总结

Mini-Agent 的架构设计体现了以下核心原则：

1. **简洁性**: 代码结构清晰，易于理解和扩展
2. **模块化**: 各层职责明确，松耦合
3. **异步优先**: 充分利用 Python asyncio 提高并发性能
4. **可扩展性**: 插件化工具系统，支持自定义 LLM 和工具
5. **可靠性**: 完善的异常处理、重试机制和日志记录
6. **兼容性**: 支持多种 LLM API（Anthropic/OpenAI/本地）
7. **用户体验**: 优雅的 CLI 交互，可视化日志输出

该框架为构建生产级 AI Agent 提供了坚实的基础，可根据具体需求进行定制和扩展。

---

**版本**: v1.0  
**更新日期**: 2026-05-01  
**作者**: Mini-Agent Team
