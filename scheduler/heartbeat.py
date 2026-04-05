"""
Heartbeat Runner
================

实现 claw0 s07 的 Heartbeat：
- 定时触发 Agent 检查主动行为
- 读取 HEARTBEAT.md 配置
- 支持启动/停止

使用 asyncio.create_task 后台运行
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

from config import WORKSPACE_DIR, HEARTBEAT_INTERVAL, print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# Heartbeat Runner
# ---------------------------------------------------------------------------


class HeartbeatRunner:
    """Heartbeat 定时触发器

    功能:
    - 每隔固定时间触发 Agent
    - 检查是否有需要执行的主动行为
    - 支持 HEARTBEAT.md 配置

    Args:
        agent: Agent 实例
        gateway: Gateway 实例（可选）
        interval: Heartbeat 间隔（秒）
        config_path: HEARTBEAT.md 路径
    """

    def __init__(
        self,
        agent: Any = None,
        gateway: Any = None,
        interval: int = HEARTBEAT_INTERVAL,
        config_path: Path = None,
    ):
        self.agent = agent
        self.gateway = gateway
        self.interval = interval
        self.config_path = config_path or WORKSPACE_DIR / "HEARTBEAT.md"

        self.running = False
        self._task: Optional[asyncio.Task] = None
        self._beat_count = 0

    # --- Config Loading ---
    def load_config(self) -> dict:
        """加载 HEARTBEAT.md 配置

        Returns:
            配置字典
        """
        if not self.config_path.exists():
            return {
                "enabled": False,
                "interval": self.interval,
                "tasks": [],
            }

        content = self.config_path.read_text(encoding="utf-8")

        # 简化解析：返回原始内容
        return {
            "enabled": True,
            "interval": self.interval,
            "content": content,
            "tasks": self._parse_tasks(content),
        }

    def _parse_tasks(self, content: str) -> list[dict]:
        """解析任务列表

        简化实现：从 Markdown 提取任务

        Args:
            content: Markdown 内容

        Returns:
            任务列表
        """
        tasks = []

        for line in content.split("\n"):
            line = line.strip()

            # 检测任务列表（- 开头）
            if line.startswith("- "):
                task_desc = line[2:].strip()
                tasks.append({
                    "description": task_desc,
                    "enabled": True,
                })

        return tasks

    # --- Heartbeat Loop ---
    async def _heartbeat_loop(self) -> None:
        """Heartbeat 主循环"""
        print_info(f"HeartbeatRunner: 启动，间隔 {self.interval} 秒")

        while self.running:
            try:
                # 等待
                await asyncio.sleep(self.interval)

                # 执行 Heartbeat
                await self._execute_heartbeat()

            except asyncio.CancelledError:
                break
            except Exception as e:
                print_warning(f"HeartbeatRunner: 错误 {e}")
                await asyncio.sleep(5)  # 错误后等待

        print_info("HeartbeatRunner: 已停止")

    async def _execute_heartbeat(self) -> None:
        """执行单次 Heartbeat"""
        self._beat_count += 1

        print_info(f"\n[Heartbeat #{self._beat_count}] {datetime.now().isoformat()}")

        # 加载配置
        config = self.load_config()

        if not config.get("enabled"):
            print_info("  Heartbeat 未启用")
            return

        tasks = config.get("tasks", [])

        if not tasks:
            print_info("  无待执行任务")
            return

        # 执行任务
        for task in tasks:
            if not task.get("enabled"):
                continue

            print_info(f"  执行: {task['description']}")

            # 如果有 Agent，调用 Agent
            if self.agent:
                try:
                    # 构建系统消息
                    system_msg = f"Heartbeat 任务: {task['description']}"

                    result = await self.agent.invoke({
                        "messages": [{"role": "system", "content": system_msg}]
                    })

                    print_success(f"  ✓ 任务完成")

                except Exception as e:
                    print_warning(f"  ✗ 任务失败: {e}")

    # --- Control ---
    def start(self) -> None:
        """启动 Heartbeat"""
        if self.running:
            return

        self.running = True
        self._task = asyncio.create_task(self._heartbeat_loop())

        print_success(f"✓ HeartbeatRunner 已启动 (interval={self.interval}s)")

    async def stop(self) -> None:
        """停止 Heartbeat"""
        if not self.running:
            return

        self.running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        print_info("HeartbeatRunner 已停止")

    def get_status(self) -> dict:
        """获取状态

        Returns:
            状态字典
        """
        return {
            "running": self.running,
            "interval": self.interval,
            "beat_count": self._beat_count,
            "config": self.load_config(),
        }


# ---------------------------------------------------------------------------
# 创建默认 Heartbeat Runner
# ---------------------------------------------------------------------------


def create_heartbeat_runner(agent, gateway=None, interval=HEARTBEAT_INTERVAL) -> HeartbeatRunner:
    """创建 Heartbeat Runner

    Args:
        agent: Agent 实例
        gateway: Gateway 实例
        interval: 间隔

    Returns:
        HeartbeatRunner
    """
    return HeartbeatRunner(agent, gateway, interval)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Heartbeat Runner...")

    # 创建 Runner（无 Agent）
    runner = HeartbeatRunner(interval=5)
    print_success(f"✓ HeartbeatRunner 已创建")

    # 测试配置加载
    print_info("\n1. 测试配置加载")
    config = runner.load_config()
    print_success(f"✓ 配置已加载: enabled={config.get('enabled')}")
    print_info(f"  tasks: {len(config.get('tasks', []))}")

    # 测试状态
    print_info("\n2. 测试状态查询")
    status = runner.get_status()
    print_success(f"✓ 状态: running={status['running']}")

    print_success("\n✓ Heartbeat Runner 测试完成")