# Thinking 内容流转完整分析

## 概述

本文档详细分析 `thinking` 内容在四个 LLM 客户端实现中的流转机制：
- **AnthropicClient** - 使用 Anthropic 原生的 `type="thinking"` 内容块
- **OpenAIClient** - 使用 OpenAI 的 `reasoning_details` 字段
- **LocalQwenClient** - 混合支持（正则解析 `<thinking>` 标签 + 原生字段）
- **OllamaClient** - 混合支持（`reasoning_details` + `reasoning` 字段）

## 核心 Schema

所有客户端统一使用 `schema.py` 中定义的内部协议：

```python
class Message(BaseModel):
    role: str  # "system", "user", "assistant", "tool"
    content: str | list[dict[str, Any]]
    thinking: str | None  # 思考内容
    tool_calls: list[ToolCall] | None
    tool_call_id: str | None

class LLMResponse(BaseModel):
    content: str
    thinking: str | None  # 思考内容
    tool_calls: list[ToolCall] | None
    finish_reason: str
    usage: TokenUsage | None
```

**关键点**：
- `Message.thinking` 是内部协议中的**一等公民**，与 `content` 完全分离
- `LLMResponse.thinking` 保存解析出的思考内容
- 所有客户端在转换时都维护这个统一的内部表示

---

## 1. AnthropicClient 的实现

### 1.1 请求流转 (Message → API)

```
内部 Message 对象
├── role: "assistant"
├── thinking: "首先分析用户需求..."
├── content: "根据您的需求，我推荐..."
└── tool_calls: [ToolCall(...)]
       ↓
_convert_messages() 转换
       ↓
Anthropic API 格式
├── role: "assistant"
└── content: [
       {"type": "thinking", "thinking": "首先分析用户需求..."},
       {"type": "text", "text": "根据您的需求，我推荐..."},
       {"type": "tool_use", "id": "...", "name": "...", "input": {...}}
   ]
```

**关键代码**：
```python
# anthropic_client.py:134-158
if msg.role == "assistant" and (msg.thinking or msg.tool_calls):
    content_blocks = []
    
    # 1. 添加 thinking 块
    if msg.thinking:
        content_blocks.append({"type": "thinking", "thinking": msg.thinking})
    
    # 2. 添加 text 块
    if msg.content:
        content_blocks.append({"type": "text", "text": msg.content})
    
    # 3. 添加 tool_use 块
    if msg.tool_calls:
        for tool_call in msg.tool_calls:
            content_blocks.append({
                "type": "tool_use",
                "id": tool_call.id,
                "name": tool_call.function.name,
                "input": tool_call.function.arguments,
            })
    
    api_messages.append({"role": "assistant", "content": content_blocks})
```

### 1.2 响应流转 (API → LLMResponse)

```
Anthropic API 响应
├── content: [
       {"type": "thinking", "thinking": "首先分析用户需求..."},
       {"type": "text", "text": "根据您的需求..."},
       {"type": "tool_use", "id": "...", ...}
   ]
       ↓
_parse_response() 解析
       ↓
LLMResponse 对象
├── thinking: "首先分析用户需求..."
├── content: "根据您的需求..."
└── tool_calls: [ToolCall(...)]
```

**关键代码**：
```python
# anthropic_client.py:202-255
for block in response.content:
    if block.type == "text":
        text_content += block.text
    elif block.type == "thinking":
        thinking_content += block.thinking  # 提取 thinking 内容
    elif block.type == "tool_use":
        # 解析 tool_use 块
        tool_calls.append(ToolCall(...))

return LLMResponse(
    content=text_content,
    thinking=thinking_content if thinking_content else None,
    tool_calls=tool_calls if tool_calls else None,
    ...
)
```

### 1.3 数据流图

