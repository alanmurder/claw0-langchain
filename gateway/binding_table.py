"""
Binding Table
=============

实现 claw0 s05 的 5层绑定表：
- Channel → Lane → Agent → Thread → Profile

管理:
- (channel, peer_id) → agent_id, thread_id, lane_id
- 支持动态绑定和解绑
- 支持查询和遍历
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


# ---------------------------------------------------------------------------
# Binding Entry 定义
# ---------------------------------------------------------------------------


@dataclass
class BindingEntry:
    """绑定条目

    记录一个绑定关系：
    - channel + peer_id → agent_id + thread_id + lane_id
    """
    channel: str
    peer_id: str
    agent_id: str
    thread_id: str
    lane_id: str
    profile_id: Optional[str] = None
    created_at: str = None
    last_active: str = None

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.last_active:
            self.last_active = self.created_at

    @property
    def key(self) -> tuple:
        """绑定键"""
        return (self.channel, self.peer_id)


# ---------------------------------------------------------------------------
# Binding Table
# ---------------------------------------------------------------------------


class BindingTable:
    """5层绑定表

    层级结构:
    1. Channel: 渠道层（cli, telegram, feishu）
    2. Lane: 并发层（lane-0, lane-1, ...）
    3. Agent: Agent 实例层
    4. Thread: 会话层
    5. Profile: API Profile 层（可选）

    功能:
    - 绑定 channel + peer_id 到 agent 和 thread
    - 支持按 lane 分配
    - 支持查询和遍历

    Attributes:
        bindings: 绑定字典 {(channel, peer_id): BindingEntry}
    """

    def __init__(self):
        self.bindings: dict[tuple, BindingEntry] = {}
        self._lane_counter = 0

    # --- Binding Operations ---
    def bind(
        self,
        channel: str,
        peer_id: str,
        agent_id: str,
        thread_id: str,
        lane_id: str = None,
        profile_id: str = None,
    ) -> BindingEntry:
        """创建绑定

        Args:
            channel: 渠道名称
            peer_id: Peer ID
            agent_id: Agent ID
            thread_id: Thread ID
            lane_id: Lane ID（可选，自动分配）
            profile_id: Profile ID（可选）

        Returns:
            BindingEntry
        """
        # 自动分配 lane_id
        if not lane_id:
            lane_id = f"lane-{self._lane_counter % 10}"
            self._lane_counter += 1

        entry = BindingEntry(
            channel=channel,
            peer_id=peer_id,
            agent_id=agent_id,
            thread_id=thread_id,
            lane_id=lane_id,
            profile_id=profile_id,
        )

        self.bindings[entry.key] = entry
        return entry

    def unbind(self, channel: str, peer_id: str) -> Optional[BindingEntry]:
        """解除绑定

        Args:
            channel: 渠道名称
            peer_id: Peer ID

        Returns:
            被移除的 BindingEntry 或 None
        """
        key = (channel, peer_id)
        return self.bindings.pop(key, None)

    def lookup(self, channel: str, peer_id: str) -> Optional[BindingEntry]:
        """查询绑定

        Args:
            channel: 渠道名称
            peer_id: Peer ID

        Returns:
            BindingEntry 或 None
        """
        return self.bindings.get((channel, peer_id))

    # --- Update Operations ---
    def update_thread_id(self, channel: str, peer_id: str, thread_id: str) -> None:
        """更新 Thread ID

        Args:
            channel: 渠道名称
            peer_id: Peer ID
            thread_id: 新的 Thread ID
        """
        entry = self.lookup(channel, peer_id)
        if entry:
            entry.thread_id = thread_id
            entry.last_active = datetime.now().isoformat()

    def update_lane_id(self, channel: str, peer_id: str, lane_id: str) -> None:
        """更新 Lane ID

        Args:
            channel: 渠道名称
            peer_id: Peer ID
            lane_id: 新的 Lane ID
        """
        entry = self.lookup(channel, peer_id)
        if entry:
            entry.lane_id = lane_id
            entry.last_active = datetime.now().isoformat()

    def touch(self, channel: str, peer_id: str) -> None:
        """更新活跃时间

        Args:
            channel: 渠道名称
            peer_id: Peer ID
        """
        entry = self.lookup(channel, peer_id)
        if entry:
            entry.last_active = datetime.now().isoformat()

    # --- Query Operations ---
    def list_by_channel(self, channel: str) -> list[BindingEntry]:
        """按渠道列出绑定

        Args:
            channel: 渠道名称

        Returns:
            BindingEntry 列表
        """
        return [e for e in self.bindings.values() if e.channel == channel]

    def list_by_lane(self, lane_id: str) -> list[BindingEntry]:
        """按 Lane 列出绑定

        Args:
            lane_id: Lane ID

        Returns:
            BindingEntry 列表
        """
        return [e for e in self.bindings.values() if e.lane_id == lane_id]

    def list_by_agent(self, agent_id: str) -> list[BindingEntry]:
        """按 Agent 列出绑定

        Args:
            agent_id: Agent ID

        Returns:
            BindingEntry 列表
        """
        return [e for e in self.bindings.values() if e.agent_id == agent_id]

    def list_all(self) -> list[BindingEntry]:
        """列出所有绑定

        Returns:
            BindingEntry 列表
        """
        return list(self.bindings.values())

    # --- Stats ---
    def count(self) -> int:
        """统计绑定数量"""
        return len(self.bindings)

    def count_by_channel(self, channel: str) -> int:
        """按渠道统计"""
        return len(self.list_by_channel(channel))

    def clear(self) -> None:
        """清空所有绑定"""
        self.bindings.clear()
        self._lane_counter = 0


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Binding Table...")

    # 创建绑定表
    table = BindingTable()
    print_success(f"✓ BindingTable 已创建")

    # 测试绑定
    print_info("\n1. 测试创建绑定")
    entry1 = table.bind("cli", "user-001", "agent-main", "thread-001")
    entry2 = table.bind("telegram", "user-002", "agent-main", "thread-002", lane_id="lane-1")
    entry3 = table.bind("feishu", "user-003", "agent-main", "thread-003")
    print_success(f"✓ 创建了 {table.count()} 个绑定")

    # 测试查询
    print_info("\n2. 测试查询")
    found = table.lookup("cli", "user-001")
    print_success(f"✓ 查询到: {found.thread_id}, lane={found.lane_id}")

    # 测试按渠道列出
    print_info("\n3. 测试按渠道列出")
    cli_bindings = table.list_by_channel("cli")
    print_success(f"✓ CLI 绑定数: {len(cli_bindings)}")

    # 测试按 Lane 列出
    print_info("\n4. 测试按 Lane 列出")
    lane0_bindings = table.list_by_lane("lane-0")
    print_success(f"✓ Lane-0 绑定数: {len(lane0_bindings)}")

    # 测试解绑
    print_info("\n5. 测试解绑")
    removed = table.unbind("cli", "user-001")
    print_success(f"✓ 解绑: {removed.key}")

    print_success("\n✓ Binding Table 测试完成")