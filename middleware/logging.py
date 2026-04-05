"""
Logging Middleware
==================

实现日志与监控功能：
- 记录模型调用次数
- 记录工具调用情况
- 输出执行统计
- 监控 token 使用

使用 before/after hooks 实现
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from typing import Any, Callable
from datetime import datetime

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.agents.middleware import before_agent, after_agent, before_model, after_model
from langgraph.runtime import Runtime
from config import print_info, print_success, CYAN, GREEN, YELLOW, RESET


# ---------------------------------------------------------------------------
# 统计数据
# ---------------------------------------------------------------------------


class ExecutionStats:
    """执行统计

    记录:
    - 模型调用次数
    - 工具调用次数
    - 总 token 数
    - 执行时间
    """

    def __init__(self):
        self.model_calls = 0
        self.tool_calls = 0
        self.total_tokens = 0
        self.errors = 0
        self.start_time: datetime = None
        self.end_time: datetime = None
        self.tool_names: list[str] = []

    def start(self) -> None:
        """开始计时"""
        self.start_time = datetime.now()

    def end(self) -> None:
        """结束计时"""
        self.end_time = datetime.now()

    def duration(self) -> float:
        """计算执行时间（秒）"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0

    def summary(self) -> str:
        """生成摘要"""
        lines = [
            f"执行统计:",
            f"  - 模型调用: {self.model_calls} 次",
            f"  - 工具调用: {self.tool_calls} 次 ({', '.join(self.tool_names) if self.tool_names else '无'})",
            f"  - 总 Token: {self.total_tokens}",
            f"  - 错误次数: {self.errors}",
            f"  - 执行时间: {self.duration():.2f}s",
        ]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Logging Middleware
# ---------------------------------------------------------------------------


class LoggingMiddleware(AgentMiddleware):
    """日志与监控中间件

    功能:
    - 记录所有执行步骤
    - 统计调用次数和 token 使用
    - 输出详细日志

    Args:
        verbose: 是否输出详细日志
        track_tokens: 是否追踪 token 使用
    """

    def __init__(self, verbose: bool = True, track_tokens: bool = True):
        super().__init__()
        self.verbose = verbose
        self.track_tokens = track_tokens
        self.stats = ExecutionStats()

    # --- Node-style Hooks ---
    def before_agent(self, state: dict, runtime: Runtime) -> dict[str, Any] | None:
        """Agent 启动时初始化统计"""
        self.stats = ExecutionStats()
        self.stats.start()

        if self.verbose:
            print_info(f"\n{CYAN}[Agent Started]{RESET}")
            print_info(f"  Messages: {len(state.get('messages', []))}")

        return None

    def before_model(self, state: dict, runtime: Runtime) -> dict[str, Any] | None:
        """模型调用前记录"""
        self.stats.model_calls += 1

        if self.verbose:
            print_info(f"\n{GREEN}[Model Call #{self.stats.model_calls}]{RESET}")
            msg_count = len(state.get("messages", []))
            print_info(f"  Input messages: {msg_count}")

        return None

    def after_model(self, state: dict, runtime: Runtime) -> dict[str, Any] | None:
        """模型响应后记录"""
        # 尝试获取 token 使用（如果可用）
        last_msg = state.get("messages", [])[-1] if state.get("messages") else None

        if last_msg and hasattr(last_msg, "usage_metadata"):
            usage = last_msg.usage_metadata
            tokens = usage.get("total_tokens", 0) if isinstance(usage, dict) else getattr(usage, "total_tokens", 0)
            self.stats.total_tokens += tokens

            if self.verbose and self.track_tokens:
                print_info(f"  Output tokens: {tokens}")

        if self.verbose:
            # 显示响应摘要
            if last_msg:
                content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                if isinstance(content, str):
                    preview = content[:100] + "..." if len(content) > 100 else content
                    print_info(f"  Response preview: {preview}")

            # 显示工具调用
            if last_msg and hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
                tool_names = [tc.name if hasattr(tc, "name") else tc.get("name") for tc in last_msg.tool_calls]
                print_info(f"  Tool calls: {tool_names}")
                self.stats.tool_names.extend(tool_names)

        return None

    def after_agent(self, state: dict, runtime: Runtime) -> dict[str, Any] | None:
        """Agent 完成时输出统计"""
        self.stats.end()

        if self.verbose:
            print_info(f"\n{GREEN}[Agent Completed]{RESET}")
            print_info(self.stats.summary())

        return None

    # --- Wrap-style Hook for Tool Monitoring ---
    def wrap_tool_call(self, request, handler: Callable) -> Any:
        """监控工具调用"""
        tool_name = request.tool_call.get("name", "unknown")
        tool_args = request.tool_call.get("args", {})

        self.stats.tool_calls += 1

        if self.verbose:
            print_info(f"\n{YELLOW}[Tool Call: {tool_name}]{RESET}")
            print_info(f"  Args: {tool_args}")

        try:
            result = handler(request)

            if self.verbose:
                # 显示结果摘要
                content = result.content if hasattr(result, "content") else str(result)
                preview = str(content)[:100] + "..." if len(str(content)) > 100 else str(content)
                print_info(f"  Result: {preview}")

            return result
        except Exception as e:
            self.stats.errors += 1

            if self.verbose:
                print_info(f"  Error: {e}")

            raise


# ---------------------------------------------------------------------------
# Decorator-based Logging（简化版本）
# ---------------------------------------------------------------------------


def create_simple_logging_middleware():
    """创建简化版日志中间件（使用 decorator）"""
    stats = ExecutionStats()

    @before_agent
    def log_start(state, runtime):
        stats.start()
        print_info(f"[Agent Started]")
        return None

    @after_model
    def log_model(state, runtime):
        stats.model_calls += 1
        print_info(f"[Model Call #{stats.model_calls}]")
        return None

    @after_agent
    def log_end(state, runtime):
        stats.end()
        print_info(f"[Agent Completed]")
        print_info(stats.summary())
        return None

    return [log_start, log_model, log_end]


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Logging Middleware...")

    # 测试 ExecutionStats
    print_info("\n1. 测试 ExecutionStats")
    stats = ExecutionStats()
    stats.start()
    stats.model_calls = 3
    stats.tool_calls = 2
    stats.tool_names = ["get_weather", "search_web"]
    stats.total_tokens = 1500
    time.sleep(0.1)  # 模拟执行时间
    stats.end()

    print_success(f"✓ 执行时间: {stats.duration():.2f}s")
    print_info(stats.summary())

    # 测试 LoggingMiddleware
    print_info("\n2. 测试 LoggingMiddleware")
    middleware = LoggingMiddleware(verbose=True)
    print_success(f"✓ LoggingMiddleware 已创建")

    # 模拟 hooks 调用
    print_info("\n3. 模拟 hooks 调用")
    mock_state = {"messages": [{"role": "user", "content": "测试"}]}
    mock_runtime = None

    middleware.before_agent(mock_state, mock_runtime)
    middleware.before_model(mock_state, mock_runtime)
    middleware.after_model(mock_state, mock_runtime)
    middleware.after_agent(mock_state, mock_runtime)

    print_success("\n✓ Logging Middleware 测试完成")