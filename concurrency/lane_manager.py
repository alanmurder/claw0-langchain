"""
Lane Manager
============

实现 claw0 s10 的 Named Lane 管理：
- 每条 Lane 有独立的 FIFO 队列
- 支持多 Lane 并发
- Lane 分配和负载均衡

Named Lane: 用于并发控制的命名队列
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from typing import Optional
from concurrency.lane_queue import LaneQueue
from config import MAX_LANES, print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# Lane Manager
# ---------------------------------------------------------------------------


class LaneManager:
    """Named Lane 管理器

    功能:
    - 创建和管理多条 Lane
    - Lane 分配（轮询或负载均衡）
    - 支持队列操作

    Args:
        max_lanes: 最大 Lane 数量
    """

    def __init__(self, max_lanes: int = MAX_LANES):
        self.max_lanes = max_lanes
        self.lanes: dict[str, LaneQueue] = {}
        self._round_robin_index = 0

    # --- Lane Management ---
    def create_lane(self, lane_id: str) -> LaneQueue:
        """创建 Lane

        Args:
            lane_id: Lane ID

        Returns:
            LaneQueue
        """
        if lane_id in self.lanes:
            return self.lanes[lane_id]

        if len(self.lanes) >= self.max_lanes:
            print_warning(f"LaneManager: 达到最大 Lane 数量 {self.max_lanes}")
            # 返回现有 Lane
            return self.lanes.get(lane_id) or list(self.lanes.values())[0]

        lane = LaneQueue(lane_id)
        self.lanes[lane_id] = lane

        print_success(f"✓ Lane 创建: {lane_id}")
        return lane

    def get_lane(self, lane_id: str) -> Optional[LaneQueue]:
        """获取 Lane

        Args:
            lane_id: Lane ID

        Returns:
            LaneQueue 或 None
        """
        return self.lanes.get(lane_id)

    def get_or_create_lane(self, lane_id: str) -> LaneQueue:
        """获取或创建 Lane

        Args:
            lane_id: Lane ID

        Returns:
            LaneQueue
        """
        return self.create_lane(lane_id)

    def remove_lane(self, lane_id: str) -> bool:
        """移除 Lane

        Args:
            lane_id: Lane ID

        Returns:
            是否成功
        """
        if lane_id in self.lanes:
            del self.lanes[lane_id]
            return True
        return False

    # --- Lane Allocation ---
    def assign_lane(self) -> str:
        """分配 Lane（轮询）

        Returns:
            Lane ID
        """
        if not self.lanes:
            return self.create_lane("lane-0").lane_id

        lane_ids = list(self.lanes.keys())
        assigned = lane_ids[self._round_robin_index % len(lane_ids)]
        self._round_robin_index += 1

        return assigned

    def assign_least_loaded_lane(self) -> str:
        """分配最空闲的 Lane

        Returns:
            Lane ID
        """
        if not self.lanes:
            return self.create_lane("lane-0").lane_id

        # 找到队列最小的 Lane
        min_size = float("inf")
        min_lane_id = None

        for lane_id, lane in self.lanes.items():
            size = lane.queue_size()
            if size < min_size:
                min_size = size
                min_lane_id = lane_id

        return min_lane_id

    # --- Stats ---
    def count_lanes(self) -> int:
        """统计 Lane 数量"""
        return len(self.lanes)

    def get_all_lane_ids(self) -> list[str]:
        """获取所有 Lane ID"""
        return list(self.lanes.keys())

    def get_total_queue_size(self) -> int:
        """获取总队列大小"""
        return sum(lane.queue_size() for lane in self.lanes.values())

    def get_stats(self) -> dict:
        """获取统计信息

        Returns:
            统计字典
        """
        return {
            "total_lanes": len(self.lanes),
            "max_lanes": self.max_lanes,
            "total_queue_size": self.get_total_queue_size(),
            "lanes": {
                lane_id: {
                    "queue_size": lane.queue_size(),
                    "processing": lane.is_processing(),
                }
                for lane_id, lane in self.lanes.items()
            },
        }

    # --- Batch Operations ---
    def clear_all(self) -> None:
        """清空所有 Lane"""
        for lane in self.lanes.values():
            lane.clear()


# ---------------------------------------------------------------------------
# 创建默认 Lane Manager
# ---------------------------------------------------------------------------


def create_lane_manager(max_lanes: int = MAX_LANES) -> LaneManager:
    """创建 Lane Manager

    Args:
        max_lanes: 最大 Lane 数

    Returns:
        LaneManager
    """
    return LaneManager(max_lanes)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Lane Manager...")

    # 创建 Manager
    manager = LaneManager(max_lanes=5)
    print_success(f"✓ LaneManager 已创建")

    # 测试 Lane 创建
    print_info("\n1. 测试 Lane 创建")
    lane0 = manager.create_lane("lane-0")
    lane1 = manager.create_lane("lane-1")
    lane2 = manager.create_lane("lane-2")
    print_success(f"✓ 创建了 {manager.count_lanes()} 条 Lane")

    # 测试 Lane 获取
    print_info("\n2. 测试 Lane 获取")
    found = manager.get_lane("lane-0")
    print_success(f"✓ 找到 Lane: {found.lane_id}")

    # 测试 Lane 分配
    print_info("\n3. 测试 Lane 分配")
    assigned = manager.assign_lane()
    print_success(f"✓ 分配 Lane: {assigned}")

    # 测试统计
    print_info("\n4. 测试统计")
    stats = manager.get_stats()
    print_success(f"✓ 统计:")
    print_info(f"  - total_lanes: {stats['total_lanes']}")
    print_info(f"  - total_queue_size: {stats['total_queue_size']}")

    print_success("\n✓ Lane Manager 测试完成")