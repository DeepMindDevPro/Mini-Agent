import asyncio
import logging
import os
import sys
import tty
import termios
from asyncio.exceptions import TimeoutError
from select import select

# 🔥 加载 .env 环境变量（提交GitHub安全）
from dotenv import load_dotenv
load_dotenv()  # 自动读取项目根目录的 .env 文件

from mini_agent.agent import Agent
from mini_agent.llm.local_qwen_client import LocalQwenClient
from mini_agent.tools.bash_tool import BashTool, BashOutputTool, BashKillTool
from mini_agent.tools.file_tools import ReadTool, WriteTool, EditTool
from mini_agent.tools.note_tool import SessionNoteTool, RecallNoteTool
from mini_agent.tools.skill_tool import GetSkillTool
from mini_agent.statistics_wrapper import ToolStatsTracker, wrap_tools_with_statistics

# ======================
# 从 .env 安全加载
# ======================
LLM_API_KEY = os.getenv("LOCAL_MODEL_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("API_LLM_BASE_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "pre-qwen35-35B-A3B").strip()

# 测试输出（上线可以删掉）
print("✅ 加载成功：")
print("LLM_API_KEY:", LLM_API_KEY)
print("LLM_BASE_URL:", LLM_BASE_URL)
print("LLM_MODEL:", LLM_MODEL)

logging.basicConfig(level=logging.INFO)

class AsyncInputReader:
    """异步输入读取器，用于监听用户输入和取消事件"""
    
    def __init__(self):
        self._input_buffer = []
        self._input_event = asyncio.Event()
        self._cancel_requested = False
        
    async def read_line(self, timeout=None):
        """读取一行用户输入（不含取消键）"""
        if self._input_buffer:
            return self._input_buffer.pop(0)
        
        try:
            await asyncio.wait_for(self._input_event.wait(), timeout=timeout)
            if self._input_buffer:
                return self._input_buffer.pop(0)
            return None
        except asyncio.TimeoutError:
            return None
        finally:
            self._input_event.clear()
    
    def add_input(self, line):
        """添加输入到缓冲区"""
        self._input_buffer.append(line)
        self._input_event.set()
    
    def request_cancel(self):
        """请求取消"""
        self._cancel_requested = True
    
    @property
    def cancel_requested(self):
        return self._cancel_requested

def setup_terminal():
    """保存终端状态并设置原始模式"""
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
    except Exception:
        # Windows 可能不支持 termios
        pass
    return old_settings

def restore_terminal(old_settings):
    """恢复终端状态"""
    fd = sys.stdin.fileno()
    try:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    except Exception:
        pass

def read_key():
    """读取单个按键（非阻塞）"""
    try:
        # Unix/Linux/Mac
        fd = sys.stdin.fileno()
        rlist, _, _ = select([fd], [], [], 0)
        if rlist:
            import os
            return os.read(fd, 1)
    except Exception:
        pass
    return b''

async def cancel_listener(cancel_event, input_reader):
    """后台任务：监听键盘输入，检测到取消键时触发取消"""
    print("\n" + "="*60)
    print(f"{Colors.BRIGHT_YELLOW}🎯 取消机制提示：按 Ctrl+C 或在任务执行中按 ESC 键可取消{Colors.RESET}")
    print(f"{Colors.DIM}   提示：ESC 键需要终端处于原始模式{Colors.RESET}")
    print("="*60 + "\n")
    
    old_settings = None
    try:
        old_settings = setup_terminal()
        
        while True:
            key = read_key()
            
            if key:
                # Ctrl+C (0x03)
                if key == b'\x03':
                    print(f"\n{Colors.BRIGHT_RED}⌨️  检测到 Ctrl+C 请求取消！{Colors.RESET}")
                    cancel_event.set()
                    input_reader.request_cancel()
                    break
                
                # ESC 键 (0x1b)
                elif key == b'\x1b':
                    print(f"\n{Colors.BRIGHT_RED}⌨️  检测到 ESC 键请求取消！{Colors.RESET}")
                    cancel_event.set()
                    input_reader.request_cancel()
                    break
            
            await asyncio.sleep(0.01)  # 避免过度占用 CPU
            
    except KeyboardInterrupt:
        pass
    finally:
        if old_settings:
            restore_terminal(old_settings)

class Colors:
    """终端颜色定义"""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