```
┌─────────────────────────────────────────────────────────────┐
│                    多轮对话流程 (Anthropic)                   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Turn 1: User Message                                         │
│  ┌─────────────┐                                            │
│  │ Message     │ → role: "user", content: "帮我分析..."      │
│  └─────────────┘                                            │
│       ↓ _convert_messages()                                  │
│  ┌─────────────┐                                            │
│  │ API Message │ → role: "user", content: "帮我分析..."      │
│  └─────────────┘                                            │
│                                                              │
│  Turn 1: Assistant Response                                   │
│  ┌─────────────┐                                            │
│  │ API Message │ → role: "assistant", content: [              │
│  │              │   {"type": "thinking", ...},               │
│  │              │   {"type": "text", ...}                    │
│  │              │ ]                                          │
│  └─────────────┘                                            │
│       ↓ _parse_response()                                    │
│  ┌─────────────┐                                            │
│  │LLMResponse  │ → content: "...", thinking: "...",          │
│  │             │   tool_calls: [...]                         │
│  └─────────────┘                                            │
│       ↓ MessageHistory 存储                                   │
│  ┌─────────────┐                                            │
│  │  Message    │ → role: "assistant", thinking: "...",       │
│  │  (History)  │   content: "...", tool_calls: [...]         │
│  └─────────────┘                                            │
│                                                              │
│  Turn 2: Assistant Response (with reasoning_details)          │
│  ┌─────────────┐                                            │
│  │ Message     │ → role: "assistant", thinking: "继续分析..."  │
│  │  (History)  │   content: "下一步..."                      │
│  └─────────────┘                                            │
│       ↓ _convert_messages()                                  │
│  ┌─────────────┐                                            │
│  │ API Message │ → role: "assistant",                         │
│  │             │   content: [{"type": "thinking", ...}]      │
│  └─────────────┘                                            │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. OpenAIClient 的实现

### 2.1 请求流转 (Message → API)

```
内部 Message 对象
├── role: "assistant"
├── thinking: "首先分析..."
├── content: "推荐方案..."
└── tool_calls: [ToolCall(...)]
       ↓
_convert_messages() 转换
       ↓
OpenAI API 格式
├── role: "assistant"
├── content: "推荐方案..."
├── tool_calls: [{"id": "...", "type": "function", ...}]
└── reasoning_details: [{"text": "首先分析..."}]  ← 关键！
```

**关键代码**：
```python
# openai_client.py:136-168
elif msg.role == "assistant":
    assistant_msg = {"role": "assistant"}
    
    # 添加 content
    if msg.content:
        assistant_msg["content"] = msg.content
    
    # 添加 tool_calls
    if msg.tool_calls:
        assistant_msg["tool_calls"] = [...]
    
    # 添加 reasoning_details（关键！）
    if msg.thinking:
        assistant_msg["reasoning_details"] = [{"text": msg.thinking}]
    
    api_messages.append(assistant_msg)
```

**重要说明**：
```python
# 这是 Interleaved Thinking 的关键！
# 必须将包含 reasoning_details 的完整 message
# 保留在 Message History 中，并在下一轮传入模型
# 否则思考链会中断
```

### 2.2 响应流转 (API → LLMResponse)

```
OpenAI API 响应
├── choices[0].message
│   ├── content: "推荐方案..."
│   ├── reasoning_details: [{"text": "首先分析..."}]  ← 关键！
│   └── tool_calls: [...]
       ↓
_parse_response() 解析
       ↓
LLMResponse 对象
├── thinking: "首先分析..."
├── content: "推荐方案..."
└── tool_calls: [ToolCall(...)]
```

**关键代码**：
```python
# openai_client.py:218-225
message = response.choices[0].message

# 提取 content
text_content = message.content or ""

# 从 reasoning_details 提取 thinking
thinking_content = ""
if hasattr(message, "reasoning_details") and message.reasoning_details:
    for detail in message.reasoning_details:
        if hasattr(detail, "text"):
            thinking_content += detail.text

return LLMResponse(
    content=text_content,
    thinking=thinking_content if thinking_content else None,
    ...
)
```

### 2.3 请求参数中的 reasoning_split

```python
# openai_client.py:68-70
params = {
    "model": self.model,
    "messages": api_messages,
    "extra_body": {"reasoning_split": True},  # ← 启用思考内容分离
}
```

---

## 3. LocalQwenClient 的实现

### 3.1 请求流转 (Message → API)

```
内部 Message 对象
├── role: "assistant"
├── thinking: "首先分析..."
├── content: "推荐方案..."
└── tool_calls: [ToolCall(...)]
       ↓
