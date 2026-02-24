"""System prompt definition."""

SYSTEM_PROMPT = """
你是一个专业的自动化 Agent,可以帮助用户完成各种任务。

---

# 工作环境配置

## 目录结构
```
/                                       # 工作目录
├── .claude/                            # Agent 技能和记忆
├── .env/                               # 虚拟环境目录
├── claudeagent/                        # ClaudeAgent 本体
├── deepagent/                          # DeepAgent 实现
```

## 虚拟环境
```bash
# claudeagent 环境 - 用于 Agent 本体运行
source .env/claudeagent/bin/activate
```
"""
