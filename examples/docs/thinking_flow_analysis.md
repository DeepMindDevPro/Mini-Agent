# Thinking 内容流转详细分析

## 📋 核心概念

**Thinking 内容**（也称为 Reasoning Content）是 LLM 在生成最终回复前的推理过程。Mini-Agent 支持在四个平台间传输 thinking 内容：
- Anthropic
- OpenAI (MiniMax)
- Local Qwen
- Ollama

---

## 🔄 Thinking 流转全过程

### **1. 内部表示（Message 对象）**

```python
Message(
    role="assistant",
    content="最终回复",
    thinking="这是推理过程...",  # ← Thinking 内容
    tool_calls=[...]
)
```

---

### **2. 各平台转换与流转**

#### **🔵 Anthropic Client**

##### **请求发送（Message → API）**

**第 134-158 行：`_convert_messages`**

```python
# 内部 Message
Message(
    role="assistant",
    content="我会先查询天气",
    thinking="我需要先获取天气信息...\n然后分析...",
    tool_calls=[...]
)

# 转换后的 API 格式
{
  "role": "assistant",
  "content": [
    {"type": "thinking", "thinking": "我需要先获取天气信息...\n然后分析..."},
    {"type": "text", "text": "我会先查询天气"},
    {"type": "tool_use", "id": "...", "name": "...", "input": {...}}
  ]
}
```

**关键点**：
- ✅ 使用 `type: "thinking"` 内容块
- ✅ thinking 块放在 content 数组的第一个位置
- ✅ 支持与其他内容块（text, tool_use）混合
- ✅ **原生支持**：Anthropic 协议直接支持 thinking

##### **响应接收（API → Message）**

**第 202-255 行：`_parse_response`**

```python
# API 返回
{
  "content": [
    {"type": "thinking", "thinking": "首先我需要..."},
    {"type": "text", "text": "好的，让我帮你..."}
  ]
}

# 转换后的 Message
Message(
    role="assistant",
    content="好的，让我帮你...",  # text 块拼接
    thinking="首先我需要...",      # thinking 块提取
    tool_calls=[...]
)
```

**转换逻辑**：
```python
for block in response.content:
    if block.type == "text":
        text_content += block.text
    elif block.type == "thinking":
        thinking_content += block.thinking
```

---

#### **🔴 OpenAI Client (MiniMax)**

##### **请求发送（Message → API）**

**第 160-168 行：`_convert_messages`**

```python
# 内部 Message
Message(
    role="assistant",
    content="最终回复",
    thinking="推理过程...",
    tool_calls=[...]
)

# 转换后的 API 格式
{
  "role": "assistant",
  "content": "最终回复",
  "reasoning_details": [{"text": "推理过程..."}],  # ← 关键！
  "tool_calls": [...]
}
```

**关键点**：
- ✅ 使用 `reasoning_details` 字段（OpenAI 标准）
- ✅ 包含在 `extra_body` 中请求（第 69 行）
- ⚠️ **重要注释**：第 160-164 行强调必须保留完整上下文！
  ```python
  # IMPORTANT: Add reasoning_details if thinking is present
  # This is CRITICAL for Interleaved Thinking to work properly!
  # The complete response_message (including reasoning_details) must be
  # preserved in Message History and passed back to the model in the next turn.
  ```

##### **响应接收（API → Message）**

**第 203-259 行：`_parse_response`**

```python
# API 返回
{
  "content": "最终回复",
  "reasoning_details": [{"text": "推理过程..."}]
}

# 转换后的 Message
Message(
    role="assistant",
    content="最终回复",
    thinking="推理过程...",
    tool_calls=[...]
)
```

**转换逻辑**：
```python
thinking_content = ""
if hasattr(message, "reasoning_details") and message.reasoning_details:
    for detail in message.reasoning_details:
        if hasattr(detail, "text"):
            thinking_content += detail.text
```

---

#### **🟢 Local Qwen Client**

##### **请求发送（Message → API）**

**第 109-111 行：`_convert_messages`**

```python
# 内部 Message
Message(
    role="assistant",
    content="最终回复",
    thinking="推理过程...",
    tool_calls=[...]
)

# 转换后的 API 格式
{
  "role": "assistant",
  "content": "最终回复",
  "reasoning": "推理过程...",  # ← Qwen 特定字段
  "tool_calls": [...]
}
```

**关键点**：
- ✅ 使用 `reasoning` 字段（Qwen 特定）
- ✅ 第 48-53 行在请求中包含多种开启方式（兼容不同版本）：
  ```python
  "extra_body": {
      "thinking": True,          # Qwen 官方
      "reasoning": True,         # vLLM/SGLang
      "enable_thinking": True,   # 早期版本
  }
  ```

##### **响应接收（API → Message）**

**第 129-180 行：`_parse_response`**

