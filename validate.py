"""
Quick validation script for claw0-langchain
Tests core functionality without requiring API keys
"""

import sys
import io
import gc

# Set stdout encoding to UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("claw0-langchain Validation Script")
print("=" * 60)

# 1. Test imports
print("\n1. Testing imports...")
from agent import build_agent, create_demo_tools
from middleware import PromptAssemblerMiddleware
from persistence import create_checkpointer, create_memory_store, SessionManager
from channels import CLIChannel
from gateway import BindingTable, AgentManager, Gateway
from scheduler import HeartbeatRunner, CronService
from concurrency import LaneManager
print("   All imports OK!")

# 2. Test tools
print("\n2. Testing tools...")
tools = create_demo_tools()
print(f"   Created {len(tools)} tools: {[t.name for t in tools]}")

# 3. Test persistence
print("\n3. Testing persistence...")
from pathlib import Path
test_db = Path("data/test_validation.db")
checkpointer = create_checkpointer(test_db)
print(f"   Checkpointer created: {type(checkpointer).__name__}")

store = create_memory_store(with_semantic_search=False)
print(f"   Memory Store created: {type(store).__name__}")

session_mgr = SessionManager()
print(f"   Session Manager created")

# 4. Test middleware
print("\n4. Testing middleware...")
from config import WORKSPACE_DIR
prompt_mw = PromptAssemblerMiddleware(WORKSPACE_DIR)
print(f"   PromptAssemblerMiddleware created")

# Test prompt assembly
prompt = prompt_mw._assemble_layers()
print(f"   Assembled prompt: {len(prompt)} chars")

# 5. Test channels
print("\n5. Testing channels...")
cli = CLIChannel()
print(f"   CLI Channel: {cli.channel_name}")

from channels.mock import MockTelegramChannel
telegram = MockTelegramChannel()
telegram.push_message("user-001", "Test message")
print(f"   Mock Telegram: message pushed")

# 6. Test gateway
print("\n6. Testing gateway...")
binding_table = BindingTable()
agent_manager = AgentManager()
lane_manager = LaneManager()
gateway = Gateway(binding_table, agent_manager, lane_manager)
print(f"   Gateway created")

# Test binding
gateway.bind("cli", "user-001", None, "thread-001", "lane-0", "agent-001")
entry = gateway.lookup("cli", "user-001")
print(f"   Binding created: thread={entry.thread_id}")

# 7. Test concurrency
print("\n7. Testing concurrency...")
lane_manager.create_lane("lane-0")
lane = lane_manager.get_lane("lane-0")
lane.enqueue_sync({"type": "test"})
print(f"   Lane queue size: {lane.queue_size()}")

# 8. Test scheduler
print("\n8. Testing scheduler...")
heartbeat = HeartbeatRunner(interval=60)
config = heartbeat.load_config()
print(f"   Heartbeat config loaded: {len(config.get('tasks', []))} tasks")

cron = CronService()
tasks = cron.get_tasks()
print(f"   Cron tasks loaded: {len(tasks)} tasks")

# 9. Test model initialization
print("\n9. Testing model initialization...")
from dotenv import load_dotenv
load_dotenv('.env', override=True)
from agent.core import init_model
model = init_model()
print(f"   Model initialized: {type(model).__name__}")
print(f"   Model name: {model.model_name}")

# 10. Cleanup
print("\n10. Cleanup...")
# Close checkpointer connection
if hasattr(checkpointer, 'conn') and checkpointer.conn:
    checkpointer.conn.close()
    print("   Checkpointer connection closed")

# Force garbage collection to release file handles
del checkpointer
gc.collect()

# Try to remove test database
try:
    if test_db.exists():
        test_db.unlink()
        print(f"   Removed test database")
    else:
        print("   Test database already cleaned")
except PermissionError:
    print("   Note: Test database locked (SQLite connection may still be active)")
    print("   This is normal and the file will be cleaned on next run")

print("\n" + "=" * 60)
print("All validation tests passed!")
print("=" * 60)
print("\nConfiguration:")
print("  - Model: glm-5")
print("  - Base URL: https://coding.dashscope.aliyuncs.com/v1")
print("\nNext steps:")
print("  Run: python main.py")
print("=" * 60)