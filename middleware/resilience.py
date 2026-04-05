"""
Resilience Middleware
====================

实现 claw0 s09 的 3层重试洋葱：
1. Auth rotation - 多 API Key/profile 切换
2. Overflow recovery - Context 压缩后重试
3. Tool retry - 工具调用失败重试

使用 wrap_model_call 和 wrap_tool_call 实现
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import os
import time
from typing import Callable, Any
from dataclasses import dataclass
from enum import Enum

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.messages import AIMessage
from config import MAX_OVERFLOW_COMPACTION, print_warning, print_error


# ---------------------------------------------------------------------------
# 异常类型枚举
# ---------------------------------------------------------------------------


class FailoverReason(str, Enum):
    """失败原因分类"""
    overflow = "overflow"        # Context overflow
    auth = "auth"                # Authentication error
    rate_limit = "rate_limit"    # Rate limit
    timeout = "timeout"          # Timeout
    unknown = "unknown"          # Unknown error


# ---------------------------------------------------------------------------
# Profile 定义
# ---------------------------------------------------------------------------


@dataclass
class APIProfile:
    """API 配置 Profile

    用于 Auth rotation，支持多个 API Key 轮换
    """
    name: str
    provider: str
    model_name: str
    api_key: str
    base_url: str = None
    priority: int = 0  # 优先级（越高越先使用）

    def __str__(self) -> str:
        return f"{self.provider}:{self.model_name} (priority={self.priority})"


# ---------------------------------------------------------------------------
# Profile Manager
# ---------------------------------------------------------------------------


class ProfileManager:
    """API Profile 管理器

    功能:
    - 从环境变量加载多个 API Key
    - 按优先级排序
    - 支持轮换和跳过失败的 profile
    """

    def __init__(self):
        self.profiles: list[APIProfile] = []
        self._load_from_env()

    def _load_from_env(self) -> None:
        """从环境变量加载 profiles"""
        # OpenAI profiles
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            self.profiles.append(
                APIProfile(
                    name="openai-primary",
                    provider="openai",
                    model_name=os.getenv("MODEL_NAME", "gpt-4.1-mini"),
                    api_key=openai_key,
                    priority=10,
                )
            )

        # Anthropic profiles
        anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        if anthropic_key:
            self.profiles.append(
                APIProfile(
                    name="anthropic-primary",
                    provider="anthropic",
                    model_name=os.getenv("MODEL_NAME", "claude-sonnet-4-5"),
                    api_key=anthropic_key,
                    priority=5,  # 作为 fallback
                )
            )

        # 按 priority 降序排序
        self.profiles.sort(key=lambda p: p.priority, reverse=True)

    def get_profiles(self) -> list[APIProfile]:
        """获取所有 profiles（按优先级）"""
        return self.profiles

    def get_next_profile(self, failed: APIProfile = None) -> APIProfile:
        """获取下一个可用的 profile（跳过失败的）"""
        if failed:
            # 返回优先级更低的其他 profile
            for profile in self.profiles:
                if profile.priority < failed.priority:
                    return profile

        # 返回最高优先级的 profile
        return self.profiles[0] if self.profiles else None


# ---------------------------------------------------------------------------
# Message Compaction
# ---------------------------------------------------------------------------


def compact_messages(messages: list, target_tokens: int = 100000) -> list:
    """压缩消息历史

    策略:
    - 保留最近 N 条消息
    - 对旧消息进行摘要压缩

    Args:
        messages: 消息列表
        target_tokens: 目标 token 数

    Returns:
        压缩后的消息列表
    """
    # 简化实现：保留最近 10 条消息
    if len(messages) <= 10:
        return messages

    # 创建摘要消息
    summary = f"[历史对话摘要: 共 {len(messages) - 10} 条消息已压缩]"

    # 保留系统消息和最近 10 条
    compacted = []

    # 添加摘要
    compacted.append({"role": "system", "content": summary})

    # 添加最近的消息
    compacted.extend(messages[-10:])

    return compacted


# ---------------------------------------------------------------------------
# Resilience Middleware
# ---------------------------------------------------------------------------


class ResilienceMiddleware(AgentMiddleware):
    """3层重试中间件

    重试层级:
    1. Auth rotation - 切换到下一个 API profile
    2. Overflow recovery - 压缩消息后重试
    3. Tool retry - 重试工具调用

    Args:
        max_retries: 最大重试次数
        retry_delay: 重试延迟（秒）
        profile_manager: Profile 管理器
    """

    def __init__(
        self,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        profile_manager: ProfileManager = None,
    ):
        super().__init__()
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.profile_manager = profile_manager or ProfileManager()
        self.overflow_attempts = 0

    # --- Helper Methods ---
    def _classify_failure(self, exc: Exception) -> FailoverReason:
        """分类失败原因"""
        exc_str = str(exc).lower()

        # Authentication error
        if "auth" in exc_str or "invalid" in exc_str or "unauthorized" in exc_str:
            return FailoverReason.auth

        # Context overflow
        if "context" in exc_str or "length" in exc_str or "overflow" in exc_str or "token" in exc_str:
            return FailoverReason.overflow

        # Rate limit
        if "rate" in exc_str or "limit" in exc_str or "429" in exc_str:
            return FailoverReason.rate_limit

        # Timeout
        if "timeout" in exc_str or "timed out" in exc_str:
            return FailoverReason.timeout

        return FailoverReason.unknown

    def _handle_overflow(self, request: ModelRequest) -> ModelRequest:
        """处理 Context Overflow"""
        self.overflow_attempts += 1

        if self.overflow_attempts > MAX_OVERFLOW_COMPACTION:
            print_error(f"Overflow 压缩已达上限 ({MAX_OVERFLOW_COMPACTION})")
            raise RuntimeError("Context overflow recovery failed")

        print_warning(f"Overflow detected，压缩消息历史 (attempt {self.overflow_attempts})")

        # 压缩消息
        compacted_messages = compact_messages(request.state.get("messages", []))

        # 更新 state
        updated_state = request.state.copy()
        updated_state["messages"] = compacted_messages

        return request.override(state=updated_state)

    # --- Model Call Hook ---
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        """模型调用重试

        流程:
        1. 尝试当前 profile
        2. 如果 Auth 错误 → 切换到下一个 profile
        3. 如果 Overflow → 压缩消息重试
        4. 如果 Rate Limit → 等待后重试
        """
        current_profile = self.profile_manager.get_profiles()[0] if self.profile_manager.profiles else None
        retry_count = 0
        self.overflow_attempts = 0

        while retry_count < self.max_retries:
            try:
                return handler(request)
            except Exception as exc:
                retry_count += 1
                reason = self._classify_failure(exc)

                print_warning(f"模型调用失败 (attempt {retry_count}/{self.max_retries}): {reason}")

                if reason == FailoverReason.auth:
                    # Auth rotation: 切换到下一个 profile
                    next_profile = self.profile_manager.get_next_profile(current_profile)
                    if next_profile:
                        print_warning(f"切换到 fallback profile: {next_profile}")
                        current_profile = next_profile
                        # 在实际实现中需要重新初始化 model
                        # 这里简化处理，继续重试
                    else:
                        print_error("没有可用的 fallback profile")
                        raise

                elif reason == FailoverReason.overflow:
                    # Overflow recovery: 压缩消息
                    request = self._handle_overflow(request)

                elif reason == FailoverReason.rate_limit:
                    # Rate limit: 等待后重试
                    wait_time = self.retry_delay * (2 ** retry_count)  # Exponential backoff
                    print_warning(f"Rate limit，等待 {wait_time} 秒")
                    time.sleep(wait_time)

                else:
                    # Unknown error: 简单重试
                    if retry_count >= self.max_retries:
                        raise

        raise RuntimeError(f"重试次数已达上限 ({self.max_retries})")

    # --- Tool Call Hook ---
    def wrap_tool_call(
        self,
        request,
        handler: Callable,
    ) -> Any:
        """工具调用重试

        简化实现：最多重试 2 次
        """
        max_tool_retries = 2
        retry_count = 0

        while retry_count < max_tool_retries:
            try:
                return handler(request)
            except Exception as exc:
                retry_count += 1
                print_warning(f"工具调用失败 (attempt {retry_count}/{max_tool_retries}): {exc}")

                if retry_count >= max_tool_retries:
                    # 返回错误消息给 Agent
                    from langchain.messages import ToolMessage
                    return ToolMessage(
                        content=f"工具执行失败: {str(exc)}。请尝试其他方法。",
                        tool_call_id=request.tool_call["id"],
                    )

                # 等待后重试
                time.sleep(self.retry_delay)


# ---------------------------------------------------------------------------
# 创建默认 Resilience Middleware
# ---------------------------------------------------------------------------


def create_resilience_middleware() -> ResilienceMiddleware:
    """创建默认的 Resilience Middleware"""
    return ResilienceMiddleware()


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Resilience Middleware...")

    # 测试 Profile Manager
    print_info("\n1. 测试 Profile Manager")
    pm = ProfileManager()
    print_success(f"✓ 加载了 {len(pm.profiles)} 个 profiles")
    for profile in pm.profiles:
        print_info(f"  - {profile}")

    # 测试失败分类
    print_info("\n2. 测试失败分类")
    middleware = ResilienceMiddleware()

    test_errors = [
        Exception("Invalid API key"),
        Exception("Context length exceeded"),
        Exception("Rate limit exceeded"),
    ]
    for exc in test_errors:
        reason = middleware._classify_failure(exc)
        print_info(f"  - '{str(exc)[:30]}...' → {reason}")

    # 测试消息压缩
    print_info("\n3. 测试消息压缩")
    test_messages = [{"role": "user", "content": f"消息 {i}"} for i in range(20)]
    compacted = compact_messages(test_messages)
    print_success(f"✓ 压缩: {len(test_messages)} → {len(compacted)} 条")

    print_success("\n✓ Resilience Middleware 测试完成")