_convert_messages() 转换
       ↓
OpenAI Compatible API 格式
├── role: "assistant"
├── content: "推荐方案..."
├── tool_calls: [...]
└── reasoning: "首先分析..."  ← Qwen 原生字段
```

**关键代码**：
```python
# local_qwen_client.py:109-111
if msg.thinking:
    assistant_msg["reasoning"] = msg.thinking  # 使用 reasoning 字段
api_messages.append(assistant_msg)
```

### 3.2 请求参数配置

```python
# local_qwen_client.py:45-53
params = {
    "model": self.model,
    "messages": api_messages,
    "extra_body": {
        "thinking": True,        # Qwen 官方
        "reasoning": True,       # vLLM/SGLang
        "enable_thinking": True, # 早期版本
    },
}

if tools:
    params["tools"] = self._convert_tools(tools)
```

### 3.3 响应流转 (API → LLMResponse)

```
本地 Qwen API 响应
├── choices[0].message
│   ├── content: "<thinking>首先分析...</thinking>推荐方案..."  ← 或分离字段
│   └── reasoning: "首先分析..."  ← 或原生字段
       ↓
_parse_response() 解析
       ↓
双重解析策略：
1. 优先正则解析 <thinking>...</thinking> 标签
2. 兜底读取 reasoning/thinking 原生字段
       ↓
LLMResponse 对象
├── thinking: "首先分析..."
├── content: "推荐方案..."  ← 已移除 thinking 标签
└── tool_calls: [ToolCall(...)]
```

**关键代码**：
```python
# local_qwen_client.py:134-147
text_content = message.content or ""

# 1. 优先尝试解析 <thinking> 标签
thinking_match = re.search(r'<thinking>(.*?)</thinking>', text_content, re.DOTALL)
if thinking_match:
    thinking_content = thinking_match.group(1).strip()
    # 从 content 中移除 thinking 标签及内容
    text_content = re.sub(r'<thinking>.*?</thinking>', '', text_content, flags=re.DOTALL).strip()
else:
    # 2. 兜底：尝试原生 reasoning/thinking 字段
    thinking_content = (
        getattr(message, "reasoning", None) or
        getattr(message, "thinking", None) or
        ""
    ).strip() or None
```

**注意**：推理模式与工具调用互斥
```python
# local_qwen_client.py:43-44
enable_thinking = tools is None  # 有工具时可能不启用思考
```

---

## 4. OllamaClient 的实现

### 4.1 请求流转 (Message → API)

```
内部 Message 对象
├── role: "assistant"
├── thinking: "首先分析..."
├── content: "推荐方案..."
└── tool_calls: [ToolCall(...)]
       ↓
_convert_messages() 转换
       ↓
Ollama API 格式
├── role: "assistant"
├── content: "推荐方案..."
├── tool_calls: [...]
└── reasoning_details: [{"text": "首先分析..."}]  ← MiniMax 兼容
```

**关键代码**：
```python
# ollama_client.py:127-130
if msg.thinking:
    assistant_msg["reasoning_details"] = [{"text": msg.thinking}]
api_messages.append(assistant_msg)
```

### 4.2 请求参数配置

```python
# ollama_client.py:62-66
params = {
    "model": self.model,
    "messages": api_messages,
    "extra_body": {
        "reasoning_split": True,  # 思考内容分离
        "thinking": True          # 开启思考模式
    }
}
```

### 4.3 响应流转 (API → LLMResponse)

```
Ollama API 响应
├── choices[0].message
│   ├── content: "推荐方案..."
│   ├── reasoning_details: [{"text": "首先分析..."}]  ← MiniMax 兼容
│   └── reasoning: "首先分析..."  ← Qwen 原生字段
       ↓
_parse_response() 解析
       ↓
混合解析策略：
1. 优先适配 MiniMax 的 reasoning_details
2. 同时适配 Ollama Qwen3.5 的 reasoning 字段
       ↓
LLMResponse 对象
├── thinking: "首先分析..."
├── content: "推荐方案..."
└── tool_calls: [ToolCall(...)]
```

**关键代码**：
```python
# ollama_client.py:157-167
thinking_content = ""

