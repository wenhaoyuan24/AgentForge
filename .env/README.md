# 虚拟环境配置指南

本文档介绍如何使用 `uv` 工具配置项目所需的虚拟环境。

## 安装 uv

使用以下命令安装 `uv` 包管理工具:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## 配置 uv

创建或编辑配置文件 `/root/.config/uv/uv.toml`,添加以下内容:

```toml
index-strategy = "unsafe-first-match"
index-url = "https://pypi.tuna.tsinghua.edu.cn/simple"
extra-index-url = [
    "https://pypi.org/simple"
]
```

## 创建虚拟环境

### 1. ClaudeAgent 虚拟环境

用于运行 ClaudeAgent 框架:

```bash
# 创建虚拟环境 (Python 3.11)
uv venv --python 3.11 .env/claudeagent

# 激活环境
# linux
source .env/claudeagent/bin/activate
# windows
.env\claudeagent\Scripts\activate

# 安装依赖
uv pip install -r claudeagent/requirements.txt
```

### 1. DeepAgent 虚拟环境

用于运行 DeepAgent 框架:

```bash
# 创建虚拟环境 (Python 3.11)
uv venv --python 3.11 .env/deepagent

# 激活环境
# linux
source .env/deepagent/bin/activate
# windows
.env\deepagent\Scripts\activate

# 安装依赖
uv pip install -r deepagent/requirements.txt
```

## 环境切换

根据需要激活对应的虚拟环境:

```bash
# 激活 ClaudeAgent 环境
source .env/claudeagent/bin/activate

# 激活 DeepAgent 环境
source .env/deepagent/bin/activate
```
