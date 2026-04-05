"""
Agent Manager
=============

Agent 实例管理器：
- 创建和管理多个 Agent 实例
- 支持 Agent 池化
- 提供 Agent 查询接口

实现 claw0 s05 的 AgentManager
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from typing import Any, Optional, Callable
from dataclasses import dataclass
from datetime import datetime

from config import print_info, print_success


# ---------------------------------------------------------------------------
# Agent Info 定义
# ---------------------------------------------------------------------------


@dataclass
class AgentInfo:
    """Agent 实例信息

    记录 Agent 的元数据
    """
    agent_id: str
    agent: Any  # Compiled Agent
    model_name: str
    tools_count: int
    middleware_count: int
    created_at: str = None
    invoke_count: int = 0

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


# ---------------------------------------------------------------------------
# Agent Manager
# ---------------------------------------------------------------------------


class AgentManager:
    """Agent 实例管理器

    功能:
    - 注册和管理 Agent 实例
    - 支持按 ID 查询
    - 支持 Agent 池化（多个实例共享）

    Attributes:
        agents: Agent 字典 {agent_id: AgentInfo}
        default_agent_id: 默认 Agent ID
    """

    def __init__(self):
        self.agents: dict[str, AgentInfo] = {}
        self.default_agent_id: Optional[str] = None

    # --- Registration ---
    def register(
        self,
        agent_id: str,
        agent: Any,
        model_name: str = "unknown",
        tools_count: int = 0,
        middleware_count: int = 0,
        set_default: bool = False,
    ) -> AgentInfo:
        """注册 Agent

        Args:
            agent_id: Agent ID
            agent: Compiled Agent 实例
            model_name: 模型名称
            tools_count: 工具数量
            middleware_count: 中间件数量
            set_default: 是否设为默认

        Returns:
            AgentInfo
        """
        info = AgentInfo(
            agent_id=agent_id,
            agent=agent,
            model_name=model_name,
            tools_count=tools_count,
            middleware_count=middleware_count,
        )

        self.agents[agent_id] = info

        if set_default or not self.default_agent_id:
            self.default_agent_id = agent_id

        print_success(f"✓ Agent 已注册: {agent_id}")

        return info

    def unregister(self, agent_id: str) -> Optional[AgentInfo]:
        """注销 Agent

        Args:
            agent_id: Agent ID

        Returns:
            被移除的 AgentInfo 或 None
        """
        info = self.agents.pop(agent_id, None)

        if info and self.default_agent_id == agent_id:
            # 如果移除的是默认 Agent，更新默认值
            self.default_agent_id = next(iter(self.agents), None)

        return info

    # --- Query ---
    def get(self, agent_id: str = None) -> Optional[Any]:
        """获取 Agent 实例

        Args:
            agent_id: Agent ID（可选，默认返回默认 Agent）

        Returns:
            Agent 实例或 None
        """
        agent_id = agent_id or self.default_agent_id

        if not agent_id:
            return None

        info = self.agents.get(agent_id)
        return info.agent if info else None

    def get_info(self, agent_id: str = None) -> Optional[AgentInfo]:
        """获取 Agent 信息

        Args:
            agent_id: Agent ID

        Returns:
            AgentInfo 或 None
        """
        agent_id = agent_id or self.default_agent_id
        return self.agents.get(agent_id)

    def get_default(self) -> Optional[Any]:
        """获取默认 Agent

        Returns:
            默认 Agent 实例或 None
        """
        if not self.default_agent_id:
            return None

        return self.get(self.default_agent_id)

    # --- Stats ---
    def count(self) -> int:
        """统计 Agent 数量"""
        return len(self.agents)

    def list_all(self) -> list[AgentInfo]:
        """列出所有 Agent"""
        return list(self.agents.values())

    def list_ids(self) -> list[str]:
        """列出所有 Agent ID"""
        return list(self.agents.keys())

    # --- Invocation Tracking ---
    def record_invoke(self, agent_id: str = None) -> None:
        """记录 Agent 调用

        Args:
            agent_id: Agent ID
        """
        info = self.get_info(agent_id)
        if info:
            info.invoke_count += 1

    def get_invoke_count(self, agent_id: str = None) -> int:
        """获取调用次数

        Args:
            agent_id: Agent ID

        Returns:
            调用次数
        """
        info = self.get_info(agent_id)
        return info.invoke_count if info else 0

    # --- Batch Operations ---
    def invoke_all(self, input_state: dict, config: dict = None) -> dict[str, Any]:
        """调用所有 Agent（用于测试）

        Args:
            input_state: 输入状态
            config: 配置

        Returns:
            {agent_id: result} 字典
        """
        results = {}

        for agent_id, info in self.agents.items():
            try:
                result = info.agent.invoke(input_state, config=config)
                results[agent_id] = result
                self.record_invoke(agent_id)
            except Exception as e:
                results[agent_id] = {"error": str(e)}

        return results


# ---------------------------------------------------------------------------
# 创建默认 Agent Manager
# ---------------------------------------------------------------------------


def create_agent_manager() -> AgentManager:
    """创建 Agent Manager

    Returns:
        AgentManager
    """
    return AgentManager()


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Agent Manager...")

    # 创建管理器
    manager = AgentManager()
    print_success(f"✓ AgentManager 已创建")

    # 创建模拟 Agent
    class MockAgent:
        def invoke(self, state, config=None):
            return {"messages": [{"content": "mock response"}]}

    # 测试注册
    print_info("\n1. 测试注册 Agent")
    agent1 = MockAgent()
    manager.register("agent-001", agent1, "gpt-4.1", tools_count=5, middleware_count=3, set_default=True)

    agent2 = MockAgent()
    manager.register("agent-002", agent2, "claude-sonnet", tools_count=3)

    print_success(f"✓ 注册了 {manager.count()} 个 Agent")

    # 测试查询
    print_info("\n2. 测试查询")
    default = manager.get_default()
    print_success(f"✓ 默认 Agent: {manager.default_agent_id}")

    found = manager.get("agent-002")
    print_success(f"✓ 查询到 agent-002: {found is not None}")

    # 测试调用
    print_info("\n3. 测试调用记录")
    manager.record_invoke("agent-001")
    manager.record_invoke("agent-001")
    count = manager.get_invoke_count("agent-001")
    print_success(f"✓ agent-001 调用次数: {count}")

    # 测试列表
    print_info("\n4. 测试列表")
    all_agents = manager.list_all()
    print_success(f"✓ 所有 Agent:")
    for info in all_agents:
        print_info(f"  - {info.agent_id}: model={info.model_name}, tools={info.tools_count}")

    print_success("\n✓ Agent Manager 测试完成")