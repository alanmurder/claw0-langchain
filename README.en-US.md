

# claw0-langchain

**Production-Grade AI Agent Gateway Implementation Based on LangChain v1**

This project reimplements all core features of the claw0 tutorial project using the latest version of LangChain (v1), demonstrating how to build a complete Agent Gateway using `create_agent`, the Middleware system, Checkpointer, and Memory Store.

> **Verified Environment**: LangChain 1.2.15 + LangGraph 1.1.6 + GLM-5 + Qwen Embedding

---

## ✨ Core Features

### 🎯 Full Feature List

| Feature | Description | Status |
|------|------|------|
| **Session Persistence** | SQLite session storage, supports history restoration | ✅ |
| **Session Management** | Multi-session switching, list view, state management | ✅ |
| **Memory Store** | Cross-session long-term memory + Qwen semantic search | ✅ |
| **Tool System** | 6 built-in tools, supports custom extensions | ✅ |
| **8-Layer Prompt Assembly** | Dynamic system prompt assembly | ✅ |
| **3-Layer Retry** | Auth rotation → Overflow → Tool retry | ✅ |
| **Context Guard** | Token detection and automatic compression | ✅ |
| **Channels** | Multi-channel access (CLI/Telegram/Feishu) | ✅ |
| **Gateway Routing** | Binding table routing management | ✅ |
| **Heartbeat** | Scheduled proactive actions | ✅ |
| **Cron Scheduler** | Scheduled task scheduling | ✅ |
| **Named Lanes** | Concurrency management + FIFO queue | ✅ |
| **Interactive Mode** | Command-line interactive conversation | ✅ |

### 🆕 Latest Updates

#### v1.0.0

- ✅ **Session Management** - Supports multi-session switching and management
  - `/sessions` lists all sessions
  - `/switch <id>` switches session
  - `/new` creates a new session
  - `/status` views session status
  
- ✅ **Alibaba Cloud Qwen Embedding** - Optimized semantic search
  - Uses text-embedding-v4 model
  - Supports cross-session memory retrieval
  
- ✅ **Full Interactive Mode** - Command-line interactive conversation
  - Supports natural language conversation
  - Supports tool calls
  - Supports session management

---

## 📁 Project Structure

```
claw0-langchain/
├── .env                        # 环境配置
├── .env.example                # 环境变量模板
├── requirements.txt            # Python 依赖
├── config.py                   # 全局配置
├── main.py                     # 主入口（演示+交互模式）
│
├── agent/                      # Agent 核心
│   ├── core.py                 # Agent 创建和配置
│   ├── state.py                # AgentState 定义
│   └── tools.py                # 6个演示工具
│
├── middleware/                 # 自定义中间件
│   ├── prompt_assembler.py     # 8层系统提示组装
│   ├── resilience.py           # 3层重试机制
│   ├── context_guard.py        # Context overflow 检测
│   ├── memory_manager.py       # Memory Store 操作
│   └── logging.py              # 日志与监控
│
├── persistence/                # 持久化层
│   ├── checkpointer.py         # Session 持久化 + 会话管理
│   └── store.py                # Memory Store (Qwen Embedding)
│
├── channels/                   # Channel 适配层
│   ├── base.py                 # Channel 抽象基类
│   ├── cli.py                  # CLI Channel
│   └── mock.py                 # 模拟 Telegram/Feishu
│
├── gateway/                    # Gateway 路由层
│   ├── binding_table.py        # 绑定表
│   ├── agent_manager.py        # Agent 实例管理
│   └── router.py               # 消息路由
│
├── scheduler/                  # 调度层
│   ├── heartbeat.py            # Heartbeat 定时触发
│   ├── cron.py                 # Cron 调度
│   └── proactive.py            # 主动行为执行
│
├── concurrency/                # 并发管理层
│   ├── lane_manager.py         # Named Lane 管理
│   ├── lane_queue.py           # FIFO 队列
│   └── command_queue.py        # Command 队列
│
├── workspace/                  # Agent 工作空间
│   ├── SOUL.md                 # Agent 性格定义
│   ├── IDENTITY.md             # 身份信息
│   ├── TOOLS.md                # 工具描述
│   ├── USER.md                 # 用户画像
│   ├── MEMORY.md               # 长期记忆存储
│   ├── HEARTBEAT.md            # 主动行为配置
│   ├── CRON.json               # Cron 任务配置
│   └── BOOTSTRAP.md            # 系统提示片段
│
├── data/                       # 数据存储目录
│   └── agent.db                # SQLite 数据库
│
└── docs/                       # 文档目录
    ├── USAGE.md                # 使用指南
    ├── SESSION_MANAGEMENT.md   # 会话管理说明
    └── FEATURES.md             # 功能详细文档
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# 模型配置 - 智谱 GLM-5
MODEL_PROVIDER=openai
MODEL_NAME=glm-5
OPENAI_API_KEY=sk-sp-xxxxx
OPENAI_BASE_URL=https://coding.dashscope.aliyuncs.com/v1

# Embedding 配置 - 阿里云 Qwen
DASHSCOPE_API_KEY=sk-xxxxx
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_MODEL=text-embedding-v4
```