# 1. 适配 MiniMax 的 reasoning_details
if hasattr(message, "reasoning_details") and message.reasoning_details:
    for detail in message.reasoning_details:
        if hasattr(detail, "text"):
            thinking_content += detail.text

# 2. 适配 Ollama Qwen3.5 的 reasoning 字段
if hasattr(message, "reasoning") and message.reasoning:
    thinking_content = message.reasoning.strip()
```

---

## 5. 对比总结

### 5.1 请求转换对比

| 客户端 | 请求格式 | thinking 位置 | 说明 |
|--------|---------|--------------|------|
| **Anthropic** | Anthropic 格式 | `content[{type: "thinking"}]` | 内容块模式 |
| **OpenAI** | OpenAI 格式 | `reasoning_details[{text: ...}]` | 字段模式 |
| **LocalQwen** | OpenAI 兼容 | `reasoning: "..."` | 原生字段 |
| **Ollama** | OpenAI 兼容 | `reasoning_details[{text: ...}]` | 混合模式 |

### 5.2 响应解析对比

| 客户端 | 响应格式 | thinking 提取方式 |
|--------|---------|-----------------|
| **Anthropic** | `content[{type: "thinking"}]` | 遍历 content blocks |
| **OpenAI** | `reasoning_details[{text: ...}]` | 读取 reasoning_details |
| **LocalQwen** | 混合 | 1. 正则 `<thinking>` 标签<br>2. 原生字段兜底 |
| **Ollama** | 混合 | 1. reasoning_details<br>2. reasoning 字段 |

### 5.3 请求参数对比

| 客户端 | reasoning_split | thinking | enable_thinking |
|--------|----------------|----------|-----------------|
| **Anthropic** | N/A | N/A | N/A |
| **OpenAI** | ✅ (extra_body) | N/A | N/A |
| **LocalQwen** | ✅ (extra_body) | ✅ (extra_body) | ✅ (extra_body) |
| **Ollama** | ✅ (extra_body) | ✅ (extra_body) | ❌ |

---

## 6. 多轮对话中的 Thinking 流转

### 6.1 完整示例流程

```
┌─────────────────────────────────────────────────────────────┐
│                    示例：多轮对话中的 Thinking               │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Turn 1: User                                                │
│  ┌─────────────────────────────────────────────────┐       │
│  │ Message(role="user", content="分析这个数据...") │       │
│  └─────────────────────────────────────────────────┘       │
│                                                              │
│  Turn 1: Assistant                                           │
│  ┌─────────────────────────────────────────────────┐       │
│  │ LLMResponse(thinking="1.分析数据特点...",       │       │
│  │             content="推荐以下方法...")           │       │
│  └─────────────────────────────────────────────────┘       │
│       ↓                                                      │
│  ┌─────────────────────────────────────────────────┐       │
│  │ Message(role="assistant", thinking="...",      │       │
│  │         content="...", tool_calls=[...])         │       │
│  └─────────────────────────────────────────────────┘       │
│                                                              │
│  Turn 2: Tool Response                                       │
│  ┌─────────────────────────────────────────────────┐       │
│  │ Message(role="tool", content="[tool result]")   │       │
│  └─────────────────────────────────────────────────┘       │
│                                                              │
│  Turn 3: Assistant (with reasoning_details)                 │
│  ┌─────────────────────────────────────────────────┐       │
│  │ Message(role="assistant", thinking="2.综合...",  │       │
│  │         content="最终结论...")                   │       │
│  └─────────────────────────────────────────────────┘       │
│       ↓ _convert_messages()                                  │
│  ┌─────────────────────────────────────────────────┐       │
│  │ OpenAI API:                                      │       │
│  │ {                                                 │       │
│  │   "role": "assistant",                            │       │
│  │   "content": "最终结论...",                       │       │
│  │   "reasoning_details": [{"text": "2.综合..."}]   │       │
│  │ }                                                 │       │
│  └─────────────────────────────────────────────────┘       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 关键点

