"""
Agent State 定义
================

定义自定义的 AgentState，扩展 LangChain 默认状态：
- messages: 消息历史（必需）
- user_id: 用户标识（用于 Memory Store）
- thread_id: 会话标识
- authenticated: 认证状态
- metadata: 其他元数据
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from typing_extensions import NotRequired, TypedDict
from langchain.agents.middleware import AgentState


# ---------------------------------------------------------------------------
# AgentContext - Runtime Context
# ---------------------------------------------------------------------------


class AgentContext(TypedDict):
    """Agent 运行时上下文

    通过 context_schema 传递给 Agent，用于：
    - Memory Store 查询（需要 user_id）
    - 权限验证（需要 user_role）
    - 个性化配置（需要 preferences）
    """

    user_id: str
    user_role: NotRequired[str]
    preferences: NotRequired[dict]


# ---------------------------------------------------------------------------
# ExtendedAgentState - 自定义状态
# ---------------------------------------------------------------------------


class ExtendedAgentState(AgentState):
    """扩展的 Agent State

    在默认 AgentState（包含 messages）基础上添加：
    - user_id: 用于 Memory Store 查询
    - authenticated: 认证状态
    - call_count: 模型调用计数
    - last_tokens: 上次调用 token 数
    """

    # 用户标识（用于 Memory Store）
    user_id: NotRequired[str]

    # 认证状态（用于工具权限）
    authenticated: NotRequired[bool]

    # 模型调用计数（用于限流）
    call_count: NotRequired[int]

    # 上次调用的 token 数（用于监控）
    last_tokens: NotRequired[int]

    # Lane 标识（用于并发管理）
    lane_id: NotRequired[str]

    # 渠道标识（用于 Gateway）
    channel: NotRequired[str]

    # Peer 标识（用于 Gateway）
    peer_id: NotRequired[str]


# ---------------------------------------------------------------------------
# State Helpers
# ---------------------------------------------------------------------------


def create_initial_state(
    user_id: str = "default-user",
    authenticated: bool = False,
    lane_id: str = "lane-0",
    channel: str = "cli",
    peer_id: str = "user-001",
) -> ExtendedAgentState:
    """创建初始状态

    Args:
        user_id: 用户标识
        authenticated: 认证状态
        lane_id: Lane 标识
        channel: 渠道名称
        peer_id: Peer 标识

    Returns:
        ExtendedAgentState 初始状态
    """
    return {
        "messages": [],
        "user_id": user_id,
        "authenticated": authenticated,
        "call_count": 0,
        "last_tokens": 0,
        "lane_id": lane_id,
        "channel": channel,
        "peer_id": peer_id,
    }