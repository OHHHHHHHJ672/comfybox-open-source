@echo off
setlocal
:: [关键] 切换控制台代码页为 UTF-8，解决乱码问题
chcp 65001 >nul

title ComfyUI Client 修复与启动工具

set "VENV_DIR=venv"
set "MAIN_SCRIPT=main.pyw"

echo ========================================================
echo [1/3] 正在检查并修复运行环境...
echo ========================================================

:: 1. 检查 Python 是否存在
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 电脑上未检测到 Python！请先安装 Python 3.10+。
    pause
    exit /b
)

:: 2. 激活虚拟环境（如果不存在则创建）
if not exist "%VENV_DIR%" (
    echo [状态] 正在创建虚拟环境...
    python -m venv %VENV_DIR%
)

:: 激活环境
call "%VENV_DIR%\Scripts\activate.bat"

:: 3. [核心修复] 强制安装依赖
echo [2/3] 正在安装/修复缺失的库 (pywebview)...
:: 这里我们显式安装这三个库，防止 requirements.txt 有问题
pip install pywebview requests websocket-client

echo.
echo ========================================================
echo [3/3] 环境修复完成，正在启动程序...
echo ========================================================
echo.

:: 运行主程序 (使用 python 显示输出，而不是 pythonw)
python "%MAIN_SCRIPT%"

echo.
echo ========================================================
echo 程序已退出。
echo 如果上方仍有红色的报错信息，请再次截图发给我。
echo ========================================================
pause