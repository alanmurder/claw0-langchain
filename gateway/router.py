"""
Gateway Router
==============

消息路由器：
- 接收来自 Channel 的消息
- 根据绑定表路由到正确的 Agent
- 管理 Thread 和 Lane

实现 claw0 s05 的 Gateway 路由逻辑
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from typing import Any, Optional

from channels.base import InboundMessage, OutboundMessage
from gateway.binding_table import BindingTable, BindingEntry
from gateway.agent_manager import AgentManager
from concurrency.lane_manager import LaneManager
from config import print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# Gateway 类
# ---------------------------------------------------------------------------


class Gateway:
    """消息路由 Gateway

    功能:
    - 接收 Channel 消息
    - 查询绑定表确定 Agent 和 Thread
    - 分发到 Lane 执行
    - 返回响应

    Args:
        binding_table: 绑定表
        agent_manager: Agent 管理器
        lane_manager: Lane 管理器
    """

    def __init__(
        self,
        binding_table: BindingTable,
        agent_manager: AgentManager,
        lane_manager: LaneManager = None,
    ):
        self.binding_table = binding_table
        self.agent_manager = agent_manager
        self.lane_manager = lane_manager or LaneManager()
        self._running = False

    # --- Binding Operations ---
    def bind(
        self,
        channel: str,
        peer_id: str,
        agent: Any,
        thread_id: str,
        lane_id: str = None,
        agent_id: str = None,
    ) -> BindingEntry:
        """创建绑定

        Args:
            channel: 渠道名称
            peer_id: Peer ID
            agent: Agent 实例
            thread_id: Thread ID
            lane_id: Lane ID（可选）
            agent_id: Agent ID（可选）

        Returns:
            BindingEntry
        """
        # 自动生成 agent_id
        if not agent_id:
            agent_id = f"agent-{channel}-{peer_id}"

        # 注册 Agent（如果未注册）
        if not self.agent_manager.get(agent_id):
            self.agent_manager.register(agent_id, agent)

        # 创建 Lane（如果需要）
        if lane_id and self.lane_manager:
            self.lane_manager.create_lane(lane_id)

        # 创建绑定
        entry = self.binding_table.bind(
            channel=channel,
            peer_id=peer_id,
            agent_id=agent_id,
            thread_id=thread_id,
            lane_id=lane_id,
        )

        print_success(f"Gateway: 绑定 ({channel}, {peer_id}) → {agent_id}, thread={thread_id}")

        return entry

    def unbind(self, channel: str, peer_id: str) -> Optional[BindingEntry]:
        """解除绑定

        Args:
            channel: 渠道名称
            peer_id: Peer ID

        Returns:
            被移除的 BindingEntry
        """
        return self.binding_table.unbind(channel, peer_id)

    def lookup(self, channel: str, peer_id: str) -> Optional[BindingEntry]:
        """查询绑定

        Args:
            channel: 渠道名称
            peer_id: Peer ID

        Returns:
            BindingEntry 或 None
        """
        return self.binding_table.lookup(channel, peer_id)

    # --- Message Routing ---
    async def route(self, message: InboundMessage) -> OutboundMessage:
        """路由消息

        流程:
        1. 查询绑定表获取 agent_id, thread_id, lane_id
        2. 获取 Agent 实例
        3. 构建配置（thread_id）
        4. 调用 Agent
        5. 返回响应

        Args:
            message: 入站消息

        Returns:
            OutboundMessage
        """
        channel = message.channel
        peer_id = message.peer_id

        # 查询绑定
        entry = self.binding_table.lookup(channel, peer_id)

        if not entry:
            # 无绑定，返回错误
            return OutboundMessage(
                channel=channel,
                peer_id=peer_id,
                content="错误：未找到绑定。请先初始化会话。",
            )

        # 获取 Agent
        agent = self.agent_manager.get(entry.agent_id)

        if not agent:
            return OutboundMessage(
                channel=channel,
                peer_id=peer_id,
                content="错误：Agent 未注册。",
            )

        # 构建配置
        config = {"configurable": {"thread_id": entry.thread_id}}

        # 构建输入状态
        input_state = {
            "messages": [{"role": "user", "content": message.content}],
            "channel": channel,
            "peer_id": peer_id,
            "lane_id": entry.lane_id,
        }

        # 调用 Agent
        try:
            result = await agent.invoke(input_state, config=config)

            # 记录调用
            self.agent_manager.record_invoke(entry.agent_id)

            # 更新活跃时间
            self.binding_table.touch(channel, peer_id)

            # 提取响应内容
            last_message = result.get("messages", [])[-1]
            response_content = last_message.get("content", str(last_message))

            return OutboundMessage(
                channel=channel,
                peer_id=peer_id,
                content=response_content,
            )

        except Exception as e:
            print_warning(f"Gateway: Agent 调用失败: {e}")
            return OutboundMessage(
                channel=channel,
                peer_id=peer_id,
                content=f"错误：{str(e)}",
            )

    async def route_to_lane(self, message: InboundMessage) -> OutboundMessage:
        """通过 Lane 路由消息

        使用 LaneManager 进行并发控制

        Args:
            message: 入站消息

        Returns:
            OutboundMessage
        """
        entry = self.binding_table.lookup(message.channel, message.peer_id)

        if not entry or not self.lane_manager:
            return await self.route(message)

        # 获取 Lane
        lane = self.lane_manager.get_lane(entry.lane_id)

        if not lane:
            return await self.route(message)

        # 创建 Command 并入队
        # 这里简化处理，直接调用 route
        # 实际实现中可以使用 LaneQueue 进行排队
        return await self.route(message)

    # --- Run Loop ---
    async def run(self, channels: list) -> None:
        """运行 Gateway 主循环

        Args:
            channels: Channel 列表
        """
        self._running = True
        print_info("Gateway 主循环启动...")

        # 启动所有 Channel
        for channel in channels:
            await channel.start()

        # 并发接收消息
        async def receive_from_channel(channel):
            while self._running:
                try:
                    message = await channel.receive()
                    response = await self.route(message)
                    await channel.send(response)
                except Exception as e:
                    print_warning(f"Gateway: Channel {channel.channel_name} 错误: {e}")

        # 为每个 Channel 创建接收任务
        tasks = [receive_from_channel(ch) for ch in channels]

        # 等待所有任务（或直到 stop）
        try:
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            pass
        finally:
            # 关闭所有 Channel
            for channel in channels:
                await channel.close()

    async def stop(self) -> None:
        """停止 Gateway"""
        self._running = False
        print_info("Gateway 已停止")


# ---------------------------------------------------------------------------
# 创建默认 Gateway
# ---------------------------------------------------------------------------


def create_gateway() -> Gateway:
    """创建默认 Gateway

    Returns:
        Gateway
    """
    binding_table = BindingTable()
    agent_manager = AgentManager()
    lane_manager = LaneManager()

    return Gateway(binding_table, agent_manager, lane_manager)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success
    from concurrency.lane_manager import LaneManager

    print_info("测试 Gateway Router...")

    # 创建组件
    print_info("\n1. 创建 Gateway 组件")
    binding_table = BindingTable()
    agent_manager = AgentManager()
    lane_manager = LaneManager()
    gateway = Gateway(binding_table, agent_manager, lane_manager)
    print_success(f"✓ Gateway 已创建")

    # 创建模拟 Agent
    print_info("\n2. 创建模拟 Agent")
    class MockAgent:
        async def invoke(self, state, config=None):
            return {"messages": [{"content": "收到：" + state["messages"][0]["content"]}]}

    agent = MockAgent()

    # 测试绑定
    print_info("\n3. 测试绑定")
    entry = gateway.bind("cli", "user-001", agent, "thread-001")
    print_success(f"✓ 绑定成功: {entry.agent_id}")

    # 测试路由
    print_info("\n4. 测试路由")
    async def test_route():
        message = InboundMessage(channel="cli", peer_id="user-001", content="你好")
        response = await gateway.route(message)
        print_success(f"✓ 响应: {response.content}")

    asyncio.run(test_route())

    # 测试查询
    print_info("\n5. 测试查询")
    found = gateway.lookup("cli", "user-001")
    print_success(f"✓ 查询到: thread={found.thread_id}")

    print_success("\n✓ Gateway Router 测试完成")