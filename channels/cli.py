"""
CLI Channel
===========

命令行 Channel 实现：
- 从 stdin 接收用户输入
- 输出到 stdout
- 简单的交互式界面

用于演示和本地测试
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from typing import Optional

from channels.base import ChannelBase, InboundMessage, OutboundMessage
from config import print_info, print_assistant, CYAN, RESET


# ---------------------------------------------------------------------------
# CLI Channel 实现
# ---------------------------------------------------------------------------


class CLIChannel(ChannelBase):
    """CLI Channel 实现

    功能:
    - 从标准输入读取用户消息
    - 输出到标准输出
    - 支持异步接收

    Args:
        channel_name: 渠道名称（默认 "cli"）
        prompt_prefix: 输入提示前缀
    """

    def __init__(
        self,
        channel_name: str = "cli",
        prompt_prefix: str = "User: ",
    ):
        super().__init__(channel_name)
        self.prompt_prefix = prompt_prefix

    # --- Abstract Methods Implementation ---
    async def receive(self) -> InboundMessage:
        """接收用户输入

        使用 asyncio 从 stdin 读取（非阻塞）

        Returns:
            InboundMessage
        """
        # 非阻塞输入
        loop = asyncio.get_event_loop()

        print(f"{CYAN}{self.prompt_prefix}{RESET}", end="", flush=True)

        # 使用 run_in_executor 实现 async input
        line = await loop.run_in_executor(None, input)

        return InboundMessage(
            channel=self.channel_name,
            peer_id="cli-user",  # CLI 只有一个用户
            content=line.strip(),
        )

    async def send(self, message: OutboundMessage) -> bool:
        """发送消息到 stdout

        Args:
            message: OutboundMessage

        Returns:
            True（总是成功）
        """
        # 使用 print_assistant 格式化输出
        print_assistant(message.content)
        return True

    async def close(self) -> None:
        """关闭 CLI Channel"""
        print_info("CLI Channel 已关闭")

    # --- Additional Methods ---
    async def interactive_loop(self, handler: callable) -> None:
        """交互式循环

        Args:
            handler: 消息处理函数 (InboundMessage -> OutboundMessage)
        """
        print_info("开始 CLI 交互模式...")
        print_info("输入 'quit' 或 'exit' 退出")

        await self.start()

        while self._running:
            try:
                # 接收消息
                inbound = await self.receive()

                # 检查退出命令
                if inbound.content.lower() in ["quit", "exit", "q"]:
                    print_info("退出交互模式")
                    break

                # 处理消息
                outbound = await handler(inbound)

                # 发送响应
                if outbound:
                    await self.send(outbound)

            except EOFError:
                # 用户 Ctrl+D
                break
            except KeyboardInterrupt:
                # 用户 Ctrl+C
                print_info("\n中断，退出交互模式")
                break

        await self.stop()


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------


def create_cli_channel() -> CLIChannel:
    """创建 CLI Channel

    Returns:
        CLIChannel
    """
    return CLIChannel()


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 CLI Channel...")

    # 测试 Channel 创建
    print_info("\n1. 测试 CLI Channel 创建")
    channel = CLIChannel()
    print_success(f"✓ CLIChannel 已创建")
    print_info(f"  - channel_name: {channel.channel_name}")
    print_info(f"  - prompt_prefix: {channel.prompt_prefix}")

    # 测试消息规范化
    print_info("\n2. 测试消息规范化")
    outbound = channel.normalize_outbound("测试响应", "cli-user")
    print_success(f"✓ OutboundMessage 已创建")
    print_info(f"  - content: {outbound.content}")

    # 测试交互循环（不实际运行）
    print_info("\n3. 测试交互循环（模拟）")
    print_info("交互循环需要实际运行，这里跳过")

    print_success("\n✓ CLI Channel 测试完成")