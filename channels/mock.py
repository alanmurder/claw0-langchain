"""
Mock Channels
=============

模拟 Telegram/Feishu Channel：
- 不依赖真实的 API
- 用于演示和测试
- 模拟消息收发流程

实现 claw0 s04 的 Mock Channel
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from typing import Optional, Callable
from datetime import datetime

from channels.base import ChannelBase, InboundMessage, OutboundMessage
from config import print_info, print_success


# ---------------------------------------------------------------------------
# Mock Telegram Channel
# ---------------------------------------------------------------------------


class MockTelegramChannel(ChannelBase):
    """模拟 Telegram Channel

    功能:
    - 模拟 Telegram Bot API
    - 支持消息队列（模拟异步接收）
    - 用于测试 Gateway 路由

    Args:
        channel_name: 渠道名称（默认 "telegram"）
        bot_token: 模拟 Bot Token
    """

    def __init__(
        self,
        channel_name: str = "telegram",
        bot_token: str = "mock-token",
    ):
        super().__init__(channel_name, {"bot_token": bot_token})
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._send_history: list[OutboundMessage] = []

    # --- Abstract Methods Implementation ---
    async def receive(self) -> InboundMessage:
        """从队列接收消息

        Returns:
            InboundMessage
        """
        message = await self._message_queue.get()
        return message

    async def send(self, message: OutboundMessage) -> bool:
        """模拟发送消息

        Args:
            message: OutboundMessage

        Returns:
            True（模拟总是成功）
        """
        # 记录发送历史
        self._send_history.append(message)

        print_info(f"[Mock Telegram] 发送消息到 {message.peer_id}: {message.content[:50]}...")
        return True

    async def close(self) -> None:
        """关闭 Channel"""
        print_info("Mock Telegram Channel 已关闭")

    # --- Mock Methods ---
    def push_message(self, peer_id: str, content: str) -> None:
        """推送模拟消息到队列

        用于测试时模拟用户发送消息

        Args:
            peer_id: Peer ID
            content: 消息内容
        """
        message = InboundMessage(
            channel=self.channel_name,
            peer_id=peer_id,
            content=content,
            timestamp=datetime.now().isoformat(),
        )

        # 将消息放入队列
        self._message_queue.put_nowait(message)
        print_success(f"[Mock Telegram] 收到消息 from {peer_id}: {content[:50]}...")

    def get_send_history(self) -> list[OutboundMessage]:
        """获取发送历史

        Returns:
            OutboundMessage 列表
        """
        return self._send_history

    def clear_history(self) -> None:
        """清空发送历史"""
        self._send_history.clear()


# ---------------------------------------------------------------------------
# Mock Feishu Channel
# ---------------------------------------------------------------------------


class MockFeishuChannel(ChannelBase):
    """模拟飞书 Channel

    功能:
    - 模拟飞书 Bot API
    - 支持消息队列
    - 支持富文本消息（Markdown）

    Args:
        channel_name: 渠道名称（默认 "feishu"）
        app_id: 模拟 App ID
        app_secret: 模拟 App Secret
    """

    def __init__(
        self,
        channel_name: str = "feishu",
        app_id: str = "mock-app-id",
        app_secret: str = "mock-app-secret",
    ):
        super().__init__(channel_name, {"app_id": app_id, "app_secret": app_secret})
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._send_history: list[OutboundMessage] = []

    # --- Abstract Methods Implementation ---
    async def receive(self) -> InboundMessage:
        """从队列接收消息

        Returns:
            InboundMessage
        """
        message = await self._message_queue.get()
        return message

    async def send(self, message: OutboundMessage) -> bool:
        """模拟发送消息

        Args:
            message: OutboundMessage

        Returns:
            True
        """
        self._send_history.append(message)

        # 飞书支持 Markdown
        msg_type = message.message_type
        print_info(f"[Mock Feishu] 发送 {msg_type} 消息到 {message.peer_id}: {message.content[:50]}...")
        return True

    async def close(self) -> None:
        """关闭 Channel"""
        print_info("Mock Feishu Channel 已关闭")

    # --- Mock Methods ---
    def push_message(self, peer_id: str, content: str, msg_type: str = "text") -> None:
        """推送模拟消息

        Args:
            peer_id: Peer ID
            content: 消息内容
            msg_type: 消息类型
        """
        message = InboundMessage(
            channel=self.channel_name,
            peer_id=peer_id,
            content=content,
            metadata={"msg_type": msg_type},
        )

        self._message_queue.put_nowait(message)
        print_success(f"[Mock Feishu] 收到 {msg_type} 消息 from {peer_id}")

    def get_send_history(self) -> list[OutboundMessage]:
        """获取发送历史"""
        return self._send_history

    def clear_history(self) -> None:
        """清空发送历史"""
        self._send_history.clear()


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------


def create_mock_telegram() -> MockTelegramChannel:
    """创建 Mock Telegram Channel

    Returns:
        MockTelegramChannel
    """
    return MockTelegramChannel()


def create_mock_feishu() -> MockFeishuChannel:
    """创建 Mock Feishu Channel

    Returns:
        MockFeishuChannel
    """
    return MockFeishuChannel()


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Mock Channels...")

    # 测试 Mock Telegram
    print_info("\n1. 测试 Mock Telegram Channel")
    telegram = MockTelegramChannel()
    print_success(f"✓ MockTelegramChannel 已创建")
    print_info(f"  - channel_name: {telegram.channel_name}")

    # 推送模拟消息
    print_info("\n2. 测试推送消息")
    telegram.push_message("user-001", "你好，这是测试消息")

    # 测试接收
    print_info("\n3. 测试接收消息")
    async def test_receive():
        msg = await telegram.receive()
        print_success(f"✓ 收到: {msg.content}")

    asyncio.run(test_receive())

    # 测试发送
    print_info("\n4. 测试发送消息")
    async def test_send():
        outbound = OutboundMessage("telegram", "user-001", "收到！")
        await telegram.send(outbound)

    asyncio.run(test_send())

    # 测试 Mock Feishu
    print_info("\n5. 测试 Mock Feishu Channel")
    feishu = MockFeishuChannel()
    print_success(f"✓ MockFeishuChannel 已创建")
    print_info(f"  - channel_name: {feishu.channel_name}")

    print_success("\n✓ Mock Channels 测试完成")