"""
claw0-langchain 配置模块
=========================

全局配置管理，支持：
- 多模型提供商切换（OpenAI/Anthropic）
- 环境变量加载
- 路径配置
- 阈值参数

用法:
    from config import MODEL_PROVIDER, MODEL_NAME, WORKSPACE_DIR
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import os
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# 环境变量加载
# ---------------------------------------------------------------------------

# 从项目根目录加载 .env
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH, override=True)

# ---------------------------------------------------------------------------
# 模型配置
# ---------------------------------------------------------------------------

MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "openai")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1-mini")

# ---------------------------------------------------------------------------
# Embedding 配置（阿里云 Qwen）
# ---------------------------------------------------------------------------

DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v4")
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")  # 必须在 .env 中设置

# ---------------------------------------------------------------------------
# 路径配置
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
WORKSPACE_DIR = PROJECT_ROOT / "workspace"
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / os.getenv("DB_PATH", "agent.db")

# ---------------------------------------------------------------------------
# 阈值配置
# ---------------------------------------------------------------------------

CONTEXT_SAFE_LIMIT = int(os.getenv("CONTEXT_SAFE_LIMIT", "180000"))
MAX_TOOL_OUTPUT = int(os.getenv("MAX_TOOL_OUTPUT", "50000"))
MAX_OVERFLOW_COMPACTION = 3

# ---------------------------------------------------------------------------
# Scheduler 配置
# ---------------------------------------------------------------------------

HEARTBEAT_INTERVAL = int(os.getenv("HEARTBEAT_INTERVAL", "1800"))

# ---------------------------------------------------------------------------
# Concurrency 配置
# ---------------------------------------------------------------------------

MAX_LANES = int(os.getenv("MAX_LANES", "10"))
QUEUE_TIMEOUT = int(os.getenv("QUEUE_TIMEOUT", "30"))

# ---------------------------------------------------------------------------
# ANSI 颜色（终端输出）
# ---------------------------------------------------------------------------

CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"


def safe_print(text: str) -> str:
    """安全打印文本，替换无法编码的字符"""
    # Windows GBK 编码无法处理的字符
    replacements = {
        '\u2713': '[OK]',  # ✓
        '\u2717': '[X]',   # ✗
        '\u26a0': '[!]',   # ⚠
        '\u2714': '[OK]',
    }
    
    # 替换已知特殊字符
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    
    # 移除其他 emoji 和特殊 Unicode 字符（保留基本中文）
    safe_chars = []
    for char in text:
        try:
            # 尝试 GBK 编码
            char.encode('gbk')
            safe_chars.append(char)
        except UnicodeEncodeError:
            # 无法编码，跳过或替换
            # 常见 emoji 范围
            if 0x1F600 <= ord(char) <= 0x1F64F:  # 表情符号
                safe_chars.append('[emoji]')
            elif 0x1F300 <= ord(char) <= 0x1F5FF:  # 符号和象形文字
                safe_chars.append('[emoji]')
            elif 0x2600 <= ord(char) <= 0x26FF:  # 杂项符号
                safe_chars.append('[sym]')
            else:
                # 其他字符直接跳过
                pass
    
    return ''.join(safe_chars)


def print_info(text: str) -> None:
    """打印信息（灰色）"""
    print(f"{DIM}{safe_print(text)}{RESET}")


def print_success(text: str) -> None:
    """打印成功（绿色）"""
    print(f"{GREEN}{safe_print(text)}{RESET}")


def print_warning(text: str) -> None:
    """打印警告（黄色）"""
    print(f"{YELLOW}{safe_print(text)}{RESET}")


def print_error(text: str) -> None:
    """打印错误（红色）"""
    print(f"{RED}{safe_print(text)}{RESET}")


def print_assistant(text: str) -> None:
    """打印 Assistant 消息（绿色加粗）"""
    print(f"\n{GREEN}{BOLD}Assistant:{RESET} {safe_print(text)}\n")


# ---------------------------------------------------------------------------
# 初始化检查
# ---------------------------------------------------------------------------

def ensure_directories() -> None:
    """确保必要目录存在"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)


# 启动时自动检查
ensure_directories()