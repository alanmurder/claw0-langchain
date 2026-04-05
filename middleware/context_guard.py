"""
Context Guard Middleware
========================

实现 claw0 s03/s06 的 Context Overflow 检测：
- 检测消息 token 数是否超过阈值
- 主动压缩历史消息
- 防止 API 调用失败

使用 before_model 和 wrap_model_call 实现
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from typing import Callable, Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.messages import AIMessage
from config import CONTEXT_SAFE_LIMIT, print_warning, print_info


# ---------------------------------------------------------------------------
# Token 估算
# ---------------------------------------------------------------------------


def estimate_tokens(messages: list) -> int:
    """估算消息的 token 数

    简化实现：
    - 英文: 1 token ≈ 4 chars
    - 中文: 1 token ≈ 1.5 chars

    Args:
        messages: 消息列表

    Returns:
        估算的 token 数
    """
    total_chars = 0

    for msg in messages:
        # 支持 LangChain 消息对象和字典
        if hasattr(msg, 'content'):
            content = msg.content
        elif isinstance(msg, dict):
            content = msg.get("content", "")
        else:
            content = str(msg)

        if isinstance(content, str):
            total_chars += len(content)
        elif isinstance(content, list):
            # 处理多模态内容
            for block in content:
                if isinstance(block, dict) and "text" in block:
                    total_chars += len(block["text"])

    # 估算 token（平均 3 chars/token）
    return total_chars // 3


def get_messages_length_summary(messages: list) -> str:
    """获取消息长度摘要"""
    total = len(messages)
    user_count = 0
    assistant_count = 0
    system_count = 0

    for m in messages:
        # 支持 LangChain 消息对象和字典
        if hasattr(m, 'type'):
            msg_type = m.type
        elif isinstance(m, dict):
            msg_type = m.get("role", "unknown")
        else:
            msg_type = "unknown"

        if msg_type == "human" or msg_type == "user":
            user_count += 1
        elif msg_type == "ai" or msg_type == "assistant":
            assistant_count += 1
        elif msg_type == "system":
            system_count += 1

    return f"总 {total} 条 (user={user_count}, assistant={assistant_count}, system={system_count})"


# ---------------------------------------------------------------------------
# 消息压缩策略
# ---------------------------------------------------------------------------


def summarize_messages(messages: list, keep_recent: int = 10) -> list:
    """摘要旧消息，保留最近的消息

    Args:
        messages: 消息列表
        keep_recent: 保留最近 N 条

    Returns:
        压缩后的消息列表
    """
    if len(messages) <= keep_recent:
        return messages

    # 统计旧消息
    old_messages = messages[:-keep_recent]

    # 创建摘要
    summary_parts = []
    for msg in old_messages:
        # 支持 LangChain 消息对象和字典
        if hasattr(msg, 'type'):
            role = msg.type
        elif isinstance(msg, dict):
            role = msg.get("role", "unknown")
        else:
            role = "unknown"

        if hasattr(msg, 'content'):
            content_preview = str(msg.content)[:50]
        elif isinstance(msg, dict):
            content_preview = str(msg.get("content", ""))[:50]
        else:
            content_preview = str(msg)[:50]

        summary_parts.append(f"[{role}]: {content_preview}...")

    summary = "\n历史对话摘要:\n" + "\n".join(summary_parts[-5:])  # 只显示最近 5 条摘要

    # 构建新消息列表
    compacted = [
        {"role": "system", "content": summary},
    ]
    compacted.extend(messages[-keep_recent:])

    return compacted


def smart_compact(messages: list, target_tokens: int) -> list:
    """智能压缩策略

    根据目标 token 数，动态决定保留多少消息

    Args:
        messages: 消息列表
        target_tokens: 目标 token 数

    Returns:
        压缩后的消息列表
    """
    current_tokens = estimate_tokens(messages)

    if current_tokens <= target_tokens:
        return messages

    # 计算需要保留的消息比例
    ratio = target_tokens / current_tokens
    keep_count = int(len(messages) * ratio)

    # 至少保留 5 条
    keep_count = max(5, keep_count)

    return summarize_messages(messages, keep_recent=keep_count)


# ---------------------------------------------------------------------------
# Context Guard Middleware
# ---------------------------------------------------------------------------


class ContextGuardMiddleware(AgentMiddleware):
    """Context Overflow 检测与压缩中间件

    功能:
    - 在 before_model 检测 token 数
    - 如果超过阈值，触发压缩
    - 在 wrap_model_call 中执行压缩

    Args:
        safe_limit: 安全 token 阈值
        compact_strategy: 压缩策略 ("summarize" 或 "smart")
    """

    def __init__(
        self,
        safe_limit: int = CONTEXT_SAFE_LIMIT,
        compact_strategy: str = "smart",
    ):
        super().__init__()
        self.safe_limit = safe_limit
        self.compact_strategy = compact_strategy
        self.overflow_detected = False

    # --- Node-style Hook ---
    def before_model(self, state: dict, runtime) -> dict[str, Any] | None:
        """在模型调用前检测 overflow

        如果检测到 overflow，设置 flag
        """
        messages = state.get("messages", [])
        token_count = estimate_tokens(messages)

        print_info(f"Context Guard: {token_count} tokens ({get_messages_length_summary(messages)})")

        if token_count > self.safe_limit:
            self.overflow_detected = True
            print_warning(f"⚠ Context Overflow 检测: {token_count} > {self.safe_limit}")
            # 不立即返回，让 wrap_model_call 处理

        return None

    # --- Wrap-style Hook ---
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        """执行消息压缩（如果检测到 overflow）"""
        if self.overflow_detected:
            # 压缩消息
            messages = request.state.get("messages", [])

            if self.compact_strategy == "smart":
                compacted = smart_compact(messages, self.safe_limit // 2)
            else:
                compacted = summarize_messages(messages)

            print_warning(f"Context Guard: 压缩 {len(messages)} → {len(compacted)} 条消息")

            # 更新 state
            updated_state = request.state.copy()
            updated_state["messages"] = compacted

            # 重置 flag
            self.overflow_detected = False

            # 使用压缩后的 state
            request = request.override(state=updated_state)

        return handler(request)

    # --- Post-check Hook ---
    def after_model(self, state: dict, runtime) -> dict[str, Any] | None:
        """模型调用后记录状态"""
        messages = state.get("messages", [])
        token_count = estimate_tokens(messages)

        # 可以在这里添加更多统计逻辑
        return None


# ---------------------------------------------------------------------------
# 简化版本（仅使用 wrap_model_call）
# ---------------------------------------------------------------------------


def create_simple_context_guard(safe_limit: int = CONTEXT_SAFE_LIMIT):
    """创建简化的 Context Guard（仅使用 wrap_model_call）

    Returns:
        wrap_model_call 函数
    """
    from langchain.agents.middleware import wrap_model_call

    @wrap_model_call
    def simple_guard(request, handler):
        messages = request.state.get("messages", [])
        token_count = estimate_tokens(messages)

        if token_count > safe_limit:
            print_warning(f"Context Overflow: {token_count} tokens")
            compacted = summarize_messages(messages)
            updated_state = request.state.copy()
            updated_state["messages"] = compacted
            request = request.override(state=updated_state)

        return handler(request)

    return simple_guard


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Context Guard...")

    # 测试 token 估算
    print_info("\n1. 测试 token 估算")
    test_messages = [
        {"role": "user", "content": "这是一条测试消息"},
        {"role": "assistant", "content": "收到，我会处理"},
        {"role": "user", "content": "请帮我完成任务"},
    ]
    tokens = estimate_tokens(test_messages)
    print_success(f"✓ Token 估算: {tokens}")

    # 测试消息压缩
    print_info("\n2. 测试消息压缩")
    long_messages = [{"role": "user", "content": f"消息 {i} " * 100} for i in range(30)]
    compacted = summarize_messages(long_messages)
    print_success(f"✓ 压缩: {len(long_messages)} → {len(compacted)} 条")

    # 测试智能压缩
    print_info("\n3. 测试智能压缩")
    smart_result = smart_compact(long_messages, target_tokens=5000)
    final_tokens = estimate_tokens(smart_result)
    print_success(f"✓ 智能: {len(long_messages)} → {len(smart_result)} 条, {final_tokens} tokens")

    # 测试 Middleware
    print_info("\n4. 测试 Middleware")
    guard = ContextGuardMiddleware(safe_limit=100)
    print_success(f"✓ ContextGuardMiddleware 已创建")
    print_info(f"  - safe_limit: {guard.safe_limit}")
    print_info(f"  - strategy: {guard.compact_strategy}")

    print_success("\n✓ Context Guard 测试完成")