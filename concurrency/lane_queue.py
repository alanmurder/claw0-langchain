"""
Lane Queue
==========

实现 claw0 s10 的 FIFO 队列：
- 每条 Lane 一个队列
- 支持入队、出队、清空
- 支持并发安全

FIFO: First In First Out
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from typing import Any, Optional
from collections import deque
from datetime import datetime

from config import QUEUE_TIMEOUT, print_info


# ---------------------------------------------------------------------------
# Lane Queue
# ---------------------------------------------------------------------------


class LaneQueue:
    """FIFO 队列实现

    功能:
    - 入队（enqueue）
    - 出队（dequeue）
    - 查看队首（peek）
    - 支持异步操作

    Args:
        lane_id: Lane ID
        max_size: 最大队列大小（0 表示无限制）
    """

    def __init__(self, lane_id: str, max_size: int = 0):
        self.lane_id = lane_id
        self.max_size = max_size

        self._queue: deque = deque()
        self._processing = False
        self._lock = asyncio.Lock()

    # --- Queue Operations ---
    async def enqueue(self, item: Any) -> bool:
        """入队

        Args:
            item: 队列项

        Returns:
            是否成功
        """
        async with self._lock:
            if self.max_size > 0 and len(self._queue) >= self.max_size:
                print_info(f"LaneQueue {self.lane_id}: 队列已满")
                return False

            self._queue.append(item)
            return True

    def enqueue_sync(self, item: Any) -> bool:
        """同步入队

        Args:
            item: 队列项

        Returns:
            是否成功
        """
        if self.max_size > 0 and len(self._queue) >= self.max_size:
            return False

        self._queue.append(item)
        return True

    async def dequeue(self, timeout: float = QUEUE_TIMEOUT) -> Optional[Any]:
        """出队（异步）

        Args:
            timeout: 超时时间（秒）

        Returns:
            队列项或 None
        """
        async with self._lock:
            if self._queue:
                return self._queue.popleft()
            return None

    def dequeue_sync(self) -> Optional[Any]:
        """同步出队

        Returns:
            队列项或 None
        """
        if self._queue:
            return self._queue.popleft()
        return None

    def peek(self) -> Optional[Any]:
        """查看队首

        Returns:
            队首项或 None
        """
        if self._queue:
            return self._queue[0]
        return None

    def clear(self) -> None:
        """清空队列"""
        self._queue.clear()

    # --- Query ---
    def queue_size(self) -> int:
        """获取队列大小"""
        return len(self._queue)

    def is_empty(self) -> bool:
        """队列是否为空"""
        return len(self._queue) == 0

    def is_full(self) -> bool:
        """队列是否已满"""
        if self.max_size == 0:
            return False
        return len(self._queue) >= self.max_size

    # --- Processing State ---
    def set_processing(self, processing: bool) -> None:
        """设置处理状态

        Args:
            processing: 是否正在处理
        """
        self._processing = processing

    def is_processing(self) -> bool:
        """是否正在处理"""
        return self._processing

    # --- Iteration ---
    def items(self) -> list:
        """获取所有项（不删除）

        Returns:
            项列表
        """
        return list(self._queue)

    def __len__(self) -> int:
        return len(self._queue)

    def __repr__(self) -> str:
        return f"LaneQueue(lane_id={self.lane_id}, size={len(self._queue)})"


# ---------------------------------------------------------------------------
# 创建默认 Lane Queue
# ---------------------------------------------------------------------------


def create_lane_queue(lane_id: str, max_size: int = 0) -> LaneQueue:
    """创建 Lane Queue

    Args:
        lane_id: Lane ID
        max_size: 最大大小

    Returns:
        LaneQueue
    """
    return LaneQueue(lane_id, max_size)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Lane Queue...")

    # 创建队列
    queue = LaneQueue("lane-0", max_size=10)
    print_success(f"✓ LaneQueue 已创建: {queue.lane_id}")

    # 测试入队
    print_info("\n1. 测试入队")
    queue.enqueue_sync("item-1")
    queue.enqueue_sync("item-2")
    queue.enqueue_sync("item-3")
    print_success(f"✓ 入队 3 个项，队列大小: {queue.queue_size()}")

    # 测试查看队首
    print_info("\n2. 测试查看队首")
    peeked = queue.peek()
    print_success(f"✓ 队首: {peeked}")

    # 测试出队
    print_info("\n3. 测试出队")
    item1 = queue.dequeue_sync()
    item2 = queue.dequeue_sync()
    print_success(f"✓ 出队: {item1}, {item2}")
    print_info(f"  剩余队列大小: {queue.queue_size()}")

    # 测试清空
    print_info("\n4. 测试清空")
    queue.clear()
    print_success(f"✓ 已清空，队列大小: {queue.queue_size()}")

    print_success("\n✓ Lane Queue 测试完成")