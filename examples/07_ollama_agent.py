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
    # 本地 Ollama + qwen3.5:9b

    # ======================
    # 超时配置
    # ======================
    TOTAL_TASK_TIMEOUT = 300  # 5分钟总超时
    LLM_TIMEOUT = 60          # 每次模型调用60秒
    local_system_prompt = "你是一个汽车达人"

    llm_retry = RetryConfig(
        enabled=False
    )

    llm_client = OllamaClient(
        api_key="ollama",
        api_base="http://localhost:11434/v1",
        model="qwen3.5:4b",
        # retry_config=llm_retry,
        # timeout=LLM_TIMEOUT # 单次 LLM 调用 60 秒超时
    )


    agent = Agent(
        llm_client=llm_client,
        tools=[BashTool(), ReadTool()],  # 这里用真实存在的工具
        max_steps=5,
        system_prompt=local_system_prompt,
        workspace_dir="./workspace",
    )

    # Task: Create a Python hello world file
    # task1 = """
    # 我有预算120万，想购入宝马X5或者保时捷卡宴，帮我给出具体的车辆对比差异报告
    # """
    task = """
    身高160，体重80KG，制定一份减肥计划. 具体要求如下:
    1.生成一份健身计划.
    2.将健身计划分别保存为markdown文件.
    """

    print(f"📝 Task:{task}")
    print("\n" + "=" * 60)
    print("🤖 Agent is working...\n")

    agent.add_user_message(task)
    # agent.add_user_message(task2)


    # 执行任务
    try:
        # 全局任务超时
        result = await asyncio.wait_for(
            agent.run(),
            timeout=TOTAL_TASK_TIMEOUT
        )
        print("\n✅ 任务完成！")
        print("最终结果：", result)

    except TimeoutError:
        print(f"\n❌ 任务超时！已超过 {TOTAL_TASK_TIMEOUT} 秒")

    except Exception as e:
        print(f"\n❌ 执行异常：{str(e)}")

if __name__ == "__main__":
    asyncio.run(main())