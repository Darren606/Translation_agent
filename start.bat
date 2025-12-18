@echo off
:: 职场多语言翻译Agent启动脚本

:: 检查Python版本
python --version 2>NUL
if errorlevel 1 (
    echo 错误：未找到Python，请先安装Python 3.13+
    pause
    exit /b 1
)

:: 安装依赖
echo 正在安装依赖包...
pip install -r requirements.txt

:: 配置环境变量
set PYTHONPATH=%cd%
set DB_HOST=localhost
set DB_PORT=3306
set DB_USER=root
set DB_PASSWORD=C007_cxj
set DB_NAME=translation_agent
set CACHE_EXPIRE=3600
set MAX_BATCH_FILES=5
set RETRY_COUNT=3
set RETRY_INTERVAL=1

:: 启动API服务
echo 正在启动API服务（端口8000）...
python main.py api

pause