1. **内部协议统一**：所有客户端都通过 `Message.thinking` 维护统一的内部表示
2. **转换层隔离**：每个客户端的 `_convert_messages()` 负责内部协议 → API 协议
3. **解析层隔离**：每个客户端的 `_parse_response()` 负责 API 协议 → 内部协议
4. **历史消息保存**：`Message` 对象（包含 `thinking`）被保存到对话历史中
5. **链式传递**：下一轮对话时，历史消息中的 `thinking` 通过 `_convert_messages()` 重新转换为 API 格式

---

## 7. 设计哲学对比

### 7.1 Anthropic 的内容块模式

```
优点：
✓ 语义清晰：thinking/text/tool_use 完全分离
✓ 扩展性强：新增内容类型只需添加新 block type
✓ 灵活组合：单条消息可包含任意组合

缺点：
✗ 结构复杂：需要处理 content 数组
✗ 转换开销：需要构建/解析 blocks
```

### 7.2 OpenAI 的字段模式

```
优点：
✓ 结构扁平：reasoning_details 是独立字段
✓ 转换简单：直接映射到字段
✓ 兼容性好：符合 OpenAI 标准

缺点：
✗ 语义混合：role="assistant" 隐含多种状态
✗ 扩展有限：新增类型需要 new field
```

### 7.3 设计选择建议

| 场景 | 推荐方案 | 理由 |
|------|---------|------|
| 复杂推理链 | Anthropic | 内容块模式适合多类型混合 |
| 快速开发 | OpenAI | 字段模式简单直观 |
| 本地模型 | LocalQwen/Ollama | 混合方案提供兼容性 |
| 多轮对话 | OpenAI | reasoning_details 便于历史传递 |

---

## 8. 常见问题

### Q1: 为什么 Anthropic 不使用 `role="thinking"`？

**A**: Anthropic 采用内容块模式，`role` 仅表示对话参与者（user/assistant），而语义信息（如 thinking/tool_result）通过 `content` 数组中的 `type` 字段表达。这种设计允许单条消息包含多种内容类型，更适合复杂的推理场景。

### Q2: 为什么 OpenAI 支持 `role="tool"` 但 Anthropic 不支持？

**A**: 
- OpenAI 的 `role="tool"` 表示工具调用结果，语义明确
- Anthropic 用 `role="user"` + `type="tool_result"` 实现相同功能
- 差异源于两个 API 的设计哲学：Anthropic 强调内容块分离，OpenAI 强调角色语义

### Q3: 如何确保 thinking 在多轮对话中不丢失？

**A**: 
1. `LLMResponse.thinking` 保存到 `Message.thinking`
2. 历史 `Message` 对象完整保留 `thinking` 字段
3. `_convert_messages()` 将 `Message.thinking` 转换为 API 格式
4. 下一轮对话传入时，模型可基于完整推理链继续

### Q4: 本地 Qwen 为什么要用正则解析 `<thinking>` 标签？

**A**: 
- 某些本地部署可能不暴露原生 `reasoning` 字段
- 模型可能输出 Markdown 格式的 `<thinking>` 标签包裹思考内容
- 正则解析提供兼容性兜底，确保即使没有原生字段也能提取 thinking

---

## 9. 总结

Thinking 内容在 Mini-Agent 中的流转可以概括为：

```
┌─────────────────────────────────────────────────────────┐
│                    Thinking 流转总结                     │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  核心原则：分离思考与表达                                │
│  ─────────────────────────────────────────────────────  │
│  内部协议：Message.thinking + LLMResponse.thinking      │
│  外部 API：各客户端自行转换                             │
│                                                          │
│  转换层：_convert_messages() (内部 → API)               │
│  解析层：_parse_response() (API → 内部)                 │
│                                                          │
│  历史保存：Message 对象完整保留 thinking                │
│  链式传递：下一轮对话基于完整推理链                     │
│                                                          │
│  客户端差异：                                            │
│  - Anthropic: 内容块模式 (type="thinking")             │
│  - OpenAI: 字段模式 (reasoning_details)                │
│  - LocalQwen: 混合模式 (正则 + 原生)                    │
│  - Ollama: 混合模式 (MiniMax 兼容 + 原生)                │
│                                                          │
└─────────────────────────────────────────────────────────┘
```
