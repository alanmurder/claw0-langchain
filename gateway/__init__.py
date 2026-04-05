"""
Gateway 层
==========

Gateway 路由层：
- binding_table.py: 5层绑定表
- agent_manager.py: Agent 实例管理
- router.py: 消息路由逻辑
"""

from .binding_table import BindingTable, BindingEntry
from .agent_manager import AgentManager
from .router import Gateway

__all__ = [
    "BindingTable",
    "BindingEntry",
    "AgentManager",
    "Gateway",
]