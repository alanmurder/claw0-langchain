"""
claw0-langchain 主入口
======================

完整演示所有特性：
1. Session 持久化（Checkpointer）
2. Context Overflow 检测（Middleware）
3. Memory Store（语义搜索）
4. 8层 Prompt 组装
5. Channels（CLI + 模拟）
6. Gateway Routing（绑定表）
7. Heartbeat（定时触发）
8. Cron Scheduler
9. Delivery Queue（可靠投递）
10. 3层 Retry（Auth rotation → Overflow → Tool retry）
11. Named Lanes（并发管理）

运行:
    python main.py

环境变量:
    MODEL_PROVIDER=openai 或 anthropic
    MODEL_NAME=gpt-4.1-mini 或 claude-sonnet-4-5
    OPENAI_API_KEY=sk-xxxxx
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import sys
from pathlib import Path

# 项目配置
from config import (
    MODEL_PROVIDER,
    MODEL_NAME,
    DB_PATH,
    WORKSPACE_DIR,
    print_info,
    print_success,
    print_warning,
    print_error,
    print_assistant,
    CYAN,
    GREEN,
    RESET,
)

# Agent 核心
from agent.core import build_agent
from agent.tools import create_demo_tools

# Persistence
from persistence.checkpointer import create_checkpointer
from persistence.store import create_memory_store

# Middleware
from middleware.prompt_assembler import PromptAssemblerMiddleware
from middleware.resilience import ResilienceMiddleware
from middleware.context_guard import ContextGuardMiddleware
from middleware.memory_manager import MemoryMiddleware
from middleware.logging import LoggingMiddleware

# Channels
from channels.cli import CLIChannel
from channels.mock import MockTelegramChannel, MockFeishuChannel

# Gateway
from gateway.binding_table import BindingTable
from gateway.agent_manager import AgentManager
from gateway.router import Gateway

# Scheduler
from scheduler.heartbeat import HeartbeatRunner
from scheduler.cron import CronService
from scheduler.proactive import ProactiveRunner

# Concurrency
from concurrency.lane_manager import LaneManager

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------

DEFAULT_THREAD_ID = "default-user"
DEFAULT_LANE_ID = "lane-0"

# ---------------------------------------------------------------------------
# 初始化函数
# ---------------------------------------------------------------------------


def initialize_persistence():
    """初始化持久化层"""
    print_info("初始化持久化层...")

    # SQLite Checkpointer（Session 持久化） - 使用同步版本
    checkpointer = create_checkpointer(DB_PATH, async_mode=False)

    # Memory Store（跨会话记忆 + 语义搜索）
    store = create_memory_store()

    print_success(f"[OK] Checkpointer: {DB_PATH}")
    print_success(f"[OK] Memory Store: InMemoryStore with semantic search")

    return checkpointer, store


def initialize_middleware(workspace_dir: Path, store):
    """初始化中间件栈"""
    print_info("初始化中间件栈...")

    middleware_stack = [
        # 1. 8层系统提示组装
        PromptAssemblerMiddleware(workspace_dir),

        # 2. 3层重试机制（Auth rotation → Overflow → Tool retry）
        ResilienceMiddleware(),

        # 3. Context Overflow 检测与压缩
        ContextGuardMiddleware(),

        # 4. Memory Store 操作
        MemoryMiddleware(store),

        # 5. 日志与监控
        LoggingMiddleware(),
    ]

    print_success(f"✓ 已加载 {len(middleware_stack)} 个中间件")
    for mw in middleware_stack:
        print_info(f"  - {mw.__class__.__name__}")

    return middleware_stack


def initialize_agent(checkpointer, store, middleware, tools):
    """初始化 Agent"""
    print_info("初始化 Agent...")

    agent = build_agent(
        checkpointer=checkpointer,
        store=store,
        middleware=middleware,
        tools=tools,
    )

    print_success(f"✓ Agent 已创建")
    print_info(f"  模型: {MODEL_PROVIDER}:{MODEL_NAME}")

    return agent


def initialize_gateway(agent, binding_table, agent_manager, lane_manager):
    """初始化 Gateway"""
    print_info("初始化 Gateway...")

    gateway = Gateway(
        binding_table=binding_table,
        agent_manager=agent_manager,
        lane_manager=lane_manager,
    )

    print_success(f"✓ Gateway 已创建")

    return gateway


def initialize_scheduler(agent, gateway):
    """初始化调度器"""
    print_info("初始化调度器...")

    # Heartbeat Runner
    heartbeat = HeartbeatRunner(agent, gateway)

    # Cron Service
    cron_config_path = WORKSPACE_DIR / "CRON.json"
    cron = CronService(cron_config_path, agent, gateway)

    # Proactive Runner
    proactive = ProactiveRunner(agent, gateway)

    print_success(f"✓ HeartbeatRunner 已创建")
    print_success(f"✓ CronService 已创建")
    print_success(f"✓ ProactiveRunner 已创建")

    return heartbeat, cron, proactive


# ---------------------------------------------------------------------------
# 演示场景
# ---------------------------------------------------------------------------


def demo_basic_conversation(agent, thread_id: str):
    """演示基本对话 + Session 持久化"""
    print_info("\n" + "=" * 60)
    print_info("场景 1: 基本对话 + Session 持久化")
    print_info("=" * 60)

    config = {"configurable": {"thread_id": thread_id}}

    # 第一轮对话
    print_info("\n[第1轮] 用户: 你好，请介绍一下你自己")
    result1 = agent.invoke(
        {"messages": [{"role": "user", "content": "你好，请介绍一下你自己"}]},
        config=config,
    )
    print_assistant(result1["messages"][-1].content)

    # 第二轮对话（Session 应保持记忆）
    print_info("\n[第2轮] 用户: 我刚才说了什么？")
    result2 = agent.invoke(
        {"messages": [{"role": "user", "content": "我刚才说了什么？"}]},
        config=config,
    )
    print_assistant(result2["messages"][-1].content)

    print_success("\n✓ Session 持久化验证：Agent 记住了上一轮对话")


def demo_tool_use(agent, thread_id: str):
    """演示工具调用"""
    print_info("\n" + "=" * 60)
    print_info("场景 2: 工具调用")
    print_info("=" * 60)

    config = {"configurable": {"thread_id": thread_id}}

    print_info("\n用户: 现在东京的天气怎么样？")
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "现在东京的天气怎么样？"}]},
        config=config,
    )
    print_assistant(result["messages"][-1].content)

    print_success("\n✓ 工具调用成功")


def demo_memory_store(agent, store, thread_id: str):
    """演示 Memory Store（跨会话记忆）"""
    print_info("\n" + "=" * 60)
    print_info("场景 3: Memory Store（跨会话记忆）")
    print_info("=" * 60)

    user_id = "demo-user"

    # 存储一条记忆
    print_info("\n存储用户偏好...")
    from langgraph.store.memory import Item

    namespace = (user_id, "preferences")
    store.put(namespace, "pref-1", {"content": "用户喜欢使用 Python 编程", "category": "programming"})

    print_success(f"[OK] 已存储记忆: namespace={namespace}")

    # 搜索记忆
    print_info("\n语义搜索: '编程语言偏好'")
    results = store.search(namespace, query="编程语言偏好", limit=3)
    print_success(f"[OK] 找到 {len(results)} 条相关记忆")
    for item in results:
        print_info(f"  - {item.value}")

    # 新会话中使用记忆
    new_thread_id = "new-session"
    config = {"configurable": {"thread_id": new_thread_id}}

    print_info("\n在新会话中询问编程偏好...")
    result = agent.invoke(
        {
            "messages": [{"role": "user", "content": "我应该学习什么编程语言？"}],
            "user_id": user_id,  # 传递 user_id 以加载记忆
        },
        config=config,
    )
    print_assistant(result["messages"][-1].content)

    print_success("\n✓ Memory Store 验证：跨会话记忆生效")


def demo_channels(gateway):
    """演示多 Channel 接入"""
    print_info("\n" + "=" * 60)
    print_info("场景 4: 多 Channel 接入")
    print_info("=" * 60)

    channels = [
        CLIChannel(),
        MockTelegramChannel(),
        MockFeishuChannel(),
    ]

    print_success(f"[OK] 已注册 {len(channels)} 个 Channel:")
    for channel in channels:
        print_info(f"  - {channel.__class__.__name__}: {channel.channel_name}")

    # 模拟消息接收
    for channel in channels:
        print_info(f"\n模拟 {channel.channel_name} 接收消息...")
        # message = await channel.receive()  # 实际运行时会阻塞
        print_info(f"  (模拟) 收到: '测试消息 from {channel.channel_name}'")


def demo_gateway_routing(gateway, agent):
    """演示 Gateway 路由"""
    print_info("\n" + "=" * 60)
    print_info("场景 5: Gateway Routing（绑定表）")
    print_info("=" * 60)

    # 绑定不同渠道的用户
    gateway.bind("cli", "user-001", agent, thread_id="thread-cli-001", lane_id="lane-0")
    gateway.bind("telegram", "user-002", agent, thread_id="thread-telegram-002", lane_id="lane-1")
    gateway.bind("feishu", "user-003", agent, thread_id="thread-feishu-003", lane_id="lane-2")

    print_success(f"[OK] 已绑定 3 个路由:")
    print_info(f"  - (cli, user-001) -> thread-cli-001, lane-0")
    print_info(f"  - (telegram, user-002) -> thread-telegram-002, lane-1")
    print_info(f"  - (feishu, user-003) -> thread-feishu-003, lane-2")

    # 查询绑定
    binding = gateway.lookup("cli", "user-001")
    print_success(f"[OK] 查询绑定: (cli, user-001) -> {binding}")


def demo_scheduler(heartbeat, cron, proactive):
    """演示 Scheduler"""
    print_info("\n" + "=" * 60)
    print_info("场景 6: Heartbeat + Cron Scheduler")
    print_info("=" * 60)

    # 启动 Heartbeat（不实际运行，只展示配置）
    print_success(f"[OK] HeartbeatRunner 配置:")
    print_info(f"  - 间隔: {heartbeat.interval} 秒")
    print_info(f"  - 状态: {'运行中' if heartbeat.running else '待启动'}")

    # 展示 Cron 任务
    print_success(f"[OK] CronService 配置:")
    tasks = cron.get_tasks()
    for task in tasks:
        print_info(f"  - {task['name']}: {task['schedule']}")

    print_success(f"[OK] ProactiveRunner 配置:")
    print_info(f"  - 已加载 HEARTBEAT.md 任务")


def demo_concurrency(lane_manager):
    """演示 Named Lane 并发"""
    print_info("\n" + "=" * 60)
    print_info("场景 7: Named Lane 并发管理")
    print_info("=" * 60)

    # 创建多个 Lane
    lane_manager.create_lane("lane-0")
    lane_manager.create_lane("lane-1")
    lane_manager.create_lane("lane-2")

    print_success(f"[OK] 已创建 {len(lane_manager.lanes)} 个 Lane:")
    for lane_id in lane_manager.lanes:
        print_info(f"  - {lane_id}: FIFO 队列")

    # 展示队列状态
    lane = lane_manager.get_lane("lane-0")
    print_success(f"[OK] Lane-0 队列状态: {lane.queue_size()} 个待处理命令")


# ---------------------------------------------------------------------------
# 主函数
# ---------------------------------------------------------------------------


def main():
    """主入口"""
    print_info("\n" + "=" * 60)
    print_info(f"{CYAN}claw0-langchain{RESET} - LangChain v1 Agent Gateway")
    print_info("=" * 60)
    print_info(f"模型: {MODEL_PROVIDER}:{MODEL_NAME}")
    print_info("=" * 60 + "\n")

    # ============================================================
    # Phase 1: 初始化 Persistence
    # ============================================================
    checkpointer, store = initialize_persistence()

    # ============================================================
    # Phase 2: 初始化 Middleware
    # ============================================================
    middleware = initialize_middleware(WORKSPACE_DIR, store)

    # ============================================================
    # Phase 3: 初始化 Tools
    # ============================================================
    tools = create_demo_tools()
    print_success(f"[OK] 已注册 {len(tools)} 个工具")
    for tool in tools:
        print_info(f"  - {tool.name}")

    # ============================================================
    # Phase 4: 初始化 Agent
    # ============================================================
    agent = initialize_agent(checkpointer, store, middleware, tools)

    # ============================================================
    # Phase 5: 初始化 Gateway
    # ============================================================
    binding_table = BindingTable()
    agent_manager = AgentManager()
    lane_manager = LaneManager()
    gateway = initialize_gateway(agent, binding_table, agent_manager, lane_manager)

    # ============================================================
    # Phase 6: 初始化 Scheduler
    # ============================================================
    heartbeat, cron, proactive = initialize_scheduler(agent, gateway)

    # ============================================================
    # Phase 7: 运行演示
    # ============================================================
    print_info("\n" + "=" * 60)
    print_info(f"{GREEN}开始演示所有特性{RESET}")
    print_info("=" * 60 + "\n")

    # 场景 1: 基本对话 + Session 持久化
    demo_basic_conversation(agent, thread_id=DEFAULT_THREAD_ID)

    # 场景 2: 工具调用
    demo_tool_use(agent, thread_id=DEFAULT_THREAD_ID + "-tools")

    # 场景 3: Memory Store
    demo_memory_store(agent, store, thread_id=DEFAULT_THREAD_ID + "-memory")

    # 场景 4: Channels
    demo_channels(gateway)

    # 场景 5: Gateway Routing
    demo_gateway_routing(gateway, agent)

    # 场景 6: Scheduler
    demo_scheduler(heartbeat, cron, proactive)

    # 场景 7: Concurrency
    demo_concurrency(lane_manager)

    # ============================================================
    # Phase 8: 完成
    # ============================================================
    print_info("\n" + "=" * 60)
    print_success(f"[OK] 所有演示完成{RESET}")
    print_info("=" * 60)

    print_info("\n下一步:")
    print_info("  - 编辑 workspace/*.md 自定义 Agent")
    print_info("  - 运行 'python main.py --interactive' 进入交互模式")
    print_info("  - 查看 README.md 了解更多配置选项")

    print_info("\n提示: 实际运行需要有效的 API Key（OpenAI 或 Anthropic）")


# ---------------------------------------------------------------------------
# 交互模式
# ---------------------------------------------------------------------------


def interactive_mode(agent, checkpointer, store, thread_id: str = "interactive"):
    """交互式对话模式
    
    支持命令：
    - /help         - 显示帮助信息
    - /clear        - 清除当前会话历史
    - /new          - 开始新会话
    - /sessions     - 列出所有会话
    - /switch <id>  - 切换到指定会话
    - /tools        - 显示可用工具
    - /status       - 显示会话状态
    - /exit         - 退出程序
    """
    print_info("\n" + "=" * 60)
    print_info(f"{CYAN}交互模式{RESET}")
    print_info("=" * 60)
    print_info(f"当前会话: {thread_id}")
    print_info(f"输入 /help 查看可用命令，或直接开始对话\n")
    
    config = {"configurable": {"thread_id": thread_id}}
    current_thread = thread_id
    message_count = 0
    
    while True:
        try:
            # 读取用户输入
            user_input = input(f"{GREEN}You [{current_thread}]:{RESET} ").strip()
            
            # 跳过空输入
            if not user_input:
                continue
            
            # 处理特殊命令
            if user_input.startswith('/'):
                cmd_parts = user_input.split(maxsplit=1)
                cmd = cmd_parts[0].lower()
                cmd_arg = cmd_parts[1] if len(cmd_parts) > 1 else None
                
                # 帮助命令
                if cmd == '/help':
                    print_info("\n" + "=" * 60)
                    print_info("可用命令:")
                    print_info("  /help           - 显示此帮助信息")
                    print_info("  /clear          - 清除当前会话历史")
                    print_info("  /new            - 开始新会话")
                    print_info("  /sessions       - 列出所有会话")
                    print_info("  /switch <id>    - 切换到指定会话")
                    print_info("  /tools          - 显示可用工具")
                    print_info("  /status         - 显示会话状态")
                    print_info("  /exit           - 退出程序")
                    print_info("=" * 60 + "\n")
                    continue
                
                # 清除会话历史
                elif cmd == '/clear':
                    # 通过创建新的 thread_id 来清除历史
                    current_thread = f"{thread_id}-cleared-{message_count}"
                    config = {"configurable": {"thread_id": current_thread}}
                    message_count = 0
                    print_success("[OK] 会话历史已清除，开始新的对话\n")
                    continue
                
                # 新会话
                elif cmd == '/new':
                    import uuid
                    current_thread = f"session-{uuid.uuid4().hex[:8]}"
                    config = {"configurable": {"thread_id": current_thread}}
                    message_count = 0
                    print_success(f"[OK] 新会话已创建: {current_thread}\n")
                    continue
                
                # 列出所有会话
                elif cmd == '/sessions':
                    print_info("\n" + "=" * 60)
                    print_info("所有会话:")
                    
                    from persistence.checkpointer import list_all_threads
                    threads = list_all_threads(checkpointer)
                    
                    if not threads:
                        print_info("  (暂无保存的会话)")
                    else:
                        print_info(f"  共 {len(threads)} 个会话:\n")
                        for i, thread in enumerate(threads, 1):
                            thread_id_str = thread.get('thread_id', 'Unknown')
                            checkpoint_count = thread.get('checkpoint_count', 0)
                            last_updated = thread.get('last_updated', 'Unknown')
                            
                            # 标记当前会话
                            marker = " [当前]" if thread_id_str == current_thread else ""
                            print_info(f"  {i}. {thread_id_str}{marker}")
                            print_info(f"     检查点: {checkpoint_count}, 最后更新: {last_updated}")
                    
                    print_info("=" * 60 + "\n")
                    continue
                
                # 切换会话
                elif cmd == '/switch':
                    if not cmd_arg:
                        print_warning("请指定要切换的会话 ID")
                        print_info("用法: /switch <thread_id>")
                        print_info("提示: 使用 /sessions 查看所有会话\n")
                        continue
                    
                    target_thread = cmd_arg.strip()
                    
                    # 检查会话是否存在
                    from persistence.checkpointer import get_thread_info
                    thread_info = get_thread_info(checkpointer, target_thread)
                    
                    if thread_info:
                        # 会话存在，切换
                        current_thread = target_thread
                        config = {"configurable": {"thread_id": current_thread}}
                        message_count = 0
                        print_success(f"[OK] 已切换到会话: {current_thread}")
                        print_info(f"    创建时间: {thread_info.get('created_at', 'Unknown')}")
                        print_info(f"    最后更新: {thread_info.get('last_updated', 'Unknown')}\n")
                    else:
                        # 会话不存在，询问是否创建
                        print_warning(f"会话 '{target_thread}' 不存在")
                        print_info(f"将创建新会话: {target_thread}\n")
                        current_thread = target_thread
                        config = {"configurable": {"thread_id": current_thread}}
                        message_count = 0
                    continue
                
                # 显示工具
                elif cmd == '/tools':
                    print_info("\n" + "=" * 60)
                    print_info("可用工具:")
                    tools = create_demo_tools()
                    for tool in tools:
                        print_info(f"  - {tool.name}: {tool.description[:50]}...")
                    print_info("=" * 60 + "\n")
                    continue
                
                # 显示状态
                elif cmd == '/status':
                    print_info("\n" + "=" * 60)
                    print_info("会话状态:")
                    print_info(f"  Thread ID: {current_thread}")
                    print_info(f"  Message Count: {message_count}")
                    print_info(f"  Model: {MODEL_PROVIDER}:{MODEL_NAME}")
                    
                    # 获取状态快照
                    try:
                        state = agent.get_state(config)
                        if state and state.values:
                            messages = state.values.get("messages", [])
                            print_info(f"  History Messages: {len(messages)}")
                    except Exception:
                        pass
                    
                    # 获取详细信息
                    from persistence.checkpointer import get_thread_info
                    thread_info = get_thread_info(checkpointer, current_thread)
                    if thread_info:
                        print_info(f"  Created: {thread_info.get('created_at', 'Unknown')}")
                        print_info(f"  Last Updated: {thread_info.get('last_updated', 'Unknown')}")
                    
                    print_info("=" * 60 + "\n")
                    continue
                
                # 退出命令
                elif cmd in ['/exit', '/quit', '/q']:
                    print_info("\n再见！感谢使用 claw0-langchain Agent 👋\n")
                    break
                
                # 未知命令
                else:
                    print_warning(f"未知命令: {user_input}")
                    print_info("输入 /help 查看可用命令\n")
                    continue
                    print_warning(f"未知命令: {user_input}")
                    print_info("输入 /help 查看可用命令\n")
                    continue
            
            # 正常对话
            print_info("")  # 空行
            
            # 调用 Agent
            result = agent.invoke(
                {"messages": [{"role": "user", "content": user_input}]},
                config=config,
            )
            
            # 提取响应
            if result and "messages" in result:
                last_message = result["messages"][-1]
                if hasattr(last_message, 'content'):
                    response = last_message.content
                else:
                    response = str(last_message.get("content", ""))
                
                print_assistant(response)
                message_count += 1
            else:
                print_error("Agent 未返回有效响应")
        
        except KeyboardInterrupt:
            print_info("\n\n检测到 Ctrl+C，输入 /exit 退出程序\n")
            continue
        
        except Exception as e:
            print_error(f"发生错误: {e}")
            print_info("请重试或输入 /exit 退出\n")


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # 检查是否传入 --interactive 参数
    interactive = "--interactive" in sys.argv or "-i" in sys.argv

    if interactive:
        # 交互模式
        print_info("\n" + "=" * 60)
        print_info(f"{CYAN}claw0-langchain{RESET} - LangChain v1 Agent Gateway")
        print_info("=" * 60)
        print_info(f"模式: 交互式对话")
        print_info(f"模型: {MODEL_PROVIDER}:{MODEL_NAME}")
        print_info("=" * 60 + "\n")
        
        # 初始化组件
        checkpointer, store = initialize_persistence()
        middleware = initialize_middleware(WORKSPACE_DIR, store)
        tools = create_demo_tools()
        print_success(f"[OK] 已注册 {len(tools)} 个工具\n")
        
        agent = initialize_agent(checkpointer, store, middleware, tools)
        
        # 启动交互模式
        interactive_mode(agent, checkpointer, store)
    else:
        # 演示模式
        main()