"""
Tool Test - 测试 Agent 工具调用能力
"""

import sys
import io

# Set stdout encoding to UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from dotenv import load_dotenv
load_dotenv('.env', override=True)

from langchain.messages import HumanMessage
from agent.core import build_agent
from agent.tools import create_demo_tools
from persistence.checkpointer import create_checkpointer
from persistence.store import create_memory_store
from middleware.prompt_assembler import PromptAssemblerMiddleware
from middleware.logging import LoggingMiddleware
from config import WORKSPACE_DIR, DB_PATH, GREEN, RESET, CYAN, BOLD

print("=" * 60)
print("Tool Test - 测试 Agent 工具调用")
print("=" * 60)

def test_tool(agent, config, prompt, description):
    """测试单个工具调用"""
    print(f"\n{CYAN}测试: {description}{RESET}")
    print(f"提示: {prompt}")
    print("-" * 40)
    
    try:
        result = agent.invoke(
            {"messages": [HumanMessage(prompt)]},
            config=config,
        )
        
        last_message = result["messages"][-1]
        response = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        print(f"{GREEN}响应:{RESET}")
        print(response[:500] + "..." if len(response) > 500 else response)
        
    except Exception as e:
        print(f"错误: {e}")

def main():
    # Initialize
    print("\n初始化 Agent...")
    
    checkpointer = create_checkpointer(DB_PATH)
    store = create_memory_store(with_semantic_search=False)
    
    middleware = [
        PromptAssemblerMiddleware(WORKSPACE_DIR),
        LoggingMiddleware(verbose=True),
    ]
    
    tools = create_demo_tools()
    agent = build_agent(
        checkpointer=checkpointer,
        store=store,
        middleware=middleware,
        tools=tools,
    )
    
    print(f"{GREEN}Agent 初始化完成!{RESET}\n")
    print("=" * 60)
    
    # Test cases
    test_cases = [
        ("现在东京的天气怎么样？", "天气查询工具"),
        ("现在几点了？", "时间工具"),
        ("列出 workspace 目录下的文件", "文件列表工具"),
    ]
    
    for i, (prompt, description) in enumerate(test_cases, 1):
        config = {"configurable": {"thread_id": f"tool-test-{i}"}}
        test_tool(agent, config, prompt, description)
        print("\n" + "=" * 60)
    
    print(f"\n{GREEN}所有测试完成!{RESET}")

if __name__ == "__main__":
    main()