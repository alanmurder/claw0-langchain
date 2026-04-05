# claw0-langchain

**基于 LangChain v1 的生产级 AI Agent Gateway 实现**

本项目将 claw0 教学项目的所有核心特性用 LangChain 最新版本（v1）重新实现，展示如何使用 `create_agent`、Middleware 系统、Checkpointer 和 Memory Store 构建完整的 Agent Gateway。

> **已验证环境**: LangChain 1.2.15 + LangGraph 1.1.6 + GLM-5 + Qwen Embedding

---

## ✨ 核心特性

### 🎯 完整功能列表

| 特性 | 说明 | 状态 |
|------|------|------|
| **Session 持久化** | SQLite 会话存储，支持历史恢复 | ✅ |
| **会话管理** | 多会话切换、列表查看、状态管理 | ✅ |
| **Memory Store** | 跨会话长期记忆 + Qwen 语义搜索 | ✅ |
| **工具系统** | 6个内置工具，支持自定义扩展 | ✅ |
| **8层 Prompt 组装** | 动态组装系统提示 | ✅ |
| **3层 Retry** | Auth rotation → Overflow → Tool retry | ✅ |
| **Context Guard** | Token 检测与自动压缩 | ✅ |
| **Channels** | 多渠道接入（CLI/Telegram/Feishu） | ✅ |
| **Gateway Routing** | 绑定表路由管理 | ✅ |
| **Heartbeat** | 定时主动行为 | ✅ |
| **Cron Scheduler** | 定时任务调度 | ✅ |
| **Named Lanes** | 并发管理 + FIFO 队列 | ✅ |
| **交互模式** | 命令行交互式对话 | ✅ |

### 🆕 最新更新

#### v1.0.0

- ✅ **会话管理功能** - 支持多会话切换和管理
  - `/sessions` 列出所有会话
  - `/switch <id>` 切换会话
  - `/new` 创建新会话
  - `/status` 查看会话状态
  
- ✅ **阿里云 Qwen Embedding** - 语义搜索优化
  - 使用 text-embedding-v4 模型
  - 支持跨会话记忆检索
  
- ✅ **完整交互模式** - 命令行交互式对话
  - 支持自然语言对话
  - 支持工具调用
  - 支持会话管理

---

## 📁 项目结构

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

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 到 `.env` 并配置：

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

### 3. 运行演示模式

```bash
python main.py
```

演示所有特性：
- ✅ Session 持久化
- ✅ 工具调用
- ✅ Memory Store
- ✅ 多 Channel 接入
- ✅ Gateway Routing
- ✅ Scheduler
- ✅ Named Lane 并发

### 4. 运行交互模式

```bash
python main.py --interactive
# 或
python main.py -i
```

---

## 💬 交互模式

### 可用命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `/help` | 显示帮助信息 | `/help` |
| `/clear` | 清除当前会话历史 | `/clear` |
| `/new` | 创建新会话 | `/new` |
| `/sessions` | 列出所有会话 | `/sessions` |
| `/switch <id>` | 切换到指定会话 | `/switch project-a` |
| `/tools` | 显示可用工具 | `/tools` |
| `/status` | 显示会话状态 | `/status` |
| `/exit` | 退出程序 | `/exit` |

### 使用示例

#### 基本对话

```
You [interactive]: 你好，请介绍一下你自己
Assistant: 你好！我是 claw0-langchain Agent，一个基于 LangChain v1 的智能助手...
```

#### 工具调用

```
You [interactive]: 东京的天气怎么样？
[Tool Call: get_weather]
Args: {'location': '东京'}
Result: 东京今日天气晴，温度 22°C
Assistant: 根据查询结果，东京当前天气晴朗...
```

#### 会话管理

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

## 📚 详细文档
- **[FEATURES.md](FEATURES.md)** - 功能详细文档

---

## 🧪 测试验证

### 已验证的测试结果

| 测试项 | 状态 | 详情 |
|-------|------|------|
| 模块导入 | ✅ 通过 | 所有模块正常加载 |
| 模型初始化 | ✅ 通过 | GLM-5 初始化成功 |
| Embedding 初始化 | ✅ 通过 | Qwen text-embedding-v4 |
| 基本对话 | ✅ 通过 | Token: ~2500, 耗时: ~8s |
| 工具调用 | ✅ 通过 | get_weather, search_web 等 |
| Session 持久化 | ✅ 通过 | SQLite Checkpointer |
| Memory Store | ✅ 通过 | 语义搜索正常 |
| 会话管理 | ✅ 通过 | 列出/切换会话 |
| 交互模式 | ✅ 通过 | 所有命令正常 |
| NumPy 加速 | ✅ 通过 | 向量运算优化 |

---

## ⚙️ 配置说明

### 模型配置

#### 智谱 GLM-5（已配置）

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

### Embedding 配置

