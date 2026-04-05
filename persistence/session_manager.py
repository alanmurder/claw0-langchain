"""
Session Manager
===============

Session 管理封装：
- 管理 thread_id 和用户绑定
- 提供 Session 创建、查询、清理接口
- 支持多用户多会话

简化 Session 状态管理
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import uuid
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass
from pathlib import Path
import json

from config import DATA_DIR, print_info, print_success


# ---------------------------------------------------------------------------
# Session 数据结构
# ---------------------------------------------------------------------------


@dataclass
class SessionInfo:
    """Session 信息

    记录 thread_id 与用户的绑定关系
    """
    thread_id: str
    user_id: str
    channel: str
    peer_id: str
    created_at: str = None
    last_active: str = None
    agent_id: Optional[str] = None
    metadata: dict = None

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.last_active:
            self.last_active = self.created_at
        if not self.metadata:
            self.metadata = {}
        if not self.metadata:
            self.metadata = {}


# ---------------------------------------------------------------------------
# Session Manager
# ---------------------------------------------------------------------------


class SessionManager:
    """Session 管理器

    功能:
    - 维护 thread_id 与用户绑定
    - 持久化 Session 信息（JSONL）
    - 提供查询和清理接口

    Args:
        session_file: Session 信息存储文件
    """

    def __init__(self, session_file: Path = None):
        self.session_file = session_file or DATA_DIR / "sessions.jsonl"
        self._sessions: dict[str, SessionInfo] = {}  # thread_id -> SessionInfo
        self._user_threads: dict[str, list[str]] = {}  # user_id -> [thread_ids]
        self._load_sessions()

    # --- Private Methods ---
    def _load_sessions(self) -> None:
        """从文件加载 Session 信息"""
        if not self.session_file.exists():
            return

        with open(self.session_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    session = SessionInfo(**data)
                    self._sessions[session.thread_id] = session

                    # 更新 user_threads 映射
                    if session.user_id not in self._user_threads:
                        self._user_threads[session.user_id] = []
                    self._user_threads[session.user_id].append(session.thread_id)

    def _append_session(self, session: SessionInfo) -> None:
        """追加 Session 到文件"""
        self.session_file.parent.mkdir(parents=True, exist_ok=True)

        line = json.dumps({
            "thread_id": session.thread_id,
            "user_id": session.user_id,
            "channel": session.channel,
            "peer_id": session.peer_id,
            "agent_id": session.agent_id,
            "created_at": session.created_at,
            "last_active": session.last_active,
            "metadata": session.metadata,
        })

        with open(self.session_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def _rewrite_sessions(self) -> None:
        """重写 Session 文件"""
        lines = []
        for session in self._sessions.values():
            lines.append(json.dumps({
                "thread_id": session.thread_id,
                "user_id": session.user_id,
                "channel": session.channel,
                "peer_id": session.peer_id,
                "agent_id": session.agent_id,
                "created_at": session.created_at,
                "last_active": session.last_active,
                "metadata": session.metadata,
            }))

        self.session_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # --- Public API ---
    def create_session(
        self,
        user_id: str,
        channel: str,
        peer_id: str,
        agent_id: str = None,
        thread_id: str = None,
        metadata: dict = None,
    ) -> SessionInfo:
        """创建新 Session

        Args:
            user_id: 用户 ID
            channel: 渠道名称
            peer_id: Peer ID
            agent_id: Agent ID（可选）
            thread_id: Thread ID（可选，自动生成）
            metadata: 其他元数据

        Returns:
            SessionInfo
        """
        thread_id = thread_id or str(uuid.uuid4())

        session = SessionInfo(
            thread_id=thread_id,
            user_id=user_id,
            channel=channel,
            peer_id=peer_id,
            agent_id=agent_id,
            created_at=datetime.now().isoformat(),
            last_active=datetime.now().isoformat(),
            metadata=metadata or {},
        )

        self._sessions[thread_id] = session

        # 更新 user_threads
        if user_id not in self._user_threads:
            self._user_threads[user_id] = []
        self._user_threads[user_id].append(thread_id)

        # 持久化
        self._append_session(session)

        print_success(f"✓ Session 已创建: {thread_id}")

        return session

    def get_session(self, thread_id: str) -> Optional[SessionInfo]:
        """获取 Session 信息

        Args:
            thread_id: Thread ID

        Returns:
            SessionInfo 或 None
        """
        return self._sessions.get(thread_id)

    def get_user_sessions(self, user_id: str) -> list[SessionInfo]:
        """获取用户的所有 Session

        Args:
            user_id: 用户 ID

        Returns:
            SessionInfo 列表
        """
        thread_ids = self._user_threads.get(user_id, [])
        return [self._sessions[tid] for tid in thread_ids if tid in self._sessions]

    def get_user_active_thread(self, user_id: str, channel: str) -> Optional[str]:
        """获取用户在指定渠道的活跃 thread

        Args:
            user_id: 用户 ID
            channel: 渠道名称

        Returns:
            Thread ID 或 None
        """
        sessions = self.get_user_sessions(user_id)

        # 查找匹配 channel 的最新 session
        matching = [s for s in sessions if s.channel == channel]

        if matching:
            # 按 last_active 排序，返回最新的
            matching.sort(key=lambda s: s.last_active, reverse=True)
            return matching[0].thread_id

        return None

    def update_session_activity(self, thread_id: str) -> None:
        """更新 Session 活跃时间

        Args:
            thread_id: Thread ID
        """
        session = self._sessions.get(thread_id)
        if session:
            session.last_active = datetime.now().isoformat()
            self._rewrite_sessions()

    def delete_session(self, thread_id: str) -> None:
        """删除 Session

        Args:
            thread_id: Thread ID
        """
        session = self._sessions.get(thread_id)
        if session:
            # 从 user_threads 移除
            if session.user_id in self._user_threads:
                self._user_threads[session.user_id] = [
                    tid for tid in self._user_threads[session.user_id]
                    if tid != thread_id
                ]

            # 从 sessions 移除
            del self._sessions[thread_id]

            # 重写文件
            self._rewrite_sessions()

    def clean_inactive_sessions(self, days: int = 30) -> int:
        """清理不活跃的 Session

        Args:
            days: 不活跃天数阈值

        Returns:
            清理的 Session 数量
        """
        from datetime import timedelta

        threshold = datetime.now() - timedelta(days=days)
        to_delete = []

        for thread_id, session in self._sessions.items():
            last_active = datetime.fromisoformat(session.last_active)
            if last_active < threshold:
                to_delete.append(thread_id)

        for thread_id in to_delete:
            self.delete_session(thread_id)

        print_info(f"清理了 {len(to_delete)} 个不活跃 Session")

        return len(to_delete)

    def list_all_sessions(self) -> list[SessionInfo]:
        """列出所有 Session

        Returns:
            SessionInfo 列表
        """
        return list(self._sessions.values())

    def count_sessions(self) -> int:
        """统计 Session 数量"""
        return len(self._sessions)


# ---------------------------------------------------------------------------
# 创建默认 Session Manager
# ---------------------------------------------------------------------------


def create_session_manager() -> SessionManager:
    """创建默认的 Session Manager

    Returns:
        SessionManager
    """
    return SessionManager()


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Session Manager...")

    # 创建临时测试文件
    test_file = DATA_DIR / "test_sessions.jsonl"

    # 测试 Session Manager
    print_info("\n1. 测试 Session Manager 创建")
    manager = SessionManager(test_file)
    print_success(f"✓ SessionManager 已创建")

    # 测试创建 Session
    print_info("\n2. 测试创建 Session")
    session1 = manager.create_session("user-001", "cli", "peer-001")
    session2 = manager.create_session("user-001", "telegram", "peer-002")
    print_success(f"✓ 创建了 2 个 Session")

    # 测试查询
    print_info("\n3. 测试查询 Session")
    found = manager.get_session(session1.thread_id)
    print_success(f"✓ 查询到: {found.thread_id}, user={found.user_id}")

    # 测试用户 Session
    print_info("\n4. 测试获取用户 Session")
    user_sessions = manager.get_user_sessions("user-001")
    print_success(f"✓ 用户 user-001 有 {len(user_sessions)} 个 Session")

    # 测试统计
    print_info("\n5. 测试统计")
    count = manager.count_sessions()
    print_success(f"✓ 总 Session 数: {count}")

    # 清理测试文件
    print_info("\n6. 清理测试文件")
    if test_file.exists():
        test_file.unlink()
        print_success(f"✓ 测试文件已删除")

    print_success("\n✓ Session Manager 测试完成")