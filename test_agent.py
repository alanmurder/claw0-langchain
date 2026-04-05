"""
Simple Agent Test - Test actual agent invocation with GLM-5
"""

import sys
import io

# Set stdout encoding to UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from dotenv import load_dotenv
load_dotenv('.env', override=True)

from langchain.messages import HumanMessage
from agent.core import build_agent, init_model
from agent.tools import create_demo_tools
from persistence.checkpointer import create_checkpointer
from persistence.store import create_memory_store
from middleware.prompt_assembler import PromptAssemblerMiddleware
from middleware.logging import LoggingMiddleware
from config import WORKSPACE_DIR, DB_PATH

print("=" * 60)
print("Simple Agent Test - GLM-5")
print("=" * 60)

def test_agent():
    # 1. Initialize components
    print("\n1. Initializing components...")
    
    # Persistence
    checkpointer = create_checkpointer(DB_PATH)
    store = create_memory_store(with_semantic_search=False)
    print("   Checkpointer and Store initialized")
    
    # Middleware
    middleware = [
        PromptAssemblerMiddleware(WORKSPACE_DIR),
        LoggingMiddleware(verbose=True),
    ]
    print("   Middleware initialized")
    
    # Tools
    tools = create_demo_tools()
    print(f"   Tools: {[t.name for t in tools]}")
    
    # 2. Build agent
    print("\n2. Building agent...")
    agent = build_agent(
        checkpointer=checkpointer,
        store=store,
        middleware=middleware,
        tools=tools,
    )
    print("   Agent built successfully!")
    
    # 3. Test simple invocation
    print("\n3. Testing simple invocation...")
    config = {"configurable": {"thread_id": "test-session-001"}}
    
    try:
        result = agent.invoke(
            {"messages": [HumanMessage("你好，请介绍一下你自己")]},
            config=config,
        )
        
        print("\n" + "=" * 60)
        print("Agent Response:")
        print("=" * 60)
        last_message = result["messages"][-1]
        print(last_message.content)
        print("=" * 60)
        
        print("\nTest completed successfully!")
        
    except Exception as e:
        print(f"\nError during invocation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_agent()