### 3. Run Demo Mode

```bash
python main.py
```

Demonstrates all features:
- ✅ Session Persistence
- ✅ Tool Calls
- ✅ Memory Store
- ✅ Multi-Channel Access
- ✅ Gateway Routing
- ✅ Scheduler
- ✅ Named Lane Concurrency

### 4. Run Interactive Mode

```bash
python main.py --interactive
# or
python main.py -i
```

---

## 💬 Interactive Mode

### Available Commands

| Command | Description | Example |
|------|------|------|
| `/help` | Display help information | `/help` |
| `/clear` | Clear current session history | `/clear` |
| `/new` | Create a new session | `/new` |
| `/sessions` | List all sessions | `/sessions` |
| `/switch <id>` | Switch to a specified session | `/switch project-a` |
| `/tools` | Display available tools | `/tools` |
| `/status` | Display session status | `/status` |
| `/exit` | Exit the program | `/exit` |

### Usage Examples

#### Basic Conversation

```
You [interactive]: 你好，请介绍一下你自己
Assistant: 你好！我是 claw0-langchain Agent，一个基于 LangChain v1 的智能助手...
```

#### Tool Call

```
You [interactive]: 东京的天气怎么样？
[Tool Call: get_weather]
Args: {'location': '东京'}
Result: 东京今日天气晴，温度 22°C
Assistant: 根据查询结果，东京当前天气晴朗...
```

#### Session Management

```
You [interactive]: /sessions
============================================================
所有会话:
  共 3 个会话:

  1. session-abc123
     检查点: 2, 最后更新: 2026-04-05 17:15:30

  2. interactive [当前]
     检查点: 5, 最后更新: 2026-04-05 17:10:20
============================================================

You [interactive]: /switch session-abc123
[OK] 已切换到会话: session-abc123

You [session-abc123]: 继续之前的对话
Assistant: 好的，我们之前讨论到...
```

---

## 📚 Detailed Documentation
- **[FEATURES.md](FEATURES.md)** - Detailed feature documentation

---

## 🧪 Test Verification

### Verified Test Results

| Test Item | Status | Details |
|-------|------|------|
| Module Import | ✅ Passed | All modules loaded normally |
| Model Initialization | ✅ Passed | GLM-5 initialized successfully |
| Embedding Initialization | ✅ Passed | Qwen text-embedding-v4 |
| Basic Conversation | ✅ Passed | Tokens: ~2500, Duration: ~8s |
| Tool Call | ✅ Passed | get_weather, search_web, etc. |
| Session Persistence | ✅ Passed | SQLite Checkpointer |
| Memory Store | ✅ Passed | Semantic search working normally |
| Session Management | ✅ Passed | List/Switch sessions working |
| Interactive Mode | ✅ Passed | All commands working normally |
| NumPy Acceleration | ✅ Passed | Vector operation optimization |

---

## ⚙️ Configuration Guide

### Model Configuration

#### Zhipu GLM-5 (Configured)

```bash
MODEL_PROVIDER=openai
MODEL_NAME=glm-5
OPENAI_API_KEY=sk-sp-xxxxx
OPENAI_BASE_URL=https://coding.dashscope.aliyuncs.com/v1
```

#### OpenAI GPT-4

```bash
MODEL_PROVIDER=openai
MODEL_NAME=gpt-4o
OPENAI_API_KEY=sk-xxxxx
```

#### Anthropic Claude

```bash
MODEL_PROVIDER=anthropic
MODEL_NAME=claude-sonnet-4-5
ANTHROPIC_API_KEY=sk-ant-xxxxx
```

### Embedding Configuration

#### Alibaba Cloud Qwen (Configured)

```bash
DASHSCOPE_API_KEY=sk-xxxxx
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_MODEL=text-embedding-v4
```

### Workspace Configuration

Edit files in the `workspace/` directory to customize the Agent:

| File | Description |
|------|------|
| `SOUL.md` | Agent personality and tone |
| `IDENTITY.md` | Identity information |
| `TOOLS.md` | Tool descriptions |
| `USER.md` | User profile |
| `MEMORY.md` | Long-term memory format |
| `HEARTBEAT.md` | Proactive action configuration |
| `CRON.json` | Scheduled task list |

---

## 📖 Core Concepts

### Middleware System

A core feature of LangChain v1, intercepting the Agent execution flow via hooks:

```python
# Node-style hooks (sequential execution)
@before_model    # Before model call
@after_model     # After model response

# Wrap-style hooks (nested execution)
@wrap_model_call # Wrap model call (retry, fallback)
```

### Checkpointer

LangGraph's built-in persistence system, automatically saves the state of each execution step:

