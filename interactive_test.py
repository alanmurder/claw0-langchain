"""
Interactive Agent Test - 与 Agent 进行交互式对话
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
print("Interactive Agent Test - GLM-5")
print("=" * 60)
print("Commands: 'quit' to exit, 'clear' to clear history")
print("=" * 60)

def main():
    # 1. Initialize components
    print("\nInitializing agent...")
    
    checkpointer = create_checkpointer(DB_PATH)
    store = create_memory_store(with_semantic_search=False)
    
    middleware = [
        PromptAssemblerMiddleware(WORKSPACE_DIR),
        LoggingMiddleware(verbose=False),  # 减少日志输出
    ]
    
    tools = create_demo_tools()
    
    agent = build_agent(
        checkpointer=checkpointer,
        store=store,
        middleware=middleware,
        tools=tools,
    )
    
    print(f"{GREEN}Agent initialized!{RESET}\n")
    
    # Session ID
    session_id = "interactive-session"
    config = {"configurable": {"thread_id": session_id}}
    
    print(f"{CYAN}Start chatting with the agent (type 'quit' to exit):{RESET}\n")
    
    while True:
        try:
            # Get user input
            user_input = input(f"{BOLD}You:{RESET} ").strip()
            
            if not user_input:
                continue
            
            # Check commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                print(f"\n{GREEN}Goodbye!{RESET}")
                break
            
            if user_input.lower() == 'clear':
                # Clear session by using new thread_id
                session_id = f"interactive-session-{len(session_id)}"
                config = {"configurable": {"thread_id": session_id}}
                print(f"{GREEN}Conversation cleared!{RESET}\n")
                continue
            
            # Call agent
            print(f"\n{CYAN}Agent is thinking...{RESET}")
            
            result = agent.invoke(
                {"messages": [HumanMessage(user_input)]},
                config=config,
            )
            
            # Get response
            last_message = result["messages"][-1]
            response = last_message.content if hasattr(last_message, 'content') else str(last_message)
            
            print(f"\n{GREEN}{BOLD}Agent:{RESET} {response}\n")
            
        except KeyboardInterrupt:
            print(f"\n\n{GREEN}Goodbye!{RESET}")
            break
        except Exception as e:
            print(f"\n{CYAN}Error: {e}{RESET}\n")
            continue

if __name__ == "__main__":
    main()