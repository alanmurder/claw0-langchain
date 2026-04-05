"""
Memory Store
============

实现跨会话的长期记忆：
- 使用 LangGraph Store API
- 支持语义搜索（向量检索）
- 按用户 namespace 组织

LangGraph Store 特性：
- 跨 thread 的持久存储
- 支持语义搜索（需要 embedding）
- 支持 PostgreSQL/Redis 后端
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import os
from pathlib import Path
from typing import Any

from langgraph.store.memory import InMemoryStore
from langchain_openai import OpenAIEmbeddings
from config import (
    print_info, 
    print_success, 
    print_warning,
    DASHSCOPE_BASE_URL,
    EMBEDDING_MODEL,
    DASHSCOPE_API_KEY
)


# ---------------------------------------------------------------------------
# Memory Store 创建
# ---------------------------------------------------------------------------


def create_memory_store(
    with_semantic_search: bool = True,
    embedding_dims: int = 1024,  # text-embedding-v4 默认维度
) -> Any:
    """创建 Memory Store

    Args:
        with_semantic_search: 是否启用语义搜索
        embedding_dims: Embedding 维度（text-embedding-v4 为 1024）

    Returns:
        InMemoryStore 实例

    Example:
        >>> store = create_memory_store()
        >>> store.put(("user-123", "memories"), "mem-1", {"content": "用户喜欢 Python"})
        >>> results = store.search(("user-123", "memories"), query="编程偏好")
    """
    print_info("创建 Memory Store...")

    if with_semantic_search:
        try:
            # 检查是否有 API Key
            if not DASHSCOPE_API_KEY:
                print_warning("未设置 DASHSCOPE_API_KEY，跳过语义搜索")
                print_info("请在 .env 中设置: DASHSCOPE_API_KEY=sk-xxxxx")
                store = InMemoryStore()
                print_success("[OK] Memory Store 已创建（无语义搜索）")
                return store

            # 使用阿里云 Qwen Embedding
            embed = OpenAIEmbeddings(
                model=EMBEDDING_MODEL,
                api_key=DASHSCOPE_API_KEY,
                base_url=DASHSCOPE_BASE_URL,
                check_embedding_ctx_length=False,  # 禁用 token 长度检查
                chunk_size=10,  # 阿里云百炼限制批量大小不超过 10
            )

            store = InMemoryStore(
                index={
                    "embed": embed,
                    "dims": embedding_dims,
                    "fields": ["$"],  # 索引所有字段
                }
            )

            print_success("[OK] Memory Store 已创建（语义搜索已启用）")
            print_info(f"  - Embedding: {EMBEDDING_MODEL}")
            print_info(f"  - Base URL: {DASHSCOPE_BASE_URL}")
            print_info(f"  - Dimensions: {embedding_dims}")

        except Exception as e:
            print_warning(f"Embedding 初始化失败: {e}")
            print_info("使用无语义搜索的 Memory Store")
            store = InMemoryStore()
            print_success("[OK] Memory Store 已创建（无语义搜索）")
    else:
        store = InMemoryStore()
        print_success("[OK] Memory Store 已创建（无语义搜索）")

    return store


def create_simple_memory_store() -> InMemoryStore:
    """创建简单的 Memory Store（无语义搜索）

    用于测试或无 embedding API 的场景

    Returns:
        InMemoryStore
    """
    return InMemoryStore()


# ---------------------------------------------------------------------------
# Store 操作辅助函数
# ---------------------------------------------------------------------------


def store_memory(
    store: Any,
    user_id: str,
    memory_id: str,
    content: dict,
    namespace_suffix: str = "memories",
) -> None:
    """存储记忆

    Args:
        store: Memory Store
        user_id: 用户 ID
        memory_id: 记忆 ID
        content: 记忆内容
        namespace_suffix: Namespace 后缀
    """
    namespace = (user_id, namespace_suffix)
    store.put(namespace, memory_id, content)


def search_memories(
    store: Any,
    user_id: str,
    query: str = None,
    limit: int = 10,
    namespace_suffix: str = "memories",
) -> list:
    """搜索记忆

    Args:
        store: Memory Store
        user_id: 用户 ID
        query: 搜索查询（语义搜索）
        limit: 最大结果数
        namespace_suffix: Namespace 后缀

    Returns:
        Memory Item 列表
    """
    namespace = (user_id, namespace_suffix)

    if query:
        # 语义搜索
        return store.search(namespace, query=query, limit=limit)
    else:
        # 直接获取
        return store.search(namespace, limit=limit)


def get_all_memories(
    store: Any,
    user_id: str,
    namespace_suffix: str = "memories",
) -> list:
    """获取用户所有记忆

    Args:
        store: Memory Store
        user_id: 用户 ID
        namespace_suffix: Namespace 后缀

    Returns:
        Memory Item 列表
    """
    namespace = (user_id, namespace_suffix)
    return store.search(namespace)


def delete_memory(
    store: Any,
    user_id: str,
    memory_id: str,
    namespace_suffix: str = "memories",
) -> None:
    """删除记忆

    Note: LangGraph Store 目前不支持直接删除
    可以通过更新为空值或标记为已删除

    Args:
        store: Memory Store
        user_id: 用户 ID
        memory_id: 记忆 ID
        namespace_suffix: Namespace 后缀
    """
    namespace = (user_id, namespace_suffix)
    # 标记为已删除（而非实际删除）
    store.put(namespace, memory_id, {"deleted": True, "content": ""})


# ---------------------------------------------------------------------------
# Memory 格式化
# ---------------------------------------------------------------------------


def format_memory_item(item: Any) -> str:
    """格式化单个 Memory Item

    Args:
        item: Memory Item

    Returns:
        格式化的字符串
    """
    value = item.value
    content = value.get("content", str(value))
    category = value.get("category", "general")

    return f"[{category}] {content}"


def format_memories_for_prompt(items: list) -> str:
    """格式化记忆列表用于提示

    Args:
        items: Memory Item 列表

    Returns:
        格式化的字符串
    """
    if not items:
        return "暂无相关记忆"

    lines = ["相关记忆:"]
    for item in items:
        lines.append(f"- {format_memory_item(item)}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success

    print_info("测试 Memory Store...")

    # 测试简单 Memory Store
    print_info("\n1. 测试简单 Memory Store")
    store = create_simple_memory_store()
    print_success(f"✓ InMemoryStore 已创建")

    # 测试存储
    print_info("\n2. 测试存储记忆")
    store_memory(store, "user-001", "mem-1", {"content": "用户喜欢 Python 编程", "category": "preference"})
    store_memory(store, "user-001", "mem-2", {"content": "用户常用 Linux 系统", "category": "preference"})
    store_memory(store, "user-001", "mem-3", {"content": "上次讨论了 AI Agent 设计", "category": "conversation"})
    print_success(f"✓ 已存储 3 条记忆")

    # 测试搜索（无语义搜索时，query 无效）
    print_info("\n3. 测试获取记忆")
    memories = get_all_memories(store, "user-001")
    print_success(f"✓ 获取 {len(memories)} 条记忆")
    for item in memories:
        print_info(f"  - {format_memory_item(item)}")

    # 测试格式化
    print_info("\n4. 测试格式化")
    formatted = format_memories_for_prompt(memories)
    print_info(formatted)

    # 测试带语义搜索的 Store（需要 embedding API）
    print_info("\n5. 测试带语义搜索的 Memory Store")
    print_info("(需要 OPENAI_API_KEY，跳过测试)")
    # semantic_store = create_memory_store(with_semantic_search=True)

    print_success("\n✓ Memory Store 测试完成")