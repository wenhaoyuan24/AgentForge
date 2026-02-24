# DeepAgent

基于 LangChain 框架构建的可自定义智能 Agent 系统,支持通过 CLI 和 Web 界面与用户交互。

## 快速开始

## 安装

```bash
# 1. 激活虚拟环境
source .env/deepagent/bin/activate

# 2. 安装依赖
pip install -r requirements.txt
```

## 使用

```bash
# 1. 配置 API (编辑 config/config.yaml)
# 2. CLI 模式
# linux
./run.sh -p "你的任务描述"
# windows
./run.bat -p "你的任务描述"
# 3. Web 界面（推荐）
# linux
./run.sh --web
# windows
./run.bat --web
```

## 项目结构

```bash
deepagent/
├── src/
│   ├── cli.py                        # CLI 入口点
│   ├── deepagent/                    # 核心包
│   │   ├── core/                     # 核心模块 (agent.py, config.py)
│   │   ├── ui/                       # UI (console.py, web/)
│   │   ├── tools/                    # 工具模块 (shell.py)
│   │   ├── storage/                  # 存储层 (database.py)
│   │   └── prompts/                  # 提示词 (system_prompt.py)
│   └── deepagents-master/            # LangChain 官方库
├── config/config.yaml                # 主配置文件
├── data/conversations.db             # 对话历史数据库
├── requirements.txt                  # Python 依赖
└── run.sh                            # 快速启动脚本
```
