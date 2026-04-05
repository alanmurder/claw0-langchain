"""
Middleware 层
=============

自定义中间件，实现 claw0 的核心特性：
- prompt_assembler: 8层系统提示组装
- resilience: 3层重试机制（Auth rotation → Overflow → Tool retry）
- context_guard: Context overflow 检测与压缩
- memory_manager: Memory Store 操作
- delivery: Delivery Queue + WAL
- logging: 日志与监控
"""

from .prompt_assembler import PromptAssemblerMiddleware
from .resilience import ResilienceMiddleware
from .context_guard import ContextGuardMiddleware
from .memory_manager import MemoryMiddleware
from .delivery import DeliveryMiddleware
from .logging import LoggingMiddleware

__all__ = [
    "PromptAssemblerMiddleware",
    "ResilienceMiddleware",
    "ContextGuardMiddleware",
    "MemoryMiddleware",
    "DeliveryMiddleware",
    "LoggingMiddleware",
]