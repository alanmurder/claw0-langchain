"""
Agent Tools 定义
================

定义演示用的工具集，包括：
- get_weather: 获取天气信息（模拟）
- search_web: 搜索网页（模拟）
- read_file: 读取文件
- write_file: 写入文件
- list_files: 列出文件

使用 LangChain v1 的 @tool decorator
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from langchain.tools import tool
from pathlib import Path
from typing import Optional
from config import WORKSPACE_DIR, MAX_TOOL_OUTPUT


# ---------------------------------------------------------------------------
# 工具定义
# ---------------------------------------------------------------------------


@tool
def get_weather(location: str) -> str:
    """获取指定地点的天气信息。

    Args:
        location: 地点名称，如 "东京"、"北京"、"New York"

    Returns:
        天气信息字符串
    """
    # 模拟天气数据
    weather_data = {
        "东京": "晴朗，温度 22°C，湿度 65%",
        "北京": "多云，温度 18°C，湿度 70%",
        "上海": "小雨，温度 20°C，湿度 85%",
        "New York": "晴天，温度 25°C，湿度 50%",
        "London": "阴天，温度 15°C，湿度 80%",
    }

    result = weather_data.get(location, f"未找到 {location} 的天气数据")
    return f"【天气查询】{result}"


@tool
def search_web(query: str) -> str:
    """搜索网页信息。

    Args:
        query: 搜索关键词

    Returns:
        搜索结果摘要
    """
    # 模拟搜索结果
    mock_results = [
        f"搜索 '{query}' 结果 1: 相关信息摘要...",
        f"搜索 '{query}' 结果 2: 另一条相关信息...",
        f"搜索 '{query}' 结果 3: 更多详情...",
    ]

    result = "\n".join(mock_results)
    return f"【网页搜索】\n{result}"


@tool
def read_file(filename: str) -> str:
    """读取 workspace 目录下的文件。

    Args:
        filename: 文件名（相对于 workspace 目录）

    Returns:
        文件内容（截断到 MAX_TOOL_OUTPUT）
    """
    file_path = WORKSPACE_DIR / filename

    if not file_path.exists():
        return f"【文件读取】错误: 文件 '{filename}' 不存在"

    # 安全检查：确保路径在 workspace 目录内
    try:
        file_path.resolve().relative_to(WORKSPACE_DIR.resolve())
    except ValueError:
        return f"【文件读取】错误: 路径 '{filename}' 超出 workspace 范围"

    content = file_path.read_text(encoding="utf-8")

    # 截断过长内容
    if len(content) > MAX_TOOL_OUTPUT:
        content = content[:MAX_TOOL_OUTPUT] + f"\n... (截断，总长度 {len(content)} 字符)"

    return f"【文件读取】{filename}\n内容:\n{content}"


@tool
def write_file(filename: str, content: str) -> str:
    """写入文件到 workspace 目录。

    Args:
        filename: 文件名（相对于 workspace 目录）
        content: 文件内容

    Returns:
        操作结果
    """
    file_path = WORKSPACE_DIR / filename

    # 安全检查：确保路径在 workspace 目录内
    try:
        file_path.resolve().relative_to(WORKSPACE_DIR.resolve())
    except ValueError:
        return f"【文件写入】错误: 路径 '{filename}' 超出 workspace 范围"

    # 截断过长内容
    if len(content) > MAX_TOOL_OUTPUT:
        content = content[:MAX_TOOL_OUTPUT]
        truncated = True
    else:
        truncated = False

    file_path.write_text(content, encoding="utf-8")

    result = f"【文件写入】成功: {filename}"
    if truncated:
        result += f" (内容已截断到 {MAX_TOOL_OUTPUT} 字符)"

    return result


@tool
def list_files(directory: Optional[str] = None) -> str:
    """列出 workspace 目录下的文件。

    Args:
        directory: 子目录名（可选，默认列出根目录）

    Returns:
        文件列表
    """
    if directory:
        dir_path = WORKSPACE_DIR / directory
    else:
        dir_path = WORKSPACE_DIR

    if not dir_path.exists():
        return f"【文件列表】错误: 目录 '{directory or 'workspace'}' 不存在"

    # 安全检查
    try:
        dir_path.resolve().relative_to(WORKSPACE_DIR.resolve())
    except ValueError:
        return f"【文件列表】错误: 路径超出 workspace 范围"

    files = []
    for item in dir_path.iterdir():
        if item.is_file():
            files.append(f"[文件] {item.name}")
        elif item.is_dir():
            files.append(f"[目录] {item.name}/")

    if not files:
        result = f"【文件列表】目录 '{directory or 'workspace'}' 为空"
    else:
        result = f"【文件列表】目录 '{directory or 'workspace'}'\n" + "\n".join(files)

    return result


@tool
def get_current_time(location: Optional[str] = None) -> str:
    """获取当前时间。

    Args:
        location: 地点名称（可选，用于显示时区）

    Returns:
        当前时间字符串
    """
    from datetime import datetime

    now = datetime.now()
    time_str = now.strftime("%Y-%m-%d %H:%M:%S")

    if location:
        return f"【当前时间】{location}: {time_str}"
    else:
        return f"【当前时间】{time_str}"


# ---------------------------------------------------------------------------
# 工具集合
# ---------------------------------------------------------------------------


def create_demo_tools() -> list:
    """创建演示工具集

    Returns:
        工具列表，用于 create_agent
    """
    return [
        get_weather,
        search_web,
        read_file,
        write_file,
        list_files,
        get_current_time,
    ]


# ---------------------------------------------------------------------------
# 工具 Schema（用于文档）
# ---------------------------------------------------------------------------


TOOL_DESCRIPTIONS = {
    "get_weather": "获取天气信息，支持多个城市",
    "search_web": "搜索网页信息",
    "read_file": "读取 workspace 目录下的文件",
    "write_file": "写入文件到 workspace 目录",
    "list_files": "列出 workspace 目录下的文件",
    "get_current_time": "获取当前时间",
}


def get_tool_descriptions() -> str:
    """获取工具描述文本（用于系统提示）

    Returns:
        工具描述字符串
    """
    lines = ["可用工具:"]
    for name, desc in TOOL_DESCRIPTIONS.items():
        lines.append(f"- {name}: {desc}")

    return "\n".join(lines)