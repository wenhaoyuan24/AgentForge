#!/bin/bash
# 快速启动脚本

# 进入项目根目录 (workspace = ebm_infra)
cd "$(dirname "$0")/.."

# 设置 PYTHONPATH
export PYTHONPATH="${PWD}/deepagent/src:${PYTHONPATH}"

# 检查参数
if [ $# -eq 0 ]; then
    echo "Usage: ./run.sh -p \"your prompt\""
    echo "       ./run.sh --web          # Start web server"
    exit 1
fi

# 检查是否是 web 模式
if [ "$1" = "--web" ]; then
    # Run the web server
    echo "Starting DeepAgent Web Server..."
    echo "Starting web server at http://localhost:8000"
    python3 -m uvicorn deepagent.ui.web.server:create_app --reload --host 0.0.0.0 --port 8000
else
    # 运行 CLI
    python3 deepagent/src/cli.py "$@"
fi
