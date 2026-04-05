@echo off
chcp 65001 >nul
echo ============================================================
echo claw0-langchain 测试菜单
echo ============================================================
echo.
echo 请选择测试模式:
echo.
echo   1. 快速验证       - 验证所有模块加载
echo   2. Agent 测试     - 测试基本对话
echo   3. 工具测试       - 测试工具调用
echo   4. 交互式测试     - 与 Agent 持续对话
echo   5. 完整演示       - 运行 main.py
echo   0. 退出
echo.
echo ============================================================
set /p choice="请输入选项 (0-5): "

if "%choice%"=="1" (
    echo.
    echo 运行快速验证...
    .\venv\Scripts\python.exe validate.py
) else if "%choice%"=="2" (
    echo.
    echo 运行 Agent 测试...
    .\venv\Scripts\python.exe test_agent.py
) else if "%choice%"=="3" (
    echo.
    echo 运行工具测试...
    .\venv\Scripts\python.exe tool_test.py
) else if "%choice%"=="4" (
    echo.
    echo 运行交互式测试...
    .\venv\Scripts\python.exe interactive_test.py
) else if "%choice%"=="5" (
    echo.
    echo 运行完整演示...
    .\venv\Scripts\python.exe main.py
) else if "%choice%"=="0" (
    echo.
    echo 再见!
    exit /b 0
) else (
    echo.
    echo 无效选项，请重新运行脚本
)

echo.
pause