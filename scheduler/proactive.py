"""
Proactive Runner
================

实现 claw0 s07 的主动行为：
- 检查是否有需要主动执行的任务
- 根据条件触发 Agent
- 支持 workspace 配置

Proactive: Agent 主动发起的行为（非用户触发）
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

from config import WORKSPACE_DIR, print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# Proactive Runner
# ---------------------------------------------------------------------------


class ProactiveRunner:
    """主动行为执行器

    功能:
    - 加载 HEARTBEAT.md 中的主动行为配置
    - 根据条件触发 Agent
    - 支持一次性任务和周期任务

    Args:
        agent: Agent 实例
        gateway: Gateway 实例
        config_path: 配置路径
    """

    def __init__(
        self,
        agent: Any = None,
        gateway: Any = None,
        config_path: Path = None,
    ):
        self.agent = agent
        self.gateway = gateway
        self.config_path = config_path or WORKSPACE_DIR / "HEARTBEAT.md"

        self.running = False
        self._task: Optional[asyncio.Task] = None

    # --- Config Loading ---
    def load_config(self) -> dict:
        """加载主动行为配置

        Returns:
            配置字典
        """
        if not self.config_path.exists():
            return {"enabled": False, "actions": []}

        content = self.config_path.read_text(encoding="utf-8")

        # 解析主动行为
        actions = self._parse_actions(content)

        return {
            "enabled": True,
            "content": content,
            "actions": actions,
        }

    def _parse_actions(self, content: str) -> list[dict]:
        """解析主动行为

        格式:
        - [condition] action

        Args:
            content: Markdown 内容

        Returns:
            行为列表
        """
        actions = []

        for line in content.split("\n"):
            line = line.strip()

            # 检测行为定义（- 开头）
            if line.startswith("- "):
                action_desc = line[2:].strip()

                # 检测条件
                if "[" in action_desc and "]" in action_desc:
                    # 提取条件
                    start = action_desc.index("[")
                    end = action_desc.index("]")
                    condition = action_desc[start + 1:end]
                    action = action_desc[end + 1:].strip()

                    actions.append({
                        "condition": condition,
                        "action": action,
                        "enabled": True,
                    })
                else:
                    actions.append({
                        "condition": None,
                        "action": action_desc,
                        "enabled": True,
                    })

        return actions

    # --- Execution ---
    async def check_and_execute(self) -> list[dict]:
        """检查并执行符合条件的主动行为

        Returns:
            执行结果列表
        """
        config = self.load_config()

        if not config.get("enabled"):
            return []

        actions = config.get("actions", [])
        results = []

        for action in actions:
            if not action.get("enabled"):
                continue

            condition = action.get("condition")
            action_desc = action.get("action")

            # 检查条件
            should_execute = await self._check_condition(condition)

            if should_execute:
                result = await self._execute_action(action_desc)
                results.append({
                    "action": action_desc,
                    "result": result,
                })

        return results

    async def _check_condition(self, condition: str) -> bool:
        """检查条件是否满足

        简化实现：基于时间检查

        Args:
            condition: 条件字符串

        Returns:
            是否满足
        """
        if not condition:
            return True

        # 简化：检查时间条件
        # 例如: "time >= 18:00" 或 "weekday == monday"
        now = datetime.now()
        condition_lower = condition.lower()

        # 时间检查
        if "time" in condition_lower:
            # 简化：总是返回 True
            return True

        # 星期检查
        if "weekday" in condition_lower:
            weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
            today = weekdays[now.weekday()]
            return today in condition_lower

        # 默认返回 True
        return True

    async def _execute_action(self, action: str) -> str:
        """执行主动行为

        Args:
            action: 行为描述

        Returns:
            执行结果
        """
        print_info(f"\n[Proactive] 执行: {action}")

        if self.agent:
            try:
                result = await self.agent.invoke({
                    "messages": [{"role": "system", "content": f"主动行为: {action}"}]
                })
                print_success(f"  ✓ 执行成功")
                return "success"
            except Exception as e:
                print_warning(f"  ✗ 执行失败: {e}")
                return f"error: {e}"

        return "no_agent"

    # --- Control ---
    async def run_once(self) -> list[dict]:
        """执行一次检查

        Returns:
            执行结果
        """
        return await self.check_and_execute()

    async def run_periodically(self, interval: int = 300) -> None:
        """周期性运行

        Args:
            interval: 检查间隔（秒）
        """
        self.running = True

        while self.running:
            try:
                await self.check_and_execute()
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print_warning(f"ProactiveRunner: 错误 {e}")
                await asyncio.sleep(60)

    def start(self, interval: int = 300) -> None:
        """启动周期性检查

        Args:
            interval: 检查间隔
        """
        if self.running:
            return

        self._task = asyncio.create_task(self.run_periodically(interval))
        print_success(f"✓ ProactiveRunner 已启动 (interval={interval}s)")

    async def stop(self) -> None:
        """停止"""
        self.running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        print_info("ProactiveRunner 已停止")


# ---------------------------------------------------------------------------
# 创建默认 Proactive Runner
# ---------------------------------------------------------------------------


def create_proactive_runner(agent, gateway=None) -> ProactiveRunner:
    """创建 Proactive Runner

    Args:
        agent: Agent 实例
        gateway: Gateway 实例

    Returns:
        ProactiveRunner
    """
    return ProactiveRunner(agent, gateway)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Proactive Runner...")

    # 创建 Runner
    runner = ProactiveRunner()
    print_success(f"✓ ProactiveRunner 已创建")

    # 测试配置加载
    print_info("\n1. 测试配置加载")
    config = runner.load_config()
    print_success(f"✓ 配置已加载: enabled={config.get('enabled')}")
    print_info(f"  actions: {len(config.get('actions', []))}")

    # 测试行为解析
    print_info("\n2. 测试行为解析")
    for action in config.get("actions", []):
        print_info(f"  - condition={action.get('condition')}, action={action.get('action')}")

    print_success("\n✓ Proactive Runner 测试完成")