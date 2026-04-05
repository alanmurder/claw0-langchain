"""
Agent Core - Agent 创建和配置
================================

使用 LangChain v1 的 create_agent 构建 Agent：
- 多模型支持（OpenAI/Anthropic）
- Checkpointer 持久化
- Memory Store
- Middleware 栈
- Tools 注册
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import os
from pathlib import Path
from typing import Any

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from config import MODEL_PROVIDER, MODEL_NAME
from agent.state import AgentContext, ExtendedAgentState
from agent.tools import create_demo_tools


# ---------------------------------------------------------------------------
# 模型初始化
# ---------------------------------------------------------------------------


def init_model(provider: str = None, model_name: str = None) -> Any:
    """初始化聊天模型

    支持:
    - OpenAI: gpt-4.1, gpt-4.1-mini, gpt-4o, gpt-4o-mini
    - Anthropic: claude-sonnet-4-5, claude-opus-4, claude-haiku-3-5

    Args:
        provider: 模型提供商（默认从环境变量读取）
        model_name: 模型名称（默认从环境变量读取）

    Returns:
        ChatModel 实例
    """
    provider = provider or MODEL_PROVIDER
    model_name = model_name or MODEL_NAME

    # 使用 init_chat_model 自动推断
    model_id = f"{provider}:{model_name}"

    try:
        # 如果有自定义 base_url，直接使用 ChatOpenAI
        base_url = os.getenv("OPENAI_BASE_URL")
        if base_url and provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=model_name,
                api_key=os.getenv("OPENAI_API_KEY"),
                base_url=base_url,
            )
        
        model = init_chat_model(model_id)
        return model
    except Exception as e:
        # 如果推断失败，尝试直接初始化
        if provider == "openai":
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(
                model=model_name,
                api_key=os.getenv("OPENAI_API_KEY"),
                base_url=os.getenv("OPENAI_BASE_URL"),
            )
        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic

            return ChatAnthropic(
                model=model_name,
                api_key=os.getenv("ANTHROPIC_API_KEY"),
            )
        else:
            raise ValueError(f"不支持的模型提供商: {provider}") from e


# ---------------------------------------------------------------------------
# Agent 构建
# ---------------------------------------------------------------------------


def build_agent(
    checkpointer: Any = None,
    store: Any = None,
    middleware: list = None,
    tools: list = None,
    system_prompt: str = None,
    context_schema: type = AgentContext,
    state_schema: type = ExtendedAgentState,
) -> Any:
    """构建生产级 Agent

    Args:
        checkpointer: LangGraph Checkpointer（用于 Session 持久化）
        store: LangGraph Memory Store（用于长期记忆）
        middleware: Middleware 栈
        tools: 工具列表
        system_prompt: 系统提示（可选，默认由 PromptAssemblerMiddleware 生成）
        context_schema: Context 类型定义
        state_schema: State 类型定义

    Returns:
        Compiled Agent (LangGraph CompiledGraph)

    Example:
        >>> checkpointer = SqliteSaver(conn)
        >>> store = InMemoryStore()
        >>> middleware = [PromptAssemblerMiddleware(), ResilienceMiddleware()]
        >>> tools = create_demo_tools()
        >>> agent = build_agent(checkpointer, store, middleware, tools)
        >>> result = agent.invoke({"messages": [...]}, config={"configurable": {"thread_id": "user-123"}})
    """
    # 初始化模型
    model = init_model()

    # 默认工具
    if tools is None:
        tools = create_demo_tools()

    # 默认中间件
    if middleware is None:
        middleware = []

    # 构建 Agent
    agent = create_agent(
        model=model,
        tools=tools,
        middleware=middleware,
        checkpointer=checkpointer,
        store=store,
        context_schema=context_schema,
        state_schema=state_schema,
        # 不使用静态 system_prompt，由 PromptAssemblerMiddleware 动态组装
    )

    return agent


# ---------------------------------------------------------------------------
# Agent 调用封装
# ---------------------------------------------------------------------------


async def invoke_agent(
    agent: Any,
    message: str,
    thread_id: str,
    user_id: str = None,
    context: AgentContext = None,
) -> dict:
    """调用 Agent 的便捷封装

    Args:
        agent: Compiled Agent
        message: 用户消息
        thread_id: 会话 ID（用于 Checkpointer）
        user_id: 用户 ID（用于 Memory Store）
        context: 运行时上下文

    Returns:
        Agent 响应结果
    """
    # 构建 config
    config = {"configurable": {"thread_id": thread_id}}

    # 构建输入
    input_state = {"messages": [{"role": "user", "content": message}]}

    if user_id:
        input_state["user_id"] = user_id

    # 调用 Agent
    result = await agent.invoke(input_state, config=config, context=context)

    return result


async def stream_agent(
    agent: Any,
    message: str,
    thread_id: str,
    user_id: str = None,
    context: AgentContext = None,
    stream_mode: str = "values",
) -> Any:
    """流式调用 Agent

    Args:
        agent: Compiled Agent
        message: 用户消息
        thread_id: 会话 ID
        user_id: 用户 ID
        context: 运行时上下文
        stream_mode: 流模式 ("values" 或 "updates")

    Returns:
        异步迭代器
    """
    config = {"configurable": {"thread_id": thread_id}}

    input_state = {"messages": [{"role": "user", "content": message}]}

    if user_id:
        input_state["user_id"] = user_id

    # 流式调用
    stream = agent.stream(input_state, config=config, stream_mode=stream_mode, context=context)

    return stream


# ---------------------------------------------------------------------------
# Session 状态查询
# ---------------------------------------------------------------------------


def get_session_state(agent: Any, thread_id: str) -> dict:
    """获取会话状态

    Args:
        agent: Compiled Agent（必须有 checkpointer）
        thread_id: 会话 ID

    Returns:
        StateSnapshot 对象
    """
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = agent.get_state(config)
    return snapshot


def get_session_history(agent: Any, thread_id: str) -> list:
    """获取会话历史

    Args:
        agent: Compiled Agent
        thread_id: 会话 ID

    Returns:
        StateSnapshot 列表
    """
    config = {"configurable": {"thread_id": thread_id}}
    history = list(agent.get_state_history(config))
    return history


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    """测试 Agent 构建"""
    from config import print_info, print_success

    print_info("测试 Agent 构建...")

    # 测试模型初始化
    print_info("\n1. 测试模型初始化")
    try:
        model = init_model()
        print_success(f"✓ 模型初始化成功: {model.__class__.__name__}")
    except Exception as e:
        print_info(f"模型初始化需要 API Key: {e}")

    # 测试工具创建
    print_info("\n2. 测试工具创建")
    tools = create_demo_tools()
    print_success(f"✓ 创建了 {len(tools)} 个工具")

    # 测试 Agent 构建（无 Checkpointer）
    print_info("\n3. 测试 Agent 构建（无持久化）")
    try:
        agent = build_agent(tools=tools, middleware=[])
        print_success(f"✓ Agent 构建成功")
        print_info(f"  类型: {agent.__class__.__name__}")
    except Exception as e:
        print_info(f"Agent 构建需要配置: {e}")

    print_success("\n✓ Agent Core 测试完成")