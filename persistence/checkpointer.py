"""
SQLite Checkpointer
===================

实现 Session 持久化：
- 使用 langgraph-checkpoint-sqlite
- 支持 thread_id 维护会话
- 支持状态恢复和历史查询

LangGraph Checkpointer 特性：
- 自动保存每步执行状态
- 支持 Human-in-the-loop
- 支持 Time travel
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import sqlite3
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver
from config import DB_PATH, DATA_DIR, print_info, print_success, print_warning


# ---------------------------------------------------------------------------
# SQLite Connection 管理
# ---------------------------------------------------------------------------


def get_sqlite_connection(db_path: Path = None) -> sqlite3.Connection:
    """获取 SQLite 连接

    Args:
        db_path: 数据库路径（默认 DB_PATH）

    Returns:
        SQLite Connection
    """
    db_path = db_path or DB_PATH

    # 确保目录存在
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # 创建连接
    conn = sqlite3.connect(str(db_path), check_same_thread=False)

    # 启用 WAL 模式（更好的并发性能）
    conn.execute("PRAGMA journal_mode=WAL")

    return conn


def get_async_sqlite_connection(db_path: Path = None) -> Any:
    """获取异步 SQLite 连接

    使用 aiosqlite 库

    Args:
        db_path: 数据库路径

    Returns:
        AsyncConnection
    """
    import aiosqlite

    db_path = db_path or DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)

    return aiosqlite.connect(str(db_path))


# ---------------------------------------------------------------------------
# Checkpointer 创建
# ---------------------------------------------------------------------------


def create_checkpointer(db_path: Path = None, async_mode: bool = False) -> Any:
    """创建 SQLite Checkpointer

    Args:
        db_path: 数据库路径
        async_mode: 是否使用异步版本

    Returns:
        SqliteSaver 或 AsyncSqliteSaver

    Example:
        >>> checkpointer = create_checkpointer()
        >>> agent = create_agent(model, tools, checkpointer=checkpointer)
        >>> result = agent.invoke({"messages": [...]}, config={"configurable": {"thread_id": "user-123"}})
    """
    db_path = db_path or DB_PATH

    # 确保目录存在
    db_path.parent.mkdir(parents=True, exist_ok=True)

    print_info(f"创建 Checkpointer: {db_path}")

    if async_mode:
        # 异步版本
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

        conn = get_async_sqlite_connection(db_path)
        checkpointer = AsyncSqliteSaver(conn)
    else:
        # 同步版本
        conn = get_sqlite_connection(db_path)
        checkpointer = SqliteSaver(conn)

    print_success(f"✓ Checkpointer 已创建")

    return checkpointer


def create_memory_checkpointer() -> Any:
    """创建内存 Checkpointer（用于测试）

    Returns:
        InMemorySaver
    """
    from langgraph.checkpoint.memory import InMemorySaver

    print_info("创建内存 Checkpointer（测试用）")
    checkpointer = InMemorySaver()
    print_success(f"✓ InMemorySaver 已创建")

    return checkpointer


# ---------------------------------------------------------------------------
# Checkpointer 辅助函数
# ---------------------------------------------------------------------------


def get_thread_config(thread_id: str) -> dict:
    """创建 thread_id 配置

    Args:
        thread_id: 会话 ID

    Returns:
        Config dict
    """
    return {"configurable": {"thread_id": thread_id}}


def get_state_snapshot(agent: Any, thread_id: str) -> Any:
    """获取会话状态快照

    Args:
        agent: Compiled Agent
        thread_id: 会话 ID

    Returns:
        StateSnapshot
    """
    config = get_thread_config(thread_id)
    return agent.get_state(config)


def get_state_history(agent: Any, thread_id: str, limit: int = None) -> list:
    """获取会话历史

    Args:
        agent: Compiled Agent
        thread_id: 会话 ID
        limit: 最大数量（可选）

    Returns:
        StateSnapshot 列表
    """
    config = get_thread_config(thread_id)

    history = agent.get_state_history(config)

    if limit:
        return list(history)[:limit]
    else:
        return list(history)


def update_state(agent: Any, thread_id: str, state_update: dict) -> None:
    """更新会话状态

    Args:
        agent: Compiled Agent
        thread_id: 会话 ID
        state_update: 状态更新
    """
    config = get_thread_config(thread_id)
    agent.update_state(config, state_update)


# ---------------------------------------------------------------------------
# Session 数据查询
# ---------------------------------------------------------------------------


def list_all_threads(checkpointer: Any) -> list[dict]:
    """列出所有 thread_id 及其详细信息

    直接查询 SQLite 数据库获取所有会话

    Args:
        checkpointer: SqliteSaver 实例

    Returns:
        Thread 信息列表，每项包含:
        - thread_id: 会话 ID
        - checkpoint_count: 检查点数量
    """
    try:
        # 直接查询 SQLite 数据库
        import sqlite3
        
        # 从 checkpointer 获取数据库连接
        if hasattr(checkpointer, 'conn'):
            conn = checkpointer.conn
        else:
            # 如果是 AsyncSqliteSaver，无法获取连接
            return []
        
        cursor = conn.cursor()
        
        # 查询所有 checkpoint（会话状态）
        try:
            # 查询所有唯一的 thread_id 和统计信息
            cursor.execute("""
                SELECT 
                    thread_id,
                    COUNT(*) as checkpoint_count
                FROM checkpoints
                GROUP BY thread_id
                ORDER BY thread_id
            """)
            
            threads = []
            for row in cursor.fetchall():
                thread_id, checkpoint_count = row
                threads.append({
                    "thread_id": thread_id,
                    "checkpoint_count": checkpoint_count,
                    "last_updated": "N/A"  # LangGraph 不存储时间戳
                })
            
            return threads
        
        except sqlite3.OperationalError:
            # 表不存在或其他错误
            return []
    
    except Exception as e:
        # 出错时返回空列表
        return []


def get_thread_info(checkpointer: Any, thread_id: str) -> dict:
    """获取指定 thread 的详细信息

    Args:
        checkpointer: SqliteSaver 实例
        thread_id: 会话 ID

    Returns:
        Thread 详细信息
    """
    try:
        if hasattr(checkpointer, 'conn'):
            conn = checkpointer.conn
        else:
            return {}
        
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                thread_id,
                COUNT(*) as checkpoint_count
            FROM checkpoints
            WHERE thread_id = ?
            GROUP BY thread_id
        """, (thread_id,))
        
        row = cursor.fetchone()
        if row:
            return {
                "thread_id": row[0],
                "checkpoint_count": row[1],
                "created_at": "N/A",
                "last_updated": "N/A"
            }
        
        return {}
    
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 SQLite Checkpointer...")

    # 测试连接创建
    print_info("\n1. 测试 SQLite 连接")
    conn = get_sqlite_connection()
    print_success(f"✓ 连接已创建")

    # 测试 Checkpointer 创建
    print_info("\n2. 测试 Checkpointer 创建")
    test_db_path = DATA_DIR / "test_checkpointer.db"
    checkpointer = create_checkpointer(test_db_path)
    print_success(f"✓ Checkpointer 已创建: {test_db_path}")

    # 测试内存 Checkpointer
    print_info("\n3. 测试内存 Checkpointer")
    memory_checkpointer = create_memory_checkpointer()
    print_success(f"✓ InMemorySaver 已创建")

    # 清理测试数据库
    print_info("\n4. 清理测试数据库")
    conn.close()
    if test_db_path.exists():
        test_db_path.unlink()
        print_success(f"✓ 测试数据库已删除")

    print_success("\n✓ SQLite Checkpointer 测试完成")