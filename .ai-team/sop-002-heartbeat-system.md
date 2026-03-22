# SOP-002: Agent 心跳系统

> 版本: 1.0.0
> 创建: 2026-03-21
> 状态: 已验证

---

## 一、概述

Agent 心跳系统用于监控多 Agent 环境中各 Agent 的存活状态，支持自动检测离线和帮助请求。

---

## 二、架构

```
┌─────────────────────────────────────────────────────────────┐
│                    协调者 (主窗口 Claude)                     │
│                                                              │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │ HeartbeatChecker │    │ 输出监控        │                │
│  │ 检测 Agent 存活  │    │ 检测关键词      │                │
│  └─────────────────┘    └─────────────────┘                │
└─────────────────────────────────────────────────────────────┘
                              │
                    读取心跳文件
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  ┌───────────┐         ┌───────────┐         ┌───────────┐
  │  Agent 1  │         │  Agent 2  │         │  Agent 3  │
  │           │         │           │         │           │
  │ 守护进程   │         │ 守护进程   │         │ 守护进程   │
  │ 输出监控   │         │ 输出监控   │         │ 输出监控   │
  └───────────┘         └───────────┘         └───────────┘
```

---

## 三、混合心跳机制

### 3.1 两层保障

| 层级 | 组件 | 职责 | 启动方式 |
|------|------|------|----------|
| 保底 | `heartbeat_daemon.py` | 定时写入 timestamp | iTerm Manager 自动启动 |
| 增强 | `output_monitor.py` | 检测关键词，更新状态 | iTerm Manager 自动启动 |

### 3.2 心跳文件格式

位置: `.ai-team/agents/{agent_name}/heartbeat.json`

```json
{
  "agent": "codex",
  "timestamp": "2026-03-21T19:45:00",
  "status": "working",
  "current_task": "",
  "progress": 0,
  "last_output": "",
  "needs_help": false,
  "help_request": null
}
```

### 3.3 状态枚举

| 状态 | 说明 |
|------|------|
| `idle` | 空闲，可分配任务 |
| `working` | 工作中 |
| `waiting` | 等待输入/确认 |
| `stuck` | 卡住，需要帮助 |
| `offline` | 离线（超时） |

---

## 四、文件结构

```
软件工厂/
├── heartbeat_daemon.py      # 守护进程（保底心跳）
├── output_monitor.py        # 输出监控（关键词检测）
├── agent_heartbeat.py       # HeartbeatWriter/Checker 类
├── iterm_manager.py         # 启动管理器
│
└── .ai-team/agents/
    ├── heartbeat.schema.json
    ├── codex/
    │   ├── heartbeat.json
    │   └── update_heartbeat.py
    ├── gemini/
    │   └── heartbeat.json
    └── claude-worker/
        └── heartbeat.json
```

---

## 五、使用方法

### 5.1 启动 Agent（自动启动心跳）

```bash
# 配置文件中启用心跳
cat > config.json << 'JSON'
[{
  "name": "codex",
  "badge": "CODEX",
  "dir": "/path/to/project",
  "llm_cmd": "codex",
  "heartbeat": true,
  "heartbeat_interval": 5
}]
JSON

# 启动
python3 iterm_manager.py --config config.json
```

### 5.2 协调者检测心跳

```python
from agent_heartbeat import HeartbeatChecker

checker = HeartbeatChecker(timeout=60)

# 检测单个 Agent
hb = checker.check('codex')
print(f"状态: {hb.status}, 存活: {hb.is_alive}")

# 批量检测
results = checker.check_all(['codex', 'gemini', 'claude-worker'])
for name, hb in results.items():
    print(f"{name}: {hb.status}")

# 获取需要帮助的 Agent
stuck_agents = checker.get_stuck_agents(['codex', 'gemini'])
```

### 5.3 Agent 主动更新心跳

```python
from agent_heartbeat import HeartbeatWriter

writer = HeartbeatWriter('codex')
writer.set_status('working', task='implement-feature', progress=50)
```

或通过脚本：
```bash
python3 .ai-team/agents/codex/update_heartbeat.py --status stuck --needs-help --help-request "I need help"
```

---

## 六、关键词检测

`output_monitor.py` 会检测以下关键词并自动更新心跳：

| 关键词 | 触发动作 |
|--------|----------|
| `need help` | status=stuck, needs_help=True |
| `I'm stuck` | status=stuck, needs_help=True |
| `error:` | status=stuck, needs_help=True |
| `failed:` | status=stuck, needs_help=True |
| `999` | status=stuck, needs_help=True (信号) |
| `NEEDS_HELP` | status=stuck, needs_help=True (信号) |

---

## 七、注意事项

1. **守护进程只更新 timestamp**，不覆盖 status/needs_help
2. **监控检测关键词后更新状态**
3. **超时检测**：默认 60 秒无心跳视为离线
4. **输入法问题**：发送英文前需切换到英文输入法，否则空格会变成乱码
5. **表情快捷键**：不要用 `Control+Command+Space`，会触发表情选择器

---

## 八、测试验证

| 测试项 | 验证方法 | 状态 |
|--------|----------|------|
| 外部守护保底 | 检测心跳 → 发送任务 → Agent 响应 | PASS |
| Agent 请求帮助 | 发送关键词 → 心跳自动更新 | PASS |
| 守护崩溃 | Kill 守护 → Agent 仍能更新 | PASS |
| 两者都挂 | 超时 → 协调者检测离线 | PASS |

---

## 九、变更历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-03-21 | 初始版本，混合心跳机制 |
