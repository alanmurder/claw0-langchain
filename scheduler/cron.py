"""
Cron Service
============

实现 claw0 s07 的 Cron 调度：
- 解析 CRON.json 配置
- 按计划执行任务
- 支持多个定时任务

使用 croniter 解析 cron 表达式
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import asyncio
import json
from pathlib import Path
from typing import Any, Optional, Callable
from datetime import datetime
from dataclasses import dataclass

from croniter import croniter

from config import WORKSPACE_DIR, print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# Cron Task 定义
# ---------------------------------------------------------------------------


@dataclass
class CronTask:
    """Cron 任务

    Attributes:
        name: 任务名称
        schedule: Cron 表达式
        action: 任务动作
        enabled: 是否启用
        last_run: 最后执行时间
        next_run: 下次执行时间
    """
    name: str
    schedule: str
    action: str
    enabled: bool = True
    last_run: str = None
    next_run: str = None


# ---------------------------------------------------------------------------
# Cron Service
# ---------------------------------------------------------------------------


class CronService:
    """Cron 调度服务

    功能:
    - 加载 CRON.json 配置
    - 解析 cron 表达式
    - 按计划执行任务

    Args:
        config_path: CRON.json 路径
        agent: Agent 实例
        gateway: Gateway 实例
    """

    def __init__(
        self,
        config_path: Path = None,
        agent: Any = None,
        gateway: Any = None,
    ):
        self.config_path = config_path or WORKSPACE_DIR / "CRON.json"
        self.agent = agent
        self.gateway = gateway

        self.tasks: list[CronTask] = []
        self.running = False
        self._task: Optional[asyncio.Task] = None

        # 加载配置
        self._load_tasks()

    # --- Task Loading ---
    def _load_tasks(self) -> None:
        """从 CRON.json 加载任务"""
        if not self.config_path.exists():
            print_info(f"CronService: 配置文件不存在 {self.config_path}")
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                config = json.load(f)

            tasks_data = config.get("tasks", [])

            for task_data in tasks_data:
                task = CronTask(
                    name=task_data.get("name", "unnamed"),
                    schedule=task_data.get("schedule", "0 * * * *"),
                    action=task_data.get("action", ""),
                    enabled=task_data.get("enabled", True),
                )
                self.tasks.append(task)

            print_success(f"✓ CronService: 加载了 {len(self.tasks)} 个任务")

        except Exception as e:
            print_warning(f"CronService: 加载配置失败 {e}")

    # --- Scheduling ---
    def _calculate_next_run(self, schedule: str) -> datetime:
        """计算下次执行时间

        Args:
            schedule: Cron 表达式

        Returns:
            下次执行时间
        """
        iter = croniter(schedule, datetime.now())
        return iter.get_next(datetime)

    def update_next_runs(self) -> None:
        """更新所有任务的下次执行时间"""
        for task in self.tasks:
            try:
                task.next_run = self._calculate_next_run(task.schedule).isoformat()
            except Exception as e:
                print_warning(f"CronService: 解析 schedule 失败 {task.name}: {e}")

    # --- Execution ---
    async def _run_task(self, task: CronTask) -> None:
        """执行单个任务

        Args:
            task: CronTask
        """
        print_info(f"\n[Cron] 执行任务: {task.name}")
        print_info(f"  action: {task.action}")

        if self.agent:
            try:
                result = await self.agent.invoke({
                    "messages": [{"role": "system", "content": f"执行定时任务: {task.action}"}]
                })
                print_success(f"  ✓ 任务完成")
            except Exception as e:
                print_warning(f"  ✗ 任务失败: {e}")

        # 更新最后执行时间
        task.last_run = datetime.now().isoformat()

    async def _cron_loop(self) -> None:
        """Cron 主循环"""
        print_info("CronService: 启动")

        while self.running:
            try:
                now = datetime.now()

                # 检查每个任务
                for task in self.tasks:
                    if not task.enabled:
                        continue

                    # 计算下次执行时间
                    next_run = datetime.fromisoformat(task.next_run) if task.next_run else None

                    if not next_run:
                        next_run = self._calculate_next_run(task.schedule)
                        task.next_run = next_run.isoformat()

                    # 检查是否应该执行
                    if now >= next_run:
                        await self._run_task(task)

                        # 更新下次执行时间
                        task.next_run = self._calculate_next_run(task.schedule).isoformat()

                # 等待 1 秒
                await asyncio.sleep(1)

            except asyncio.CancelledError:
                break
            except Exception as e:
                print_warning(f"CronService: 错误 {e}")
                await asyncio.sleep(5)

        print_info("CronService: 已停止")

    # --- Control ---
    def start(self) -> None:
        """启动 Cron 服务"""
        if self.running:
            return

        self.running = True
        self.update_next_runs()
        self._task = asyncio.create_task(self._cron_loop())

        print_success(f"✓ CronService 已启动")

    async def stop(self) -> None:
        """停止 Cron 服务"""
        if not self.running:
            return

        self.running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        print_info("CronService 已停止")

    # --- Query ---
    def get_tasks(self) -> list[dict]:
        """获取任务列表

        Returns:
            任务字典列表
        """
        return [
            {
                "name": task.name,
                "schedule": task.schedule,
                "action": task.action,
                "enabled": task.enabled,
                "last_run": task.last_run,
                "next_run": task.next_run,
            }
            for task in self.tasks
        ]

    def get_status(self) -> dict:
        """获取状态

        Returns:
            状态字典
        """
        return {
            "running": self.running,
            "task_count": len(self.tasks),
            "tasks": self.get_tasks(),
        }


# ---------------------------------------------------------------------------
# 创建默认 Cron Service
# ---------------------------------------------------------------------------


def create_cron_service(agent, gateway=None, config_path=None) -> CronService:
    """创建 Cron Service

    Args:
        agent: Agent 实例
        gateway: Gateway 实例
        config_path: 配置路径

    Returns:
        CronService
    """
    return CronService(config_path, agent, gateway)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Cron Service...")

    # 创建 Service（无 Agent）
    service = CronService()
    print_success(f"✓ CronService 已创建")

    # 测试任务加载
    print_info("\n1. 测试任务加载")
    tasks = service.get_tasks()
    print_success(f"✓ 加载了 {len(tasks)} 个任务")

    # 测试下次执行时间
    print_info("\n2. 测试下次执行时间计算")
    service.update_next_runs()
    for task in tasks:
        print_info(f"  - {task['name']}: next_run={task['next_run']}")

    # 测试状态
    print_info("\n3. 测试状态查询")
    status = service.get_status()
    print_success(f"✓ 状态: running={status['running']}")

    print_success("\n✓ Cron Service 测试完成")