async def chatbot():
    TOTAL_TASK_TIMEOUT = 600
    LLM_TIMEOUT = 180

    # 极短 prompt，不占 token！
    system_prompt = """
    你是专业 AI 助手。
    可生成文件、执行命令。
    
    ##可用技能
    你可以使用专业技能来执行特定任务。每个技能提供专家级的任务指导。
    当你需要使用某个技能时，调用 `get_skill` 工具获取完整的指导内容。
    """

    print(f"LLM_API_KEY:{LLM_API_KEY}, LLM_BASE_URL:{LLM_BASE_URL}, LLM_MODEL:{LLM_MODEL}")

    qwen_35b_llm_client = LocalQwenClient(
        api_key=LLM_API_KEY,
        api_base=LLM_BASE_URL,
        model=LLM_MODEL,
        timeout=LLM_TIMEOUT,
    )

    # 创建取消事件
    cancel_event = asyncio.Event()
    input_reader = AsyncInputReader()
    
    # 创建统计追踪器
    stats_tracker = ToolStatsTracker(auto_save=True, save_path="examples/tool_stats_chatbot.json")
    
    # 包装工具以启用统计
    wrapped_tools = wrap_tools_with_statistics(
        tools=[BashTool(), BashOutputTool(), BashKillTool(), ReadTool(), WriteTool(), EditTool(), SessionNoteTool(), RecallNoteTool(memory_file="/Users/gechunfa1/Documents/ai-code/Mini-Agent/examples/workspace/agent_memory.json")],
        tracker=stats_tracker
    )
    
    # 初始化 Agent
    agent = Agent(
        llm_client=qwen_35b_llm_client,
        tools=wrapped_tools,  # 使用包装后的工具
        max_steps=100,
        system_prompt=system_prompt,
        workspace_dir="./workspace",
    )
    
    # 将 cancel_event 传递给 agent
    agent.cancel_event = cancel_event

    print(f"{Colors.GREEN}✅ 本地模型问答机器人已启动！{Colors.RESET}")
    print(f"{Colors.GREEN}👉 输入消息开始对话，输入 /bye 退出{Colors.RESET}\n")
    print(f"{Colors.BRIGHT_YELLOW}🎯 取消功能测试说明：{Colors.RESET}")
    print(f"{Colors.DIM}   1. 按 Ctrl+C 可在任何时刻请求取消任务{Colors.RESET}")
    print(f"{Colors.DIM}   2. 按 ESC 键（需要终端原始模式）也可请求取消{Colors.RESET}")
    print(f"{Colors.DIM}   3. 任务会在当前步骤完成后停止，保持消息一致性{Colors.RESET}")
    print(f"\n")

    # 启动取消监听任务
    cancel_task = asyncio.create_task(cancel_listener(cancel_event, input_reader))
    
    try:
        while True:
            user_input = input("你：").strip()
            
            # 退出指令
            if user_input.lower() in ["/bye", "bye", "退出", "结束"]:
                print(f"\n{Colors.GREEN}👋 机器人已退出，再见！{Colors.RESET}")
                break
            
            if not user_input:
                print(f"{Colors.YELLOW}⚠️ 请输入有效内容{Colors.RESET}")
                continue
            
            # 检查是否已请求取消
            if input_reader.cancel_requested:
                print(f"{Colors.RED}❌ 前一个任务已被取消，请输入新消息开始新任务{Colors.RESET}")
                # 重置取消状态
                cancel_event.clear()
                input_reader._cancel_requested = False
                continue
            
            # 把用户消息加入对话
            agent.add_user_message(user_input)
            
            print(f"\n{Colors.CYAN}🤖 思考中...{Colors.RESET}")
            print(f"{Colors.DIM}提示：此时可按 Ctrl+C 或 ESC 键测试取消功能{Colors.RESET}\n")
            
            try:
                # 执行推理（传递 cancel_event）
                response = await asyncio.wait_for(agent.run(cancel_event=cancel_event), timeout=TOTAL_TASK_TIMEOUT)
                
                # 输出结果
                print(f"\n{Colors.YELLOW}✅ 助手：{response}{Colors.RESET}\n")
                
            except TimeoutError:
                print(f"\n{Colors.RED}❌ 错误：请求超时，请重试{Colors.RESET}")
            except Exception as e:
                print(f"\n{Colors.RED}❌ 错误：{str(e)}{Colors.RESET}")
    
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}\n⚠️  检测到 Ctrl+C，正在退出...{Colors.RESET}")
    
    finally:
        # 打印统计报告
        print(f"\n{Colors.BRIGHT_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}")
        print(f"{Colors.BOLD}📊 会话统计报告{Colors.RESET}")
        print(f"{Colors.BRIGHT_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}")
        stats_tracker.print_report(show_records=True)
        
        # 取消监听任务
        cancel_task.cancel()
        try:
            await cancel_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    asyncio.run(chatbot())
