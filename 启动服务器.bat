@echo off
chcp 65001 >nul
echo ================================================
echo 小红书素材生成器 - 服务器启动脚本
echo ================================================

REM 检查并杀死占用5000端口的进程
echo [1/3] 检查端口占用...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000 ^| findstr LISTENING') do (
    echo 发现旧进程 PID: %%a，正在清理...
    taskkill /F /PID %%a >nul 2>&1
)

REM 激活虚拟环境
echo [2/3] 激活虚拟环境...
call venv\Scripts\activate.bat

REM 启动服务器
echo [3/3] 启动Flask服务器...
echo ================================================
python 服务器.py
