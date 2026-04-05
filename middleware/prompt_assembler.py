"""
Prompt Assembler Middleware
===========================

实现 claw0 s06 的 8层系统提示组装：
1. SOUL.md - Agent 性格定义
2. IDENTITY.md - Agent 身份
3. TOOLS.md - 工具描述
4. USER.md - 用户画像
5. MEMORY.md - 长期记忆
6. SKILLS.md - 技能定义
7. HEARTBEAT.md - 主动行为配置
8. BOOTSTRAP.md - 系统提示片段

使用 @wrap_model_call 动态组装系统提示
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from pathlib import Path
from typing import Callable
from collections.abc import Sequence

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.messages import SystemMessage
from config import WORKSPACE_DIR, print_warning


# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------

PROMPT_LAYERS = [
    "SOUL.md",       # 1. Agent 性格
    "IDENTITY.md",   # 2. Agent 身份
    "TOOLS.md",      # 3. 工具描述
    "USER.md",       # 4. 用户画像
    "MEMORY.md",     # 5. 长期记忆
    "SKILLS.md",     # 6. 技能定义
    "HEARTBEAT.md",  # 7. 主动行为配置
    "BOOTSTRAP.md",  # 8. 系统提示片段
]

DEFAULT_PROMPT_TEMPLATE = """
你是 claw0-langchain Agent，一个基于 LangChain v1 构建的智能助手。

你可以使用多种工具来帮助用户完成任务。

请始终以友好、专业的方式回应用户。
"""


# ---------------------------------------------------------------------------
# Prompt Assembler Middleware
# ---------------------------------------------------------------------------


class PromptAssemblerMiddleware(AgentMiddleware):
    """8层系统提示组装中间件

    功能:
    - 从 workspace/ 目录读取 .md 文件
    - 动态组装系统提示
    - 支持缓存和热重载

    Args:
        workspace_dir: workspace 目录路径
        layers: 要加载的层级列表（默认全部8层）
        cache_enabled: 是否启用文件缓存
    """

    def __init__(
        self,
        workspace_dir: Path = None,
        layers: Sequence[str] = None,
        cache_enabled: bool = True,
    ):
        super().__init__()
        self.workspace_dir = workspace_dir or WORKSPACE_DIR
        self.layers = layers or PROMPT_LAYERS
        self.cache_enabled = cache_enabled
        self._cache: dict[str, str] = {}

    # --- Private Methods ---
    def _read_file(self, filename: str) -> str:
        """读取文件内容（支持缓存）"""
        file_path = self.workspace_dir / filename

        # 检查缓存
        if self.cache_enabled and filename in self._cache:
            return self._cache[filename]

        # 读取文件
        if not file_path.exists():
            # 文件不存在时返回空字符串
            return ""

        content = file_path.read_text(encoding="utf-8")

        # 更新缓存
        if self.cache_enabled:
            self._cache[filename] = content

        return content

    def _assemble_layers(self) -> str:
        """组装所有层级的提示"""
        assembled_parts = []

        for layer_file in self.layers:
            content = self._read_file(layer_file)
            if content:
                # 添加层级标记
                layer_name = layer_file.replace(".md", "")
                assembled_parts.append(f"<{layer_name}>\n{content}\n</{layer_name}>")

        # 如果没有读取到任何内容，使用默认模板
        if not assembled_parts:
            assembled_parts.append(DEFAULT_PROMPT_TEMPLATE)

        return "\n\n".join(assembled_parts)

    def _build_system_message(self, prompt_content: str) -> SystemMessage:
        """构建 SystemMessage 对象"""
        # 使用 content_blocks 格式（支持 Anthropic 缓存等高级功能）
        return SystemMessage(
            content=[
                {"type": "text", "text": prompt_content},
            ]
        )

    # --- Middleware Hook ---
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        """在模型调用前组装系统提示

        流程:
        1. 读取 workspace/*.md 文件
        2. 组装成完整的系统提示
        3. 替换 request 的 system_message
        4. 调用 handler
        """
        # 组装提示
        assembled_prompt = self._assemble_layers()

        # 检查是否组装成功
        if not assembled_prompt:
            print_warning("PromptAssembler: 未读取到任何层级文件，使用默认模板")
            assembled_prompt = DEFAULT_PROMPT_TEMPLATE

        # 构建新的 system_message
        new_system_message = self._build_system_message(assembled_prompt)

        # 替换 request 的 system_message
        updated_request = request.override(system_message=new_system_message)

        # 调用 handler
        return handler(updated_request)

    # --- Cache Management ---
    def clear_cache(self) -> None:
        """清除文件缓存"""
        self._cache.clear()

    def reload_layer(self, filename: str) -> str:
        """重新加载指定层级"""
        if filename in self._cache:
            del self._cache[filename]
        return self._read_file(filename)

    def get_layer_content(self, filename: str) -> str:
        """获取指定层级内容（不触发重载）"""
        return self._cache.get(filename, "")


# ---------------------------------------------------------------------------
# Dynamic Prompt Decorator（简化版本）
# ---------------------------------------------------------------------------


def create_dynamic_prompt_middleware(workspace_dir: Path = None) -> PromptAssemblerMiddleware:
    """创建动态提示中间件的便捷函数

    Args:
        workspace_dir: workspace 目录

    Returns:
        PromptAssemblerMiddleware 实例
    """
    return PromptAssemblerMiddleware(workspace_dir=workspace_dir)


# ---------------------------------------------------------------------------
# 测试代码
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    """测试 Prompt Assembler"""
    from config import print_info, print_success

    print_info("测试 Prompt Assembler...")

    # 创建中间件
    assembler = PromptAssemblerMiddleware()

    print_info("\n1. 测试文件读取")
    for layer in PROMPT_LAYERS:
        content = assembler._read_file(layer)
        status = "存在" if content else "不存在"
        print_info(f"  - {layer}: {status}")

    print_info("\n2. 测试提示组装")
    assembled = assembler._assemble_layers()
    print_success(f"✓ 组装长度: {len(assembled)} 字符")
    print_info(f"  前 100 字符:\n{assembled[:100]}...")

    print_success("\n✓ Prompt Assembler 测试完成")