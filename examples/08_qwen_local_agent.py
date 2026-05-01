import asyncio
import logging
from asyncio.exceptions import TimeoutError

from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient  # ✅ 本地 32B 客户端
from mini_agent.tools.bash_tool import BashTool
from mini_agent.tools.file_tools import ReadTool

import os


logging.basicConfig(level=logging.INFO)

async def main():
    # ======================
    # 32B 大模型必须把超时设长
    # ======================
    TOTAL_TASK_TIMEOUT = 600    # 10分钟
    LLM_TIMEOUT = 180           # 单次推理 3 分钟

    # 在构造 system message 时添加：
    local_system_content = """你是一个家庭医生，请在回答前按以下步骤思考：
    1. 先分析用户问题与身体数据
    2. 在 <thinking> 标签内写出你的推理过程（此部分用户不可见）
    3. 在 </thinking> 后给出最终建议与行动方案

    示例格式：
    <thinking>
    用户BMI=31.25属肥胖，需优先保护关节...
    </thinking>
    你好！根据你的情况，我建议...
    """

    qwen_32b_llm_client = LocalQwenClient(
        api_key="",
        api_base="",  # 你的本地模型地址
        model="qwen25-32b-native",           # 模型名
        timeout=LLM_TIMEOUT,
    )

    qwen_35b_llm_client = LocalQwenClient(
        api_key="",
        api_base="",
        # 你的本地模型地址
        model="pre-qwen35-35B-A3B",  # 模型名
        timeout=LLM_TIMEOUT,
    )

    agent = Agent(
        llm_client=qwen_35b_llm_client,
        tools=[BashTool(), ReadTool()],
        max_steps=5,
        system_prompt=local_system_content,
        workspace_dir="./workspace",
    )

    task = """
    身高160，体重80KG，制定一份减肥计划. 具体要求如下:
    1.生成一份健身计划.
    2.生成一份饮食计划.
    3.写一份健康社交的计划.
    4.写一份健康阅读的计划.
    5.将健身计划、饮食计划、健康社交、健康阅读分别保存为markdown文件.
    6.文件保存的地址要满足Current Workspace所明确的地址.
    """

    # agent.add_user_message("请给出输出你的详细思考过程, 使用<thinking></thinking>等字符包住")
    agent.add_user_message(task)

    try:
        result = await asyncio.wait_for(agent.run(), timeout=TOTAL_TASK_TIMEOUT)
        print("\n✅ 完成！")
        print(result)

    except TimeoutError:
        print("\n❌ 任务超时")
    except Exception as e:
        print(f"\n❌ 错误：{e}")

if __name__ == "__main__":
    asyncio.run(main())