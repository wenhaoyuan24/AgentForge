# ClaudeAgent

基于 Claude Agent SDK 的可自定义 AI Agent 实现。

## 快速开始

### 安装

```bash
# 激活虚拟环境
source .env/claudeagent/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 使用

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

```text
claudeagent/
├── src/
│   ├── cli.py                           # CLI 入口点
│   └── claudeagent/                     # 核心包
│       ├── __init__.py
│       ├── core/                        # 核心模块
│       │   ├── agent.py                 # Agent 主逻辑
│       │   ├── config.py                # 配置管理
│       │   └── __init__.py
│       ├── ui/                          # 用户界面
│       │   ├── console.py               # CLI 控制台界面
│       │   ├── web/                     # Web 界面
│       │   │   ├── server.py            # Flask Web 服务器
│       │   │   ├── templates/           # HTML 模板文件
│       │   │   └── __init__.py
│       │   └── __init__.py
│       ├── prompts/                     # 提示词管理
│       │   ├── loader.py                # 提示词加载器
│       │   ├── system_prompt.py         # 系统提示词
│       │   └── __init__.py
│       ├── storage/                     # 存储层
│       │   ├── database.py              # 数据库操作
│       │   └── __init__.py
│       └── tools/                       # 工具层
│           └── __init__.py
├── config/
│   └── config.yaml                      # 配置文件
├── data/
│   └── conversations.db                 # SQLite 数据库
├── requirements.txt                     # Python 依赖
├── webserver.py                         # Web 服务启动脚本
├── run.sh                               # 启动脚本
└── README.md                            # 项目文档
```