#### 阿里云 Qwen（已配置）

```bash
DASHSCOPE_API_KEY=sk-xxxxx
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_MODEL=text-embedding-v4
```

### Workspace 配置

编辑 `workspace/` 目录下的文件自定义 Agent：

| 文件 | 说明 |
|------|------|
| `SOUL.md` | Agent 性格和语气 |
| `IDENTITY.md` | 身份信息 |
| `TOOLS.md` | 工具描述 |
| `USER.md` | 用户画像 |
| `MEMORY.md` | 长期记忆格式 |
| `HEARTBEAT.md` | 主动行为配置 |
| `CRON.json` | 定时任务列表 |

---

## 📖 核心概念

### Middleware 系统

LangChain v1 的核心特性，通过 hooks 拦截 Agent 执行流程：

```python
# Node-style hooks（顺序执行）
@before_model    # 模型调用前
@after_model     # 模型响应后

# Wrap-style hooks（嵌套执行）
@wrap_model_call # 包装模型调用（重试、fallback）
```

### Checkpointer

LangGraph 内置的持久化系统，自动保存每步执行状态：

```python
from langgraph.checkpoint.sqlite import SqliteSaver

checkpointer = SqliteSaver(conn)
agent = create_agent(model, tools, checkpointer=checkpointer)

# 使用 thread_id 维护会话
agent.invoke(
    {"messages": [...]},
    config={"configurable": {"thread_id": "user-123"}}
)
```

### Memory Store

跨会话的长期记忆，支持语义搜索：

```python
from langgraph.store.memory import InMemoryStore
from langchain_openai import OpenAIEmbeddings

# 使用 Qwen Embedding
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

# 存储记忆
store.put(("user-123", "memories"), "mem-1", {"content": "用户喜欢 Python"})

# 语义搜索
results = store.search(("user-123", "memories"), query="编程语言偏好")
```

---

## 🔧 与 claw0 的对比

| claw0 特性 | claw0 实现 | claw0-langchain 实现 |
|-----------|-----------|---------------------|
| Agent Loop | `while True` + `stop_reason` | `create_agent` 自动管理 |
| Tools | Schema dict + handler map | `@tool` decorator |
| Session | JSONL append-on-write | `SqliteSaver` Checkpointer |
| Session Management | 手动管理 | `/sessions` `/switch` 命令 |
| Context Guard | 手动检测 + 压缩 | 自定义 middleware |
| Memory Store | 自定义实现 | LangGraph InMemoryStore + Qwen Embedding |
| Channels | 自定义 Channel 类 | 保留相同架构 |
| Gateway | BindingTable dict | 保留相同架构 |
| Intelligence | 8层文件读取 | `wrap_model_call` middleware |
| Heartbeat | Timer thread | asyncio.create_task |
| Resilience | 3层 retry onion | `wrap_model_call` middleware |
| Concurrency | Named lanes + FIFO | 保留相同架构 |

---

## 📦 依赖版本

```txt
# LangChain v1 core (最新版本)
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

## 📖 学习路径

建议按以下顺序阅读代码：

1. **config.py** - 了解全局配置
2. **agent/core.py** - Agent 创建流程
3. **agent/tools.py** - 工具定义示例
4. **persistence/checkpointer.py** - Session 持久化 + 会话管理
5. **persistence/store.py** - Memory Store 实现
6. **middleware/prompt_assembler.py** - 8层提示组装
7. **middleware/resilience.py** - 3层重试机制
8. **middleware/context_guard.py** - Context overflow 检测
9. **channels/** - Channel 适配
10. **gateway/** - 路由逻辑
11. **scheduler/** - 定时调度
12. **concurrency/** - 并发管理
13. **main.py** - 主入口和交互模式

---

## 🛠️ 开发说明

### 添加新工具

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

### 添加新中间件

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

## 🎯 最佳实践

### 1. 会话管理

```
# 为不同项目创建独立会话
/switch project-a
/switch project-b

# 查看所有会话
/sessions
```

### 2. 长期记忆

Agent 会自动记住用户偏好：

```
User: 我喜欢使用 Python 编程
Agent: 好的，我记住了你喜欢 Python！

# 下次对话
User: 推荐一门编程语言
Agent: 根据你的偏好，推荐继续深入学习 Python...
```

### 3. 上下文管理

- Context Guard 自动检测 token 数量
- 超过阈值自动压缩历史
- 防止 API 调用失败

---

## 📄 许可证

本项目作为 claw0 教学项目的 LangChain v1 实现参考，遵循相同的开源精神。

---

## 🙏 致谢

- **claw0** - 原始教学项目架构设计
- **LangChain** - v1 版本的 Agent 和 Middleware 系统
- **LangGraph** - Checkpointer 和 Memory Store 实现

---
---

**版本**: 1.0.0  
**作者**: huangkai github(alanmurder)