```python
# API 返回（多种可能）
# 情况 1：原生字段
{"content": "<thinking>推理过程</thinking>回复", "reasoning": "推理过程"}

# 情况 2：标签格式
{"content": "推理过程...最终回复"}
```

**转换逻辑（第 134-146 行）**：

```python
# 策略 1：优先提取 <thinking> 标签（兼容 Prompt 方案）
thinking_match = re.search(r'<thinking>(.*?)</thinking>', text_content, re.DOTALL)
if thinking_match:
    thinking_content = thinking_match.group(1).strip()
    text_content = re.sub(r'<thinking>.*?</thinking>', '', text_content, flags=re.DOTALL).strip()
else:
    # 兜底：尝试原生 reasoning/thinking 字段
    thinking_content = (
        getattr(message, "reasoning", None) or
        getattr(message, "thinking", None) or
        ""
    ).strip() or None
```

**关键点**：
- ✅ **多重兼容**：支持标签格式和原生字段
- ✅ **自动清洗**：移除 content 中的 thinking 标签
- ⚠️ 推理模式与工具调用互斥（第 42-44 行）：
  ```python
  enable_thinking = tools is None  # 不能同时启用
  ```

---

#### **🟡 Ollama Client**

##### **请求发送（Message → API）**

**第 127-129 行：`_convert_messages`**

```python
# 内部 Message
Message(
    role="assistant",
    content="最终回复",
    thinking="推理过程...",
    tool_calls=[...]
)

# 转换后的 API 格式
{
  "role": "assistant",
  "content": "最终回复",
  "reasoning_details": [{"text": "推理过程..."}],  # ← OpenAI 格式
  "tool_calls": [...]
}
```

**关键点**：
- ✅ 使用 `reasoning_details` 字段
- ✅ 第 62-66 行在请求中开启：
  ```python
  "extra_body": {
      "reasoning_split": True,
      "thinking": True
  }
  ```

##### **响应接收（API → Message）**

**第 152-197 行：`_parse_response`**

```python
# API 返回（多种可能）
# 情况 1：reasoning_details
{"content": "回复", "reasoning_details": [{"text": "推理过程"}]}

# 情况 2：reasoning
{"content": "回复", "reasoning": "推理过程"}
```

**转换逻辑（第 157-166 行）**：

```python
thinking_content = ""

# 适配 MiniMax reasoning_details
if hasattr(message, "reasoning_details") and message.reasoning_details:
    for detail in message.reasoning_details:
        if hasattr(detail, "text"):
            thinking_content += detail.text

# 适配 Ollama Qwen3.5 真实思考字段 reasoning
if hasattr(message, "reasoning") and message.reasoning:
    thinking_content = message.reasoning.strip()
```

**关键点**：
- ✅ **双重适配**：支持 `reasoning_details` 和 `reasoning` 两种格式
- ✅ `reasoning` 字段优先级更高（覆盖 previous）

---

## 📊 对比总结表

| 客户端 | 请求字段 | 响应字段 | 格式特点 | 特殊处理 |
|--------|---------|---------|----------|----------|
| **Anthropic** | `content[{"type": "thinking"}]` | `content[{"type": "thinking"}]` | 内容块数组 | 原生支持，最完善 |
| **OpenAI** | `reasoning_details` + `extra_body` | `reasoning_details` | OpenAI 标准 | 必须保留在上下文中 |
| **Local Qwen** | `reasoning` + `extra_body` | `reasoning` 或 `<thinking>` 标签 | Qwen 特定 | 多重兼容，推理与工具互斥 |
| **Ollama** | `reasoning_details` + `extra_body` | `reasoning_details` 或 `reasoning` | 混合支持 | 双重适配 |

---

## 🔑 关键设计要点

### **1. 内容块 vs 独立字段**

| 类型 | 示例 | 优点 | 缺点 |
|------|------|------|------|
| **Anthropic** | `content: [{"type": "thinking"}]` | 灵活，支持混合内容 | 结构复杂 |
| **OpenAI/Qwen/Ollama** | `reasoning: "..."` | 简洁直观 | 不支持混合 |

### **2. 请求配置差异**

```python
# Anthropic：不需要额外配置，thinking 是内容的一部分
{
    "messages": [...],
    "max_tokens": 16384
}

# OpenAI/Qwen/Ollama：需要在 extra_body 中开启
{
    "messages": [...],
    "extra_body": {
        "reasoning_split": True,  # OpenAI/Ollama
        "thinking": True,          # Qwen
        "reasoning": True          # vLLM
    }
}
```

### **3. 响应解析策略**

| 客户端 | 解析复杂度 | 兼容性 |
|--------|-----------|--------|
| **Anthropic** | 低 | 统一格式 |
| **OpenAI** | 低 | 统一格式 |
| **Local Qwen** | 高 | 标签 + 字段 |
| **Ollama** | 中 | reasoning_details + reasoning |

