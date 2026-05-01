"""Local Qwen 32B LLM client (OpenAI protocol compatible)."""

import asyncio
import json
import logging
from typing import Any

from openai import AsyncOpenAI
import tiktoken

from ..retry import RetryConfig, async_retry
from ..schema import FunctionCall, LLMResponse, Message, TokenUsage, ToolCall
from .base import LLMClientBase

logger = logging.getLogger(__name__)


class LocalQwenClient(LLMClientBase):
    """LLM client for LOCAL Qwen 32B model (OpenAI protocol compatible)."""

    def __init__(
        self,
        api_key: str = "EMPTY",
        api_base: str = "",
        model: str = "pre-qwen35-35B-A3B",
        retry_config: RetryConfig | None = None,
        timeout: int = 180,
    ):
        super().__init__(api_key, api_base, model, retry_config)
        self.timeout = timeout
        self.client = AsyncOpenAI(api_key=api_key, base_url=api_base, timeout=timeout)

        # 🔥 全局安全配置（永远不超限）
        self.MAX_CONTEXT_TOKENS = 32000
        self.OUTPUT_RESERVE_TOKENS = 2500
        self.INPUT_LIMIT_TOKENS = self.MAX_CONTEXT_TOKENS - self.OUTPUT_RESERVE_TOKENS  # 29500
        self.encoding = tiktoken.get_encoding("cl100k_base")

    def _count_message_tokens(self, message: dict[str, Any]) -> int:
        """计算单条 message 的 token 数"""
        text = message.get("content", "") or ""
        return len(self.encoding.encode(str(text))) + 4  # 消息元数据 overhead

    def _trim_messages_to_token_limit(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        🔥 核心：动态裁剪消息历史
        - 永远保留 system prompt
        - 永远保留最新的对话
        - 从最老的消息开始丢，直到总 token < INPUT_LIMIT_TOKENS
        - 无损效果，因为只丢远古历史
        """
        if not messages:
            return []

        # 1. 分离 system message（必须永远保留）
        system_msg = None
        conversation = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg
            else:
                conversation.append(msg)

        # 2. 逆序 → 从最新往旧遍历
        reversed_convo = list(reversed(conversation))
        total_tokens = 0
        kept_convo = []

        if system_msg:
            total_tokens += self._count_message_tokens(system_msg)

        # 3. 保留最新消息，直到达到 token 上限
        for msg in reversed_convo:
            tok = self._count_message_tokens(msg)
            if total_tokens + tok > self.INPUT_LIMIT_TOKENS:
                break
            kept_convo.append(msg)
            total_tokens += tok

        # 4. 恢复顺序
        kept_convo = list(reversed(kept_convo))

        # 5. 最终消息列表
        final = []
        if system_msg:
            final.append(system_msg)
        final.extend(kept_convo)

        logger.info(f"📉 动态裁剪上下文：{len(messages)} 条 → {len(final)} 条 | tokens: {total_tokens}/{self.INPUT_LIMIT_TOKENS}")
        return final

    async def _make_api_request(
        self,
        api_messages: list[dict[str, Any]],
        tools: list[Any] | None = None,
        stream: bool = False,
    ) -> Any:
        # 🔥 【关键】每次发请求前自动裁剪，永不超限
        # api_messages = self._trim_messages_to_token_limit(api_messages)

        params = {
            "model": self.model,
            "messages": api_messages,
            "stream": stream,
            # "max_tokens": self.OUTPUT_RESERVE_TOKENS,
            "extra_body": {
                "chat_template_kwargs": {"enable_thinking": False}
            }
        }

        if tools:
            params["tools"] = self._convert_tools(tools)

        if stream:
            # 返回流式响应生成器
            return self.client.chat.completions.create(**params)
        else:
            response = await self.client.chat.completions.create(**params)
            return response

    async def _make_stream_request(
        self,
        api_messages: list[dict[str, Any]],
        tools: list[Any] | None = None,
    ):
        """发送流式请求，返回异步生成器"""
        # 直接调用 OpenAI API 的流式接口
        params = {
            "model": self.model,
            "messages": api_messages,
            "stream": True,
            "extra_body": {
                "chat_template_kwargs": {"enable_thinking": False}
            }
        }
        if tools:
            params["tools"] = self._convert_tools(tools)
        
        # 调用 API 并 await 获取 Stream 对象，然后迭代
        stream = await self.client.chat.completions.create(**params)
        async for chunk in stream:
            if chunk.choices and len(chunk.choices) > 0:
                choice = chunk.choices[0]
                # 返回完整 chunk 对象，包含 delta、usage 等信息
                yield chunk, choice

    def _convert_tools(self, tools: list[Any]) -> list[dict[str, Any]]:
        result = []
        for tool in tools:
            if isinstance(tool, dict):
                if "type" in tool and tool["type"] == "function":
                    result.append(tool)
                else:
                    result.append({
                        "type": "function",
                        "function": {
                            "name": tool["name"],
                            "description": tool["description"],
                            "parameters": tool["input_schema"],
                        },
                    })
            elif hasattr(tool, "to_openai_schema"):
                result.append(tool.to_openai_schema())
            else:
                raise TypeError(f"Unsupported tool type: {type(tool)}")
        return result

    def _convert_messages(self, messages: list[Message]) -> tuple[str | None, list[dict[str, Any]]]:
        api_messages = []
        for msg in messages:
            if msg.role == "system":
                api_messages.append({"role": "system", "content": msg.content})
                continue
            if msg.role == "user":
                api_messages.append({"role": "user", "content": msg.content})
            elif msg.role == "assistant":
                assistant_msg = {"role": "assistant"}
                if msg.content:
                    assistant_msg["content"] = msg.content
                if msg.tool_calls:
                    tcs = []
                    for tc in msg.tool_calls:
                        tcs.append({
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": json.dumps(tc.function.arguments),
                            },
                        })
                    assistant_msg["tool_calls"] = tcs
                api_messages.append(assistant_msg)
            elif msg.role == "tool":
                api_messages.append({
                    "role": "tool",
                    "tool_call_id": msg.tool_call_id,
                    "content": msg.content,
                })
        return None, api_messages

    def _prepare_request(self, messages: list[Message], tools: list[Any] | None = None) -> dict[str, Any]:
        _, api_messages = self._convert_messages(messages)
        return {"api_messages": api_messages, "tools": tools}

    def _parse_response(self, response: Any) -> LLMResponse:
        message = response.choices[0].message
        text_content = message.content or ""
        thinking_content = getattr(message, "reasoning", "") or ""
        thinking_content = thinking_content.strip() or None

        tool_calls = []
        if message.tool_calls:
            for tc in message.tool_calls:
                try:
                    args = json.loads(tc.function.arguments)
                except:
                    args = {}
                tool_calls.append(ToolCall(
                    id=tc.id,
                    type="function",
                    function=FunctionCall(name=tc.function.name, arguments=args),
                ))

        usage = None
        if hasattr(response, "usage") and response.usage:
            usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens or 0,
                completion_tokens=response.usage.completion_tokens or 0,
                total_tokens=response.usage.total_tokens or 0,
            )
        return LLMResponse(
            content=text_content,
            thinking=thinking_content,
            tool_calls=tool_calls or None,
            finish_reason="stop",
            usage=usage,
        )

    async def generate(self, messages: list[Message], tools: list[Any] | None = None) -> LLMResponse:
        req = self._prepare_request(messages, tools)
        if self.retry_config.enabled:
            retry_decorator = async_retry(config=self.retry_config, on_retry=self.retry_callback)
            resp = await retry_decorator(self._make_api_request)(req["api_messages"], req["tools"], stream=False)
        else:
            resp = await self._make_api_request(req["api_messages"], req["tools"], stream=False)
        return self._parse_response(resp)

    async def generate_stream(self, messages: list[Message], tools: list[Any] | None = None):
        """流式生成：异步生成器，yield 每个 chunk
        
        Yields:
            tuple: (LLMResponse 对象，chunk 对象，choice 对象)
                   - LLMResponse.content: 累积的内容
                   - LLMResponse.thinking: 累积的思考内容
                   - chunk: 原始响应块
                   - choice: 当前选择项
        """
        req = self._prepare_request(messages, tools)
        
        # 变量初始化
        accumulated_content = ""
        accumulated_thinking = ""
        last_chunk = None
        last_choice = None
        
        try:
            # 调用流式请求（自动包含重试逻辑）
            if self.retry_config.enabled:
                retry_decorator = async_retry(config=self.retry_config, on_retry=self.retry_callback)
                stream_resp = retry_decorator(self._make_stream_request)(req["api_messages"], req["tools"])
            else:
                stream_resp = self._make_stream_request(req["api_messages"], req["tools"])
            
            # 迭代流式响应
            async for chunk, choice in stream_resp:
                last_chunk = chunk
                last_choice = choice
                delta = choice.delta
                
                # 处理普通内容
                if delta.content:
                    accumulated_content += delta.content
                
                # 处理思考内容（兼容不同 API 响应格式）
                reasoning = getattr(delta, 'reasoning', None)
                if reasoning:
                    accumulated_thinking += reasoning
                
                # Yield 中间结果
                yield LLMResponse(
                    content=accumulated_content,
                    thinking=accumulated_thinking if accumulated_thinking else None,
                    tool_calls=None,
                    finish_reason=choice.finish_reason or "continue",
                    usage=None,
                ), chunk, choice
            
            # 处理最终使用统计
            usage = None
            if last_chunk and hasattr(last_chunk, "usage") and last_chunk.usage:
                usage = TokenUsage(
                    prompt_tokens=last_chunk.usage.prompt_tokens or 0,
                    completion_tokens=last_chunk.usage.completion_tokens or 0,
                    total_tokens=last_chunk.usage.total_tokens or 0,
                )
            
            # Yield 最终响应
            final_response = LLMResponse(
                content=accumulated_content,
                thinking=accumulated_thinking if accumulated_thinking else None,
                tool_calls=None,
                finish_reason=last_choice.finish_reason if last_choice else "stop",
                usage=usage,
            )
            yield final_response, last_chunk, last_choice
            
        except Exception as e:
            # 发生错误时 yield 错误响应
            import traceback
            traceback.print_exc()
            yield LLMResponse(
                content="",
                thinking=None,
                tool_calls=None,
                finish_reason="error",
                error=str(e),
            ), None, None