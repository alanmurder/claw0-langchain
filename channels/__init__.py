"""
Channels 层
===========

多渠道适配层：
- base.py: Channel 抽象基类
- cli.py: CLI Channel 实现
- mock.py: 模拟 Telegram/Feishu Channel
"""

from .base import ChannelBase, InboundMessage, OutboundMessage
from .cli import CLIChannel
from .mock import MockTelegramChannel, MockFeishuChannel

__all__ = [
    "ChannelBase",
    "InboundMessage",
    "OutboundMessage",
    "CLIChannel",
    "MockTelegramChannel",
    "MockFeishuChannel",
]