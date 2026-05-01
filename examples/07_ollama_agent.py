import asyncio
import logging

# 【MiniMax Mini-Agent 真实正确导入】
from mini_agent.agent import Agent
from mini_agent.retry import RetryConfig
from mini_agent.llm.ollama_client import OllamaClient

# 正确工具名（不是 FileReadTool）
from mini_agent.tools.bash_tool import BashTool
from mini_agent.tools.file_tools import ReadTool

logging.basicConfig(level=logging.INFO)

async def main():
    # 本地 Ollama + qwen3.5:4b
    TOTAL_TASK_TIMEOUT = 300
    LLM_TIMEOUT = 60
    local_system_prompt = "你是专业AI助手"

    llm_retry = RetryConfig(enabled=False)

    llm_client = OllamaClient(
        api_key="ollama",
        api_base="http://localhost:11434/v1",
        model="qwen3.5:4b",
    )

    # 初始化 Agent（只初始化一次，保持记忆）
    agent = Agent(
        llm_client=llm_client,
        tools=[ReadTool(), BashTool()],
        max_steps=500,
        system_prompt=local_system_prompt,
        workspace_dir="./workspace",
    )

    print("=" * 60)
    print("🤖 MiniMax-Agent 已启动！支持持续对话输入")
    print("💡 输入 'exit' 或 'quit' 退出")
    print("💡 输入内容后按回车即可发送")
    print("=" * 60)

    # 持续对话循环
    while True:
        try:
            # 终端输入
            user_input = input("\n🗣️ 请输入你的问题：").strip()

            # 退出条件
            if user_input.lower() in ["exit", "quit", "q"]:
                print("\n👋 正在退出...")
                break

            # 空输入跳过
            if not user_input:
                continue

            print("\n🤖 Agent 处理中...\n")

            # 加入消息并执行
            agent.add_user_message(user_input)

            # 执行并带超时
            result = await asyncio.wait_for(
                agent.run(),
                timeout=TOTAL_TASK_TIMEOUT
            )

            # 输出结果
            print("\n✅ 回答完成：")
            print(result)

        except KeyboardInterrupt:
            print("\n\n👋 手动中断，已退出")
            break

        except TimeoutError:
            print(f"\n❌ 任务超时（超过 {TOTAL_TASK_TIMEOUT} 秒）")

        except Exception as e:
            print(f"\n❌ 执行异常：{str(e)}")

if __name__ == "__main__":
    asyncio.run(main())