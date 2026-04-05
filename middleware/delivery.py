"""
Delivery Middleware
===================

实现 claw0 s08 的 Delivery Queue + WAL：
- Write-ahead logging（消息预写日志）
- 确保消息可靠投递
- 支持失败重试和 backoff

使用 wrap_tool_call 和自定义队列实现
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import time
import json
import uuid
from typing import Callable, Any
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

from langchain.agents.middleware import AgentMiddleware
from langchain.messages import ToolMessage
from config import DATA_DIR, QUEUE_TIMEOUT, print_warning, print_info, print_success


# ---------------------------------------------------------------------------
# Delivery 状态枚举
# ---------------------------------------------------------------------------


class DeliveryStatus(str, Enum):
    """消息投递状态"""
    pending = "pending"      # 待投递
    sending = "sending"      # 正在发送
    success = "success"      # 投递成功
    failed = "failed"        # 投递失败
    retrying = "retrying"    # 重试中


# ---------------------------------------------------------------------------
# Delivery Message 定义
# ---------------------------------------------------------------------------


@dataclass
class DeliveryMessage:
    """投递消息

    用于 WAL 和队列管理
    """
    id: str                      # 消息 ID
    channel: str                 # 渠道名称
    peer_id: str                 # Peer ID
    content: str                 # 消息内容
    status: DeliveryStatus       # 投递状态
    created_at: str              # 创建时间
    attempts: int = 0            # 尝试次数
    last_attempt: str = None     # 最后尝试时间
    error: str = None            # 错误信息

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


# ---------------------------------------------------------------------------
# Write-Ahead Log (WAL)
# ---------------------------------------------------------------------------


class WriteAheadLog:
    """Write-Ahead Log 实现

    功能:
    - 消息预写日志
    - 支持恢复和重放
    - JSONL 格式存储
    """

    def __init__(self, wal_path: Path = None):
        self.wal_path = wal_path or DATA_DIR / "delivery.wal.jsonl"
        self._pending: list[DeliveryMessage] = []

    def append(self, message: DeliveryMessage) -> None:
        """追加消息到 WAL"""
        line = json.dumps(asdict(message))
        self.wal_path.parent.mkdir(parents=True, exist_ok=True)

        with open(self.wal_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

        self._pending.append(message)
        print_info(f"WAL: 追加消息 {message.id}")

    def update_status(self, message_id: str, status: DeliveryStatus, error: str = None) -> None:
        """更新消息状态"""
        for msg in self._pending:
            if msg.id == message_id:
                msg.status = status
                msg.attempts += 1
                msg.last_attempt = datetime.now().isoformat()
                msg.error = error

                # 重新写入 WAL
                self._rewrite_wal()
                break

    def _rewrite_wal(self) -> None:
        """重写 WAL（状态更新时）"""
        lines = [json.dumps(asdict(msg)) for msg in self._pending]
        self.wal_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def load_pending(self) -> list[DeliveryMessage]:
        """加载待处理消息"""
        if not self.wal_path.exists():
            return []

        pending = []
        with open(self.wal_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    msg = DeliveryMessage(**data)
                    if msg.status in [DeliveryStatus.pending, DeliveryStatus.retrying]:
                        pending.append(msg)

        self._pending = pending
        return pending

    def clear_completed(self) -> None:
        """清除已完成的消息"""
        self._pending = [msg for msg in self._pending if msg.status != DeliveryStatus.success]
        self._rewrite_wal()


# ---------------------------------------------------------------------------
# Delivery Queue
# ---------------------------------------------------------------------------


class DeliveryQueue:
    """消息投递队列

    功能:
    - FIFO 队列管理
    - 失败重试 + Exponential Backoff
    - 超时处理
    """

    def __init__(self, wal: WriteAheadLog = None, max_retries: int = 3, base_delay: float = 1.0):
        self.wal = wal or WriteAheadLog()
        self.max_retries = max_retries
        self.base_delay = base_delay
        self._channel_senders: dict[str, Callable] = {}

    def register_channel(self, channel_name: str, sender: Callable) -> None:
        """注册渠道发送器"""
        self._channel_senders[channel_name] = sender

    def enqueue(self, channel: str, peer_id: str, content: str) -> DeliveryMessage:
        """入队消息"""
        message = DeliveryMessage(
            id=str(uuid.uuid4()),
            channel=channel,
            peer_id=peer_id,
            content=content,
            status=DeliveryStatus.pending,
            created_at=datetime.now().isoformat(),
        )

        self.wal.append(message)
        return message

    def process(self, message: DeliveryMessage) -> bool:
        """处理单条消息"""
        sender = self._channel_senders.get(message.channel)

        if not sender:
            print_warning(f"Delivery: 未注册渠道 '{message.channel}'")
            self.wal.update_status(message.id, DeliveryStatus.failed, f"未注册渠道")
            return False

        try:
            # 调用发送器
            sender(message.peer_id, message.content)
            self.wal.update_status(message.id, DeliveryStatus.success)
            print_success(f"Delivery: 投递成功 {message.id}")
            return True
        except Exception as e:
            # 失败处理
            self.wal.update_status(message.id, DeliveryStatus.failed, str(e))

            if message.attempts < self.max_retries:
                # 重试
                delay = self.base_delay * (2 ** message.attempts)
                print_warning(f"Delivery: 重试 {message.attempts}/{self.max_retries}，等待 {delay}s")
                time.sleep(delay)
                self.wal.update_status(message.id, DeliveryStatus.retrying)
                return False
            else:
                print_warning(f"Delivery: 达到最大重试次数")
                return False

    def process_all(self) -> dict[str, int]:
        """处理所有待投递消息"""
        pending = self.wal.load_pending()
        stats = {"success": 0, "failed": 0}

        for msg in pending:
            if self.process(msg):
                stats["success"] += 1
            else:
                stats["failed"] += 1

        self.wal.clear_completed()
        return stats


# ---------------------------------------------------------------------------
# Delivery Middleware
# ---------------------------------------------------------------------------


class DeliveryMiddleware(AgentMiddleware):
    """消息投递中间件

    功能:
    - 拦截工具调用结果
    - 对于发送消息的工具，确保可靠投递
    - 使用 WAL 记录所有投递

    Args:
        queue: DeliveryQueue 实例
        send_tools: 需要可靠投递的工具名称列表
    """

    def __init__(
        self,
        queue: DeliveryQueue = None,
        send_tools: list[str] = None,
    ):
        super().__init__()
        self.queue = queue or DeliveryQueue()
        self.send_tools = send_tools or ["send_message", "notify_user", "push_notification"]

    # --- Wrap Tool Call ---
    def wrap_tool_call(self, request, handler: Callable) -> Any:
        """拦截工具调用，确保投递可靠性"""
        tool_name = request.tool_call.get("name", "")

        if tool_name not in self.send_tools:
            # 不是发送工具，直接执行
            return handler(request)

        # 发送工具：通过队列投递
        args = request.tool_call.get("args", {})
        channel = args.get("channel", "default")
        peer_id = args.get("peer_id", "unknown")
        content = args.get("content", "")

        # 入队
        message = self.queue.enqueue(channel, peer_id, content)

        # 处理投递
        success = self.queue.process(message)

        # 返回结果给 Agent
        if success:
            return ToolMessage(
                content=f"消息已成功投递 (ID: {message.id})",
                tool_call_id=request.tool_call["id"],
            )
        else:
            return ToolMessage(
                content=f"消息投递失败，已记录到 WAL (ID: {message.id}, 原因: {message.error})",
                tool_call_id=request.tool_call["id"],
            )


# ---------------------------------------------------------------------------
# 创建默认 Delivery Middleware
# ---------------------------------------------------------------------------


def create_delivery_middleware() -> DeliveryMiddleware:
    """创建默认的 Delivery Middleware"""
    wal = WriteAheadLog()
    queue = DeliveryQueue(wal=wal)
    return DeliveryMiddleware(queue=queue)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Delivery Middleware...")

    # 测试 WAL
    print_info("\n1. 测试 Write-Ahead Log")
    wal = WriteAheadLog()
    msg1 = DeliveryMessage(
        id="msg-001",
        channel="telegram",
        peer_id="user-001",
        content="测试消息 1",
        status=DeliveryStatus.pending,
        created_at=datetime.now().isoformat(),
    )
    wal.append(msg1)
    print_success(f"✓ WAL 已写入: {wal.wal_path}")

    # 测试 Delivery Queue
    print_info("\n2. 测试 Delivery Queue")
    queue = DeliveryQueue(wal=wal)

    # 注册模拟发送器
    def mock_sender(peer_id, content):
        print_info(f"  发送 -> {peer_id}: {content}")

    queue.register_channel("telegram", mock_sender)
    print_success(f"✓ 已注册渠道: telegram")

    # 测试入队
    msg2 = queue.enqueue("telegram", "user-002", "测试消息 2")
    print_success(f"✓ 入队: {msg2.id}")

    # 测试投递
    print_info("\n3. 测试投递")
    stats = queue.process_all()
    print_success(f"✓ 投递结果: success={stats['success']}, failed={stats['failed']}")

    # 测试 Middleware
    print_info("\n4. 测试 DeliveryMiddleware")
    middleware = DeliveryMiddleware(queue=queue)
    print_success(f"✓ DeliveryMiddleware 已创建")
    print_info(f"  - send_tools: {middleware.send_tools}")

    print_success("\n✓ Delivery Middleware 测试完成")