"""
Channel Base
============

Channel 抽象基类：
- 定义 InboundMessage/OutboundMessage 结构
- 提供 receive/send 抽象方法
- 标准化 Channel 接口

实现 claw0 s04 的 Channel 抽象
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Any
from datetime import datetime


# ---------------------------------------------------------------------------
# Message 定义
# ---------------------------------------------------------------------------


@dataclass
class InboundMessage:
    """入站消息（从渠道接收）

    Attributes:
        channel: 渠道名称（如 "cli", "telegram", "feishu"）
        peer_id: Peer ID（用户标识）
        content: 消息内容
        timestamp: 接收时间
        metadata: 其他元数据
    """
    channel: str
    peer_id: str
    content: str
    timestamp: str = None
    metadata: dict = None

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
        if not self.metadata:
            self.metadata = {}


@dataclass
class OutboundMessage:
    """出站消息（发送到渠道）

    Attributes:
        channel: 渠道名称
        peer_id: Peer ID
        content: 消息内容
        message_type: 消息类型（"text", "markdown", "image" 等）
        metadata: 其他元数据
    """
    channel: str
    peer_id: str
    content: str
    message_type: str = "text"
    metadata: dict = None

    def __post_init__(self):
        if not self.metadata:
            self.metadata = {}


# ---------------------------------------------------------------------------
# Channel 抽象基类
# ---------------------------------------------------------------------------


class ChannelBase(ABC):
    """Channel 抽象基类

    所有 Channel 实现必须继承此类并实现：
    - receive(): 接收消息
    - send(): 发送消息
    - close(): 关闭连接

    Attributes:
        channel_name: 渠道名称
        config: Channel 配置
    """

    def __init__(self, channel_name: str, config: dict = None):
        self.channel_name = channel_name
        self.config = config or {}
        self._running = False

    # --- Abstract Methods ---
    @abstractmethod
    async def receive(self) -> InboundMessage:
        """接收消息

        Returns:
            InboundMessage 入站消息

        Note: 此方法通常会阻塞等待新消息
        """
        pass

    @abstractmethod
    async def send(self, message: OutboundMessage) -> bool:
        """发送消息

        Args:
            message: OutboundMessage 出站消息

        Returns:
            是否成功发送
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """关闭 Channel 连接"""
        pass

    # --- Optional Methods ---
    async def start(self) -> None:
        """启动 Channel"""
        self._running = True

    async def stop(self) -> None:
        """停止 Channel"""
        self._running = False
        await self.close()

    def is_running(self) -> bool:
        """检查 Channel 是否运行"""
        return self._running

    # --- Helper Methods ---
    def normalize_inbound(self, raw_message: Any) -> InboundMessage:
        """规范化入站消息

        子类可以覆盖此方法以处理特定渠道的消息格式

        Args:
            raw_message: 渠道原始消息

        Returns:
            InboundMessage
        """
        raise NotImplementedError("子类需要实现 normalize_inbound")

    def normalize_outbound(self, content: str, peer_id: str) -> OutboundMessage:
        """规范化出站消息

        Args:
            content: 消息内容
            peer_id: Peer ID

        Returns:
            OutboundMessage
        """
        return OutboundMessage(
            channel=self.channel_name,
            peer_id=peer_id,
            content=content,
        )


# ---------------------------------------------------------------------------
# Channel 工厂函数
# ---------------------------------------------------------------------------


def create_channel(channel_type: str, config: dict = None) -> ChannelBase:
    """创建 Channel 实例

    Args:
        channel_type: 渠道类型（"cli", "telegram", "feishu"）
        config: Channel 配置

    Returns:
        ChannelBase 实例
    """
    # 这里不直接实现，由子模块提供
    raise NotImplementedError(f"不支持的渠道类型: {channel_type}")


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Channel Base...")

    # 测试 InboundMessage
    print_info("\n1. 测试 InboundMessage")
    inbound = InboundMessage(
        channel="cli",
        peer_id="user-001",
        content="你好",
    )
    print_success(f"✓ InboundMessage: channel={inbound.channel}, peer={inbound.peer_id}")

    # 测试 OutboundMessage
    print_info("\n2. 测试 OutboundMessage")
    outbound = OutboundMessage(
        channel="cli",
        peer_id="user-001",
        content="收到！",
        message_type="text",
    )
    print_success(f"✓ OutboundMessage: type={outbound.message_type}")

    print_success("\n✓ Channel Base 测试完成")