```python
from langgraph.checkpoint.sqlite import SqliteSaver

checkpointer = SqliteSaver(conn)
agent = create_agent(model, tools, checkpointer=checkpointer)

# Maintain sessions using thread_id
agent.invoke(
    {"messages": [...]},
    config={"configurable": {"thread_id": "user-123"}}
)
```

### Memory Store

Cross-session long-term memory with semantic search support:

```python
from langgraph.store.memory import InMemoryStore
from langchain_openai import OpenAIEmbeddings

# Using Qwen Embedding
embed = OpenAIEmbeddings(
    model="text-embedding-v4",
    api_key=DASHSCOPE_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    check_embedding_ctx_length=False,
    chunk_size=10,
)

store = InMemoryStore(
    index={
        "embed": embed,
        "dims": 1024,
        "fields": ["$"]
    }
)

# Store memory
store.put(("user-123", "memories"), "mem-1", {"content": "用户喜欢 Python"})

# Semantic search
results = store.search(("user-123", "memories"), query="编程语言偏好")
```

---

## 🔧 Comparison with claw0

| claw0 Feature | claw0 Implementation | claw0-langchain Implementation |
|-----------|-----------|---------------------|
| Agent Loop | `while True` + `stop_reason` | `create_agent` auto-management |
| Tools | Schema dict + handler map | `@tool` decorator |
| Session | JSONL append-on-write | `SqliteSaver` Checkpointer |
| Session Management | Manual management | `/sessions` `/switch` commands |
| Context Guard | Manual detection + compression | Custom middleware |
| Memory Store | Custom implementation | LangGraph InMemoryStore + Qwen Embedding |
| Channels | Custom Channel class | Same architecture retained |
| Gateway | BindingTable dict | Same architecture retained |
| Intelligence | 8-layer file reading | `wrap_model_call` middleware |
| Heartbeat | Timer thread | asyncio.create_task |
| Resilience | 3-layer retry onion | `wrap_model_call` middleware |
| Concurrency | Named lanes + FIFO | Same architecture retained |

---

## 📦 Dependency Versions

```txt
# LangChain v1 core (latest version)
langchain>=1.2.15
langgraph>=1.1.6

# Model providers
langchain-openai>=1.1.12
langchain-anthropic>=1.4.0

# Persistence
langgraph-checkpoint-sqlite>=3.0.0
aiosqlite>=0.22.0

# Vector operations (for Memory Store)
numpy>=1.26.0

# Tools
python-dotenv>=1.0.0
croniter>=2.0.0

# Type support
typing-extensions>=4.0.0
```

---

## 📖 Learning Path

It is recommended to read the code in the following order:

1. **config.py** - Understand global configuration
2. **agent/core.py** - Agent creation flow
3. **agent/tools.py** - Tool definition examples
4. **persistence/checkpointer.py** - Session persistence + session management
5. **persistence/store.py** - Memory Store implementation
6. **middleware/prompt_assembler.py** - 8-layer prompt assembly
7. **middleware/resilience.py** - 3-layer retry mechanism
8. **middleware/context_guard.py** - Context overflow detection
9. **channels/** - Channel adaptation
10. **gateway/** - Routing logic
11. **scheduler/** - Scheduled tasks
12. **concurrency/** - Concurrency management
13. **main.py** - Main entry point and interactive mode

---

## 🛠️ Development Notes

### Adding a New Tool

```python
from langchain.tools import tool

@tool
def my_custom_tool(query: str) -> str:
    """工具描述
    
    Args:
        query: 查询参数
    
    Returns:
        返回结果
    """
    # 实现逻辑
    return "结果"
```

### Adding a New Middleware

```python
from langchain.agents.middleware import AgentMiddleware

class MyMiddleware(AgentMiddleware):
    def before_model(self, state, runtime):
        # 模型调用前的逻辑
        return None
    
    def after_model(self, state, runtime):
        # 模型响应后的逻辑
        return None
    
    def wrap_model_call(self, request, handler):
        # 包装模型调用
        return handler(request)
```

---

## 🎯 Best Practices

### 1. Session Management

```
# Create independent sessions for different projects
/switch project-a
/switch project-b

# View all sessions
/sessions
```

### 2. Long-term Memory

The Agent will automatically remember user preferences:

```
User: 我喜欢使用 Python 编程
Agent: 好的，我记住了你喜欢 Python！

# Next conversation
User: 推荐一门编程语言
Agent: 根据你的偏好，推荐继续深入学习 Python...
```

### 3. Context Management

- Context Guard automatically detects token counts
- Automatically compresses history when exceeding thresholds
- Prevents API call failures

---

## 📄 License

This project, as a LangChain v1 implementation reference for the claw0 tutorial project, follows the same open-source spirit.

---

## 🙏 Acknowledgments

- **claw0** - Original tutorial project architecture design
- **LangChain** - v1 Agent and Middleware system
- **LangGraph** - Checkpointer and Memory Store implementation

---
---

**Version**: 1.0.0  
**Author**: huangkai github(alanmurder)