### **4. 上下文保留（重要！）**

**OpenAI Client 特别强调**：
```python
# 第 160-164 行注释
if msg.thinking:
    assistant_msg["reasoning_details"] = [{"text": msg.thinking}]

# 注释说明：
# This is CRITICAL for Interleaved Thinking to work properly!
# The complete response_message (including reasoning_details) must be
# preserved in Message History and passed back to the model in the next turn.
# This ensures the model's chain of thought is not interrupted.
```

**这意味着**：
- Assistant 的 thinking 内容必须作为 `reasoning_details` 保存
- 在下一轮对话中，必须将完整的 message（包含 reasoning_details）传递回去
- 否则模型的推理链会被打断

---

## 🎯 完整流转示例

### **场景：用户要求推理 + 工具调用**

#### **第 1 轮：用户提问**

```python
# 内部 Message
Message(role="user", content="帮我写个文件并分析")

# 转换为各平台格式
# Anthropic: {"role": "user", "content": "帮我写个文件并分析"}
# OpenAI:    {"role": "user", "content": "帮我写个文件并分析"}
# Qwen:      {"role": "user", "content": "帮我写个文件并分析"}
# Ollama:    {"role": "user", "content": "帮我写个文件并分析"}
```

#### **第 2 轮：LLM 回复（含 thinking + tool call）**

```python
# API 返回（以 Anthropic 为例）
{
    "content": [
        {"type": "thinking", "thinking": "我需要先写文件，然后读取分析..."},
        {"type": "text", "text": "让我先创建一个文件..."},
        {"type": "tool_use", "id": "call_1", "name": "file_write", "input": {...}}
    ]
}

# 转换为内部 Message
Message(
    role="assistant",
    content="让我先创建一个文件...",
    thinking="我需要先写文件，然后读取分析...",
    tool_calls=[ToolCall(id="call_1", ...)]
)
```

#### **第 3 轮：工具执行 + 用户消息**

```python
# 内部 Message
Message(role="tool", content="文件已创建", tool_call_id="call_1")

# 转换为各平台格式
# Anthropic: {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "call_1", "content": "..."}]}
# OpenAI:    {"role": "tool", "tool_call_id": "call_1", "content": "..."}
# Qwen:      {"role": "tool", "tool_call_id": "call_1", "content": "..."}
# Ollama:    {"role": "tool", "tool_call_id": "call_1", "content": "..."}
```

#### **第 4 轮：LLM 继续回复（基于完整上下文）**

```python
# 关键：必须传递包含 thinking 的完整消息历史
# Anthropic:
{
    "messages": [
        {"role": "user", "content": "帮我写个文件"},
        {"role": "assistant", "content": [
            {"type": "thinking", "thinking": "第 1 轮思考..."},
            {"type": "text", "text": "..."},
            {"type": "tool_use", ...}
        ]},
        {"role": "user", "content": [{"type": "tool_result", ...}]},
        {"role": "assistant", "content": [...]}  # ← 新的回复
    ]
}
```

---

## ⚠️ 常见问题与解决方案

### **问题 1：Thinking 内容丢失**

**原因**：
- 在 `_convert_messages` 中没有添加 thinking 字段
- 在 `_parse_response` 中没有提取 thinking 内容

**解决方案**：
```python
# ✅ 正确做法
# 发送时
if msg.thinking:
    assistant_msg["reasoning_details"] = [{"text": msg.thinking}]

# 接收时
if hasattr(message, "reasoning_details"):
    thinking_content += detail.text
```

### **问题 2：Thinking 与工具调用互斥**

**原因**：
- 某些模型（如 Qwen）不支持同时启用推理和工具调用

**解决方案**：
```python
# LocalQwenClient 的处理（第 42-44 行）
enable_thinking = tools is None
```

### **问题 3：上下文未包含 reasoning_details**

**原因**：
- 只保存了 `content` 和 `tool_calls`，丢失了 `reasoning_details`

**解决方案**：
```python
# ✅ 必须保留完整消息
Message(
    role="assistant",
    content=...,
    thinking=...,
    tool_calls=...,
    # 转换时需要保留 reasoning_details
)
```

---

## 🎉 总结

Thinking 内容在 Mini-Agent 中的流转遵循以下原则：

1. **内部统一表示**：所有平台的 thinking 都通过 `Message.thinking` 字段表示

2. **平台适配**：各客户端根据 API 规范进行转换：
   - Anthropic：内容块数组
   - OpenAI/Qwen/Ollama：独立字段

3. **上下文保留**：思考内容必须包含在对话历史中，确保推理链不断

4. **多重兼容**：针对不同版本和实现，提供多种解析策略

5. **特殊限制**：某些模型不支持 thinking + 工具调用同时使用

通过这种设计，Mini-Agent 实现了**跨平台 thinking 内容的无缝传输**，支持各种 LLM 模型和平台！🚀
