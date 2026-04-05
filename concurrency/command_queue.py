"""
Command Queue
=============

实现 claw0 s10 的 Command 队列：
- Command 封装（包含动作和参数）
- 支持优先级
- 支持延迟执行

Command: 封装的执行命令
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from typing import Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from concurrency.lane_queue import LaneQueue
from config import print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# Command Priority
# ---------------------------------------------------------------------------


class CommandPriority(int, Enum):
    """命令优先级"""
    LOW = 1
    NORMAL = 5
    HIGH = 10
    URGENT = 20


# ---------------------------------------------------------------------------
# Command 定义
# ---------------------------------------------------------------------------


@dataclass(order=True)
class Command:
    """命令封装

    Attributes:
        command_id: 命令 ID
        action: 动作名称
        args: 参数字典
        priority: 优先级
        created_at: 创建时间
        scheduled_at: 计划执行时间
        callback: 回调函数
        metadata: 其他元数据
    """
    # 用于排序（优先级高的在前）
    sort_priority: int = field(init=False, repr=False)

    command_id: str
    action: str
    args: dict = field(default_factory=dict)
    priority: CommandPriority = CommandPriority.NORMAL
    created_at: str = None
    scheduled_at: str = None
    callback: Optional[Callable] = None
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        # 设置排序优先级（负数，使得大的 priority 排在前面）
        self.sort_priority = -self.priority


# ---------------------------------------------------------------------------
# Command Queue
# ---------------------------------------------------------------------------


class CommandQueue:
    """Command 队列

    功能:
    - 入队 Command
    - 按优先级排序
    - 支持延迟执行
    - 支持回调

    Args:
        lane_queue: 底层 LaneQueue
    """

    def __init__(self, lane_queue: LaneQueue = None):
        self.lane_queue = lane_queue or LaneQueue("command-queue")
        self._pending_callbacks: dict[str, Callable] = {}

    # --- Enqueue ---
    async def enqueue_command(self, command: Command) -> bool:
        """入队命令

        Args:
            command: Command

        Returns:
            是否成功
        """
        # 保存回调
        if command.callback:
            self._pending_callbacks[command.command_id] = command.callback

        return await self.lane_queue.enqueue(command)

    def enqueue_command_sync(self, command: Command) -> bool:
        """同步入队命令

        Args:
            command: Command

        Returns:
            是否成功
        """
        if command.callback:
            self._pending_callbacks[command.command_id] = command.callback

        return self.lane_queue.enqueue_sync(command)

    # --- Dequeue ---
    async def dequeue_command(self) -> Optional[Command]:
        """出队命令

        Returns:
            Command 或 None
        """
        return await self.lane_queue.dequeue()

    def dequeue_command_sync(self) -> Optional[Command]:
        """同步出队命令

        Returns:
            Command 或 None
        """
        return self.lane_queue.dequeue_sync()

    # --- Execution ---
    async def execute_next(self, handler: Callable[[Command], Any]) -> Optional[Any]:
        """执行下一个命令

        Args:
            handler: 命令处理函数

        Returns:
            执行结果
        """
        command = await self.dequeue_command()

        if not command:
            return None

        # 检查延迟
        if command.scheduled_at:
            scheduled = datetime.fromisoformat(command.scheduled_at)
            now = datetime.now()

            if scheduled > now:
                # 还未到执行时间，重新入队
                await self.enqueue_command(command)
                return None

        # 执行
        try:
            result = await handler(command)

            # 调用回调
            if command.command_id in self._pending_callbacks:
                callback = self._pending_callbacks.pop(command.command_id)
                await callback(command, result)

            return result

        except Exception as e:
            print_warning(f"CommandQueue: 执行失败 {command.command_id}: {e}")
            return None

    # --- Query ---
    def queue_size(self) -> int:
        """队列大小"""
        return self.lane_queue.queue_size()

    def is_empty(self) -> bool:
        """是否为空"""
        return self.lane_queue.is_empty()

    def peek_command(self) -> Optional[Command]:
        """查看队首命令"""
        return self.lane_queue.peek()

    def get_commands(self) -> list[Command]:
        """获取所有命令

        Returns:
            Command 列表
        """
        return self.lane_queue.items()

    # --- Stats ---
    def get_stats(self) -> dict:
        """获取统计

        Returns:
            统计字典
        """
        commands = self.get_commands()

        return {
            "queue_size": len(commands),
            "pending_callbacks": len(self._pending_callbacks),
            "commands": [
                {
                    "command_id": cmd.command_id,
                    "action": cmd.action,
                    "priority": cmd.priority.name,
                }
                for cmd in commands
            ],
        }

    # --- Clear ---
    def clear(self) -> None:
        """清空队列"""
        self.lane_queue.clear()
        self._pending_callbacks.clear()


# ---------------------------------------------------------------------------
# Command Factory
# ---------------------------------------------------------------------------


def create_command(
    action: str,
    args: dict = None,
    priority: CommandPriority = CommandPriority.NORMAL,
    callback: Callable = None,
    scheduled_at: str = None,
) -> Command:
    """创建 Command

    Args:
        action: 动作名称
        args: 参数
        priority: 优先级
        callback: 回调
        scheduled_at: 计划时间

    Returns:
        Command
    """
    import uuid

    return Command(
        command_id=str(uuid.uuid4()),
        action=action,
        args=args or {},
        priority=priority,
        callback=callback,
        scheduled_at=scheduled_at,
    )


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Command Queue...")

    # 创建队列
    queue = CommandQueue()
    print_success(f"✓ CommandQueue 已创建")

    # 测试入队
    print_info("\n1. 测试入队命令")
    cmd1 = create_command("send_message", {"content": "Hello"}, CommandPriority.HIGH)
    cmd2 = create_command("check_status", {}, CommandPriority.NORMAL)
    cmd3 = create_command("urgent_task", {}, CommandPriority.URGENT)

    queue.enqueue_command_sync(cmd1)
    queue.enqueue_command_sync(cmd2)
    queue.enqueue_command_sync(cmd3)

    print_success(f"✓ 入队 3 个命令，队列大小: {queue.queue_size()}")

    # 测试出队
    print_info("\n2. 测试出队命令")
    dequeued = queue.dequeue_command_sync()
    print_success(f"✓ 出队: {dequeued.action}, priority={dequeued.priority.name}")

    # 测试统计
    print_info("\n3. 测试统计")
    stats = queue.get_stats()
    print_success(f"✓ 统计:")
    print_info(f"  - queue_size: {stats['queue_size']}")
    for cmd_info in stats["commands"]:
        print_info(f"    - {cmd_info['action']} (priority={cmd_info['priority']})")

    print_success("\n✓ Command Queue 测试完成")