"""
Memory Manager Middleware
=========================

实现 claw0 s06 的 Memory Store 操作：
- 在 before_model 加载用户记忆
- 在 after_model 保存新记忆
- 支持语义搜索

使用 LangGraph 的 Store API
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from typing import Any, Callable
import uuid

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.messages import SystemMessage
from config import print_info, print_success


# ---------------------------------------------------------------------------
# Memory 结构定义
# ---------------------------------------------------------------------------


def create_memory_namespace(user_id: str) -> tuple:
    """创建 Memory Store namespace

    Args:
        user_id: 用户 ID

    Returns:
        Namespace tuple: (user_id, "memories")
    """
    return (user_id, "memories")


def format_memory_for_prompt(memories: list) -> str:
    """格式化记忆用于系统提示

    Args:
        memories: Memory Item 列表

    Returns:
        格式化的字符串
    """
    if not memories:
        return "暂无历史记忆"

    lines = ["历史记忆:"]
    for item in memories:
        content = item.value.get("content", str(item.value))
        category = item.value.get("category", "general")
        lines.append(f"- [{category}] {content}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Memory Middleware
# ---------------------------------------------------------------------------


class MemoryMiddleware(AgentMiddleware):
    """Memory Store 操作中间件

    功能:
    - 在 before_model 加载用户相关记忆
    - 将记忆注入系统提示
    - 在 after_model 保存新的记忆（可选）

    Args:
        store: LangGraph Store 实例
        auto_save: 是否自动保存记忆
        memory_limit: 每次加载的记忆数量上限
    """

    def __init__(
        self,
        store: Any = None,
        auto_save: bool = False,
        memory_limit: int = 10,
    ):
        super().__init__()
        self.store = store
        self.auto_save = auto_save
        self.memory_limit = memory_limit

    # --- Helper Methods ---
    def _get_user_id(self, state: dict) -> str:
        """从 state 获取 user_id"""
        return state.get("user_id", "default-user")

    def _load_memories(self, user_id: str, query: str = None) -> list:
        """加载用户记忆

        Args:
            user_id: 用户 ID
            query: 搜索查询（可选，用于语义搜索）

        Returns:
            Memory Item 列表
        """
        if not self.store:
            return []

        namespace = create_memory_namespace(user_id)

        try:
            if query:
                # 语义搜索
                memories = self.store.search(namespace, query=query, limit=self.memory_limit)
            else:
                # 直接获取所有
                memories = self.store.search(namespace, limit=self.memory_limit)

            return memories
        except Exception as e:
            print_info(f"Memory 加载失败: {e}")
            return []

    def _save_memory(self, user_id: str, content: str, category: str = "general") -> None:
        """保存新记忆

        Args:
            user_id: 用户 ID
            content: 记忆内容
            category: 记忆类别
        """
        if not self.store:
            return

        namespace = create_memory_namespace(user_id)
        memory_id = str(uuid.uuid4())

        memory_data = {
            "content": content,
            "category": category,
            "timestamp": str(uuid.uuid4()),  # 简化时间戳
        }

        try:
            self.store.put(namespace, memory_id, memory_data)
            print_success(f"✓ 保存记忆: [{category}] {content[:50]}...")
        except Exception as e:
            print_info(f"Memory 保存失败: {e}")

    def _inject_memories_to_prompt(self, request: ModelRequest, memories: list) -> ModelRequest:
        """将记忆注入系统提示

        Args:
            request: ModelRequest
            memories: Memory Item 列表

        Returns:
            更新的 ModelRequest
        """
        if not memories:
            return request

        # 格式化记忆
        memory_text = format_memory_for_prompt(memories)

        # 添加到系统提示
        existing_content = list(request.system_message.content_blocks)
        memory_block = {"type": "text", "text": f"\n\n{memory_text}"}

        new_system_message = SystemMessage(
            content=existing_content + [memory_block]
        )

        return request.override(system_message=new_system_message)

    # --- Node-style Hooks ---
    def before_model(self, state: dict, runtime) -> dict[str, Any] | None:
        """加载用户记忆"""
        user_id = self._get_user_id(state)

        if not self.store:
            return None

        # 加载记忆
        memories = self._load_memories(user_id)

        if memories:
            print_info(f"Memory: 加载 {len(memories)} 条记忆 for user={user_id}")

        # 可以通过返回值更新 state
        return {"loaded_memories": memories} if memories else None

    # --- Wrap-style Hook ---
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        """将记忆注入系统提示"""
        user_id = self._get_user_id(request.state)

        # 获取最近消息作为搜索 query
        last_message = request.state.get("messages", [])[-1:]
        if last_message:
            msg = last_message[0]
            # 支持 LangChain 消息对象和字典
            query = msg.content if hasattr(msg, 'content') else (msg.get("content", "") if isinstance(msg, dict) else str(msg))
        else:
            query = None

        # 加载相关记忆（语义搜索）
        memories = self._load_memories(user_id, query=query)

        if memories:
            # 注入到提示
            request = self._inject_memories_to_prompt(request, memories)
            print_info(f"Memory: 注入 {len(memories)} 条相关记忆")

        return handler(request)

    # --- Node-style Hook ---
    def after_model(self, state: dict, runtime) -> dict[str, Any] | None:
        """保存新记忆（可选）"""
        if not self.auto_save or not self.store:
            return None

        user_id = self._get_user_id(state)

        # 分析最新消息，提取重要信息
        # 简化实现：保存用户的偏好声明
        messages = state.get("messages", [])
        last_user_msg = None

        for msg in reversed(messages):
            # 支持 LangChain 消息对象和字典
            if hasattr(msg, 'type'):
                msg_type = msg.type
                msg_content = msg.content
            elif isinstance(msg, dict):
                msg_type = msg.get("role", "")
                msg_content = msg.get("content", "")
            else:
                continue

            if msg_type == "human" or msg_type == "user":
                last_user_msg = str(msg_content)
                break

        if last_user_msg:
            # 检测是否包含偏好信息（简化）
            preference_keywords = ["喜欢", "偏好", "习惯", "想要", "希望"]
            for keyword in preference_keywords:
                if keyword in last_user_msg:
                    self._save_memory(user_id, last_user_msg, "preference")
                    break

        return None


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------


def create_memory_middleware(store, auto_save: bool = False) -> MemoryMiddleware:
    """创建 Memory Middleware 的便捷函数

    Args:
        store: LangGraph Store
        auto_save: 是否自动保存

    Returns:
        MemoryMiddleware 实例
    """
    return MemoryMiddleware(store=store, auto_save=auto_save)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    from config import print_info, print_success
    from langgraph.store.memory import InMemoryStore

    print_info("测试 Memory Middleware...")

    # 测试 Store 创建
    print_info("\n1. 测试 InMemoryStore")
    store = InMemoryStore()
    print_success(f"✓ Store 已创建")

    # 测试 Memory 存储和搜索
    print_info("\n2. 测试 Memory 存储")
    namespace = ("test-user", "memories")
    store.put(namespace, "mem-1", {"content": "用户喜欢 Python 编程", "category": "preference"})
    store.put(namespace, "mem-2", {"content": "用户常用 Linux 系统", "category": "preference"})
    print_success(f"✓ 已存储 2 条记忆")

    # 测试搜索
    print_info("\n3. 测试 Memory 搜索")
    results = store.search(namespace, limit=10)
    print_success(f"✓ 搜索到 {len(results)} 条记忆")
    for item in results:
        print_info(f"  - {item.value}")

    # 测试 Middleware
    print_info("\n4. 测试 MemoryMiddleware")
    middleware = MemoryMiddleware(store=store)
    print_success(f"✓ MemoryMiddleware 已创建")

    print_success("\n✓ Memory Middleware 测试完成")