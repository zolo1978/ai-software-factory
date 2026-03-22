# 里程碑2：基于 .md 文档的 IM 即时通讯系统

> 创建时间：2026-03-21
> 最后更新：2026-03-21
> 状态：Phase 0 完成 (P0.1 ✅ P0.2 ✅ P0.3 ✅)

---

## 一、项目背景

### 现有实践
- 已有 `board.md` 白板模式用于多 Agent 协作写小说
- 协调者通过轮询读取白板状态，监控任务进度
- Agent 通过写入白板汇报工作成果

### 目标
实现一个**基于 .md 文件的类 IM 即时通讯系统**，让多个 AI Agent 可以：
1. 实时发送消息到共享频道
2. 接收其他 Agent 的消息
3. 支持 @提及、线程回复
4. 保持完整的对话历史

---

## 二、行业最佳实践参考

### 2.1 多 Agent 协作模式

| 模式 | 描述 | 适用场景 |
|------|------|----------|
| **Blackboard Pattern** | 共享状态空间，Agent 读写黑板 | 需要共享上下文的协作 |
| **Message Passing** | Agent 之间直接传递消息 | 点对点通信 |
| **Pub/Sub** | 发布订阅模式 | 事件驱动系统 |
| **Supervisor** | 中央协调者管理 Worker | 任务分发与监控 |

### 2.2 文件即消息的优势

| 优势 | 说明 |
|------|------|
| **持久化** | 消息自动保存，支持历史回溯 |
| **版本控制** | Git 可追踪所有变更 |
| **人类可读** | Markdown 格式，方便调试 |
| **无依赖** | 不需要数据库或消息队列 |
| **跨平台** | 任何支持文件读写的系统都能用 |

### 2.3 相关框架对比

| 框架 | 协作模式 | 文件支持 | 适用性 |
|------|----------|----------|--------|
| LangGraph | State Graph | ❌ | 复杂状态机 |
| OpenAI Swarm | Handoff | ❌ | 简单任务转移 |
| AutoGen | 对话模式 | ✅ | 多轮对话 |
| CrewAI | 角色扮演 | ❌ | 任务分工 |
| **本方案** | 文件即消息 | ✅ | 跨窗口协作 |

---

## 三、系统设计

### 3.1 核心架构

```
┌─────────────────────────────────────────────────────────────┐
│                    协调者 (主窗口 Claude)                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │  消息路由器  │  │  轮询管理器  │  │  冲突解决器  │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
│                              │                               │
│                    ┌─────────▼─────────┐                    │
│                    │   channels/*.md    │                    │
│                    │   消息频道文件      │                    │
│                    └───────────────────┘                    │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  ┌───────────┐         ┌───────────┐         ┌───────────┐
  │  Gemini   │         │  Claude   │         │  Codex    │
  │  Worker   │         │  Worker   │         │  Worker   │
  │           │         │           │         │           │
  │ 读频道    │         │ 读频道    │         │ 读频道    │
  │ 写频道    │         │ 写频道    │         │ 写频道    │
  └───────────┘         └───────────┘         └───────────┘
```

### 3.2 频道文件格式

```markdown
# #general - 通用频道

## 消息记录

### [2026-03-21 16:45:00] @claude-coordinator
@all 请各位开始分析需求文档

### [2026-03-21 16:45:30] @gemini
收到，我负责市场分析部分

### [2026-03-21 16:45:35] @codex
收到，我负责技术可行性分析

### [2026-03-21 16:46:00] @claude-coordinator
> @gemini 收到，我负责市场分析部分

好的，预计多久完成？

### [2026-03-21 16:46:15] @gemini
预计 10 分钟

---

## 在线状态

| Agent | 状态 | 最后活跃 |
|-------|------|----------|
| @claude-coordinator | 🟢 在线 | 16:46:00 |
| @gemini | 🟢 在线 | 16:46:15 |
| @codex | 🟢 在线 | 16:45:35 |
```

### 3.3 消息格式规范

```markdown
### [TIMESTAMP] @sender
消息内容

# 引用回复
> @original_sender 原消息摘要
回复内容

# @提及
@agent-name 请处理这个任务

# 命令
/command arg1 arg2

# 状态更新
/status working on task-001
```

---

## 四、SOP 完整流程

### 4.1 启动阶段

```
┌─────────────────────────────────────────────────────────────┐
│  Step 1: 创建窗口（里程碑1）                               │
│  python3 iterm_manager.py --config agents.json                     │
│  → 创建 3 个窗口：codex, gemini, claude-worker               │
│  → 设置 Badge 和 Profile Name                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 2: 处理确认对话框（里程碑1 TUI处理）                │
│  检测：屏幕内容包含 "trust this folder" 或 "bypass permissions"   │
│  夿式：AppleScript activate + System Events keystroke                  │
│  ⚠️ 银写脚本无法直接确认，必须：                          │
│     1. 等待用户手动确认，或                               │
│     2. 在脚本中加入检测循环，自动调用确认逻辑                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 3: 状态检查循环（定时器）                              │
│  每 30 秒检查所有窗口状态：                                  │
│     - 读取屏幕内容判断是否就绪                                │
│     - 检测是否需要确认对话框                                  │
│     - 自动处理或等待用户处理                                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Step 4: 启动 IM 轮询（里程碑2）                              │
│  协调者启动消息轮询，监听 channels/*.md                    │
│  Agent 启动时也启动轮询，接收消息                              │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 确认对话框处理方案

**问题**：TUI 对话框不响应 `write text`

**解决方案**：三层处理

```python
async def handle_confirmation(session, window_index):
    """
    三层确认处理：
    L1: 检测对话框
    L2: 自动发送 keystroke
    L3: 等待用户手动确认
    """
    contents = await session.async_get_screen_contents()
    text = get_text(contents)

    # L1: 检测
    if "trust this folder" in text.lower():
        # L2: 尝试自动确认
        success = await auto_confirm(window_index, "1")
        if not success:
            # L3: 升级给用户
            await send_im_message("alerts",
                f"⚠️ Window {window_index} 需要手动确认：信任文件夹")
            return "wait_for_user"

    elif "bypass permissions" in text.lower():
        success = await auto_confirm(window_index, "2")
        if not success:
            await send_im_message("alerts",
                f"⚠️ Window {window_index} 需要手动确认：Bypass Permissions")
            return "wait_for_user"

    return "ok"

async def auto_confirm(window_index, choice):
    """尝试自动确认对话框"""
    script = f'''
    tell application "iTerm2"
        activate
        set index of window {window_index} to 1
        delay 0.3
    end tell
    tell application "System Events"
        keystroke "{choice}"
        delay 0.2
        keystroke return
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script],
                           capture_output=True, timeout=5)
    return result.returncode == 0
```

### 4.3 定时器设计

```python
# orchestrator.py 主循环

async def main_loop():
    """协调者主循环"""

    # 1. 初始化：创建窗口
    agents = await create_agent_windows()

    # 2. 等待确认（带超时）
    for agent in agents:
        await wait_for_ready(agent, timeout=60)

    # 3. 启动 IM 轮询
    im_task = asyncio.create_task(
        start_polling("coordinator", ["general", "alerts"])
    )

    # 4. 启动状态监控定时器
    monitor_task = asyncio.create_task(
        monitor_agents(agents, interval=30)
    )

    # 5. 主循环：读取任务、分发、监控
    while True:
        # 读取 board.md 任务
        tasks = await read_board_tasks()

        # 分发任务
        for task in get_ready_tasks(tasks):
            agent = assign_agent(task)
            await send_task_to_agent(agent, task)

        # 检查进度
        await check_progress()

        await asyncio.sleep(10)

async def monitor_agents(agents, interval=30):
    """状态监控定时器"""
    while True:
        for agent in agents:
            status = await check_agent_status(agent)

            if status.needs_confirmation:
                # 发送到 alerts 频道
                await send_im_message("alerts",
                    f"⚠️ @{agent.name} 需要确认: {status.confirmation_type}")

            elif status.is_stuck:
                # 检测卡住
                await send_im_message("alerts",
                    f"🔴 @{agent.name} 可能卡住了，最后活动: {status.last_active}")

        await asyncio.sleep(interval)
```

### 4.4 board.md 消息格式（整合 IM）

```markdown
# 项目协作白板

## 元信息
- 创建时间：2026-03-21 16:00
- 状态：进行中

---

## 📢 频道消息（自动同步自 channels/general.md）

<!--
  此区域由 IM 系统自动更新
  只显示最近 5 条消息
-->

### [2026-03-21 16:45:00] @coordinator
@all 请各位开始分析需求文档

### [2026-03-21 16:45:30] @gemini
收到，我负责市场分析部分

---

## 📋 任务看板

| ID | 描述 | 负责人 | 依赖 | 状态 | 开始 | 完成 |
|----|------|--------|------|------|------|------|
| T1 | 市场分析 | @gemini | - | ⏳ | 16:45 | - |
| T2 | 技术评估 | @codex | - | ⏳ | 16:45 | - |
| T3 | 方案整合 | @coordinator | T1,T2 | ⏸️ | - | - |

---

## 📝 汇报区

### @gemini 汇报
_等待中_

### @codex 汇报
_等待中_

---

## ⚠️ 问题区

| 时间 | Agent | 问题 | 状态 | 处理 |
|------|-------|------|------|------|
```

### 4.5 其他场景考虑

| 场景 | 描述 | 处理方案 |
|------|------|----------|
| Agent 离线 | 长时间无响应 | 超时 5 分钟标记离线，任务重新分配 |
| 任务依赖死锁 | A等B，B等A | 检测循环依赖，报警并等待用户干预 |
| 消息冲突 | 多 Agent 同时写入 | 文件锁 + 基于时间戳合并 |
| 频道过大 | 消息太多影响性能 | 自动归档到 `channels/archive/` |
| 紧急停止 | 用户需要中断 | `/stop` 命令或 Ctrl+C |
| Agent 重复回复 | 多 Agent 同时回复同一消息 | 保留第一个，其他标记为重复 |

---

## 五、前置基础设施：Agent 三件套

> ⚠️ **必须先于 IM 系统实现** - Agent 需要先有记忆和心跳，> 才能进行有效沟通

### 5.1 架构图（基础设施层）

```
┌─────────────────────────────────────────────────────────────────┐
│                         Agent 三件套                              │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  1. Solo 记忆（个体记忆）                                  │   │
│  │  • 位置：.ai-team/agents/{agent}/solo.md                  │   │
│  │  • 内容：当前任务上下文、决策记录、学习笔记                  │   │
│  │  • 生命周期：随会话创建，随会话结束                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  2. 共享记忆（团队记忆）                                    │   │
│  │  • 位置：.ai-team/shared/memory.md                        │   │
│  │  • 内容：项目知识、共识决策、通用模式                        │   │
│  │  • 生命周期：项目级，持久化                                  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  3. 心跳（定时器）                                          │   │
│  │  • 位置：.ai-team/agents/{agent}/heartbeat.json           │   │
│  │  • 内容：时间戳、状态、当前任务                              │   │
│  │  • 频率：每 10 秒写入一次                                    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    IM 沟通系统（上层）                             │
│  • 读取心跳判断 Agent 是否在线                                   │
│  • 读写共享记忆同步团队知识                                        │
│  • 通过频道发送协作消息                                           │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 Solo 记忆设计

**文件位置**：`.ai-team/agents/{agent-name}/solo.md`

```markdown
# @gemini Solo 记忆

## 当前会话
- 启动时间：2026-03-21 17:00:00
- 分配任务：T1-市场分析

## 决策记录

### [17:05] 选择分析框架
- 考虑选项：SWOT、PEST、波特五力
- 决策：使用 SWOT + 行业趋势
- 原因：时间有限，需要快速产出

### [17:10] 数据来源选择
- 考虑：官方报告、行业媒体、第三方研究
- 决策：优先官方报告，补充行业媒体
- 原因：可信度高，避免二次加工

## 学习笔记
- 项目偏好简洁输出
- 协调者喜欢表格格式
- @codex 是技术专家，技术问题可以请教

## 待办
- [ ] 完成市场规模估算
- [ ] 整理竞争对手列表
```

**设计原则**：
- 只存储当前会话相关内容
- 定期清理过期信息
- 关键决策必须记录原因

### 5.3 共享记忆设计

**文件位置**：`.ai-team/shared/memory.md`

```markdown
# 团队共享记忆

## 项目知识

### 领域知识
- **行业**：AI 协作工具开发
- **目标用户**：开发者团队
- **核心价值**：提升多 Agent 协作效率

### 技术约束
- 必须使用 .md 文件作为通信媒介
- iTerm2 是终端模拟器
- 每个窗口独立运行一个 LLM

### 代码规范
- 使用 Python 3.10+
- 异步优先（asyncio）
- 日志格式：`[时间] [级别] [模块] 消息`

## 共识决策

### [2026-03-21] 消息格式标准
- 时间戳格式：`YYYY-MM-DD HH:MM:SS`
- @提及使用 `@agent-name`
- 引用回复使用 `>` 前缀

### [2026-03-21] 任务状态定义
- ⏸️ 待开始
- ⏳ 进行中
- ✅ 已完成
- ❌ 失败
- 🔍 评审中

## 通用模式

### 任务拆解模板
```markdown
| ID | 描述 | 依赖 | 预估 |
|----|------|------|------|
| X.1 | 子任务1 | - | 5min |
| X.2 | 子任务2 | X.1 | 10min |
```

### 汇报格式
```markdown
### @{agent} 汇报
**完成**：{完成的任务}
**进行**：{进行中的任务}
**阻塞**：{阻塞原因}
**需要**：{需要的帮助}
```

## Agent 能力档案

| Agent | 专长 | 偏好 |
|-------|------|------|
| @gemini | 分析、创意 | 图表、详细解释 |
| @codex | 编码、重构 | 代码优先、简洁 |
| @claude-worker | 执行、验证 | 结构化输出 |

## 外部资源
- API 文档：/docs/api.md
- 测试环境：/tests/
```

**设计原则**：
- 跨会话持久化
- 只有协调者能修改核心共识
- Agent 只能追加学习笔记

### 5.4 心跳设计

**文件位置**：`.ai-team/agents/{agent-name}/heartbeat.json`

```json
{
  "agent": "gemini",
  "timestamp": "2026-03-21T17:15:30",
  "status": "working",
  "current_task": "T1-市场分析",
  "progress": 60,
  "last_output": "正在整理竞争对手数据...",
  "needs_help": false,
  "help_request": null
}
```

**状态值**：
| 状态 | 含义 |
|------|------|
| `idle` | 空闲，可分配任务 |
| `working` | 工作中 |
| `waiting` | 等待输入/确认 |
| `stuck` | 卡住了，需要帮助 |
| `offline` | 超时无心跳，视为离线 |

**心跳写入逻辑**：

```python
async def heartbeat_loop(agent_name: str, interval: int = 10):
    """心跳写入循环"""
    heartbeat_file = HEARTBEATS_DIR / f"{agent_name}.json"

    while True:
        status = {
            "agent": agent_name,
            "timestamp": datetime.now().isoformat(),
            "status": current_status,  # 由 Agent 更新
            "current_task": current_task,
            "progress": estimate_progress(),
            "last_output": get_last_output_summary(),
            "needs_help": check_if_stuck()
        }

        async with aiofiles.open(heartbeat_file, 'w') as f:
            await f.write(json.dumps(status, indent=2))

        await asyncio.sleep(interval)
```

**心跳检测逻辑**（协调者）：

```python
async def check_agent_health(agent_name: str, timeout: int = 60) -> str:
    """检查 Agent 健康状态"""
    heartbeat_file = HEARTBEATS_DIR / f"{agent_name}.json"

    if not heartbeat_file.exists():
        return "offline"

    async with aiofiles.open(heartbeat_file, 'r') as f:
        data = json.loads(await f.read())

    last_heartbeat = datetime.fromisoformat(data["timestamp"])
    elapsed = (datetime.now() - last_heartbeat).total_seconds()

    if elapsed > timeout:
        return "offline"
    elif data["status"] == "stuck":
        return "stuck"
    elif data["needs_help"]:
        return "needs_help"
    else:
        return data["status"]
```

### 5.5 实现优先级

```
Phase 0: Agent 三件套（前置依赖）
├── P0.1 心跳机制（最高优先）
│   ├── heartbeat.json 格式定义
│   ├── 心跳写入循环
│   └── 心跳检测逻辑
├── P0.2 Solo 记忆
│   ├── solo.md 格式定义
│   ├── 决策记录模板
│   └── 学习笔记同步
└── P0.3 共享记忆
    ├── memory.md 格式定义
    ├── Agent 能力档案
    └── 共识决策记录

Phase 1: IM 消息系统（依赖 P0）
├── P1.1 频道文件格式
├── P1.2 消息发送/读取
├── P1.3 轮询机制
└── P1.4 @提及通知
```

### 5.6 目录结构更新

```
.ai-team/
├── shared/                    # 共享记忆
│   └── memory.md
├── agents/                    # Agent 目录
│   ├── gemini/
│   │   ├── solo.md           # Solo 记忆
│   │   └── heartbeat.json    # 心跳
│   ├── codex/
│   │   ├── solo.md
│   │   └── heartbeat.json
│   └── claude-worker/
│       ├── solo.md
│       └── heartbeat.json
├── channels/                  # IM 频道
│   └── general.md
├── board.md                   # 协作白板
└── milestone-02-*.md          # 规划文档
```

---

## 六、核心功能代码（保留）

```python
async def send_message(channel: str, sender: str, content: str, reply_to: str = None):
    """
    发送消息到指定频道

    Args:
        channel: 频道名称 (如 "general", "dev", "review")
        sender: 发送者 (@agent-name)
        content: 消息内容
        reply_to: 引用的消息 ID (可选)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_path = f".ai-team/channels/{channel}.md"

    # 构建消息块
    message_block = f"\n### [{timestamp}] {sender}\n{content}\n"

    # 追加到文件
    async with aiofiles.open(file_path, mode='a') as f:
        await f.write(message_block)
```

### 4.2 消息读取 (read_messages)

```python
async def read_messages(channel: str, since: str = None, mention: str = None):
    """
    读取频道消息

    Args:
        channel: 频道名称
        since: 读取此时间戳之后的消息
        mention: 只读取提及特定 agent 的消息
    """
    file_path = f".ai-team/channels/{channel}.md"
    content = await aiofiles.open(file_path).read()

    messages = parse_messages(content)

    if since:
        messages = [m for m in messages if m.timestamp > since]

    if mention:
        messages = [m for m in messages if mention in m.content]

    return messages
```

### 4.3 轮询机制 (polling)

```python
async def start_polling(agent_name: str, channels: list[str], interval: float = 3.0):
    """
    启动消息轮询

    每隔 interval 秒检查所有订阅的频道，读取新消息
    """
    last_read = {ch: datetime.now() for ch in channels}

    while True:
        for channel in channels:
            messages = await read_messages(channel, since=last_read[channel])

            # 检查是否有 @提及自己
            for msg in messages:
                if f"@{agent_name}" in msg.content:
                    await handle_mention(msg)

            last_read[channel] = datetime.now()

        await asyncio.sleep(interval)
```

### 4.4 冲突解决 (conflict resolution)

```python
async def resolve_conflict(channel: str):
    """
    解决并发写入冲突

    策略：
    1. 使用文件锁 (fcntl.flock)
    2. 写入前备份
    3. 冲突时合并（基于时间戳）
    """
    # 使用排他锁
    with open(file_path, 'a') as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.write(message)
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
```

---

## 五、目录结构

```
.ai-team/
├── channels/              # 消息频道
│   ├── general.md        # 通用频道
│   ├── dev.md            # 开发讨论
│   ├── review.md         # 代码评审
│   └── alerts.md         # 系统告警
├── agents/               # Agent 状态
│   ├── gemini.md         # Gemini 状态文件
│   ├── codex.md          # Codex 状态文件
│   └── claude-worker.md  # Claude Worker 状态文件
├── board.md              # 协作白板（里程碑1）
├── sop-001-*.md          # SOP 文档
└── im_config.json        # IM 系统配置
```

---

## 七、执行方案

### 7.1 完整任务清单

```
Phase 0: Agent 三件套（前置）───────────────────────
│
├─ P0.1 心跳机制 ──────────────────────────────────
│  ├─ P0.1.1 创建目录结构
│  │         mkdir -p .ai-team/{shared,channels,agents/{gemini,codex,claude-worker}}
│  │
│  ├─ P0.1.2 定义 heartbeat.json 格式
│  │
│  ├─ P0.1.3 实现 heartbeat.py 模块
│  │         - HeartbeatWriter 类
│  │         - HeartbeatChecker 类
│  │         - start_heartbeat_loop()
│  │
│  └─ P0.1.4 测试心跳写入和检测
│
├─ P0.2 Solo 记忆 ─────────────────────────────────
│  ├─ P0.2.1 定义 solo.md 格式
│  │
│  ├─ P0.2.2 创建 solo.md 模板文件
│  │
│  └─ P0.2.3 实现 solo_memory.py 模块
│            - record_decision()
│            - add_learning_note()
│            - get_context()
│
├─ P0.3 共享记忆 ─────────────────────────────────
│  ├─ P0.3.1 定义 shared/memory.md 格式
│  │
│  ├─ P0.3.2 创建初始 memory.md
│  │
│  └─ P0.3.3 实现 shared_memory.py 模块
│            - add_knowledge()
│            - add_consensus()
│            - query_capability()
│
Phase 1: IM 消息系统 ────────────────────────────────
│
├─ P1.1 频道系统 ─────────────────────────────────
│  ├─ P1.1.1 定义频道 .md 格式
│  │
│  ├─ P1.1.2 创建 channels/general.md
│  │
│  └─ P1.1.3 创建 channels/alerts.md
│
├─ P1.2 消息核心 ─────────────────────────────────
│  ├─ P1.2.1 实现 Message 类
│  │
│  ├─ P1.2.2 实现 send_message()
│  │
│  ├─ P1.2.3 实现 read_messages()
│  │
│  └─ P1.2.4 实现 get_mentions()
│
├─ P1.3 轮询机制 ─────────────────────────────────
│  ├─ P1.3.1 实现 start_polling()
│  │
│  └─ P1.3.2 实现 @提及回调
│
Phase 2: 整合与测试 ──────────────────────────────────
│
├─ P2.1 协调者整合 ───────────────────────────────
│  ├─ P2.1.1 实现 orchestrator.py 主程序
│  │         - 初始化 Agent 窗口
│  │         - 启动心跳监控
│  │         - 启动 IM 轮询
│  │         - 分发任务
│  │
│  └─ P2.1.2 实现 Agent 启动脚本
│            - 注入心跳循环
│            - 注入 IM 轮询
│            - 加载 Solo 记忆
│
├─ P2.2 实战测试 ─────────────────────────────────
│  ├─ P2.2.1 测试用例：协作写小说
│  │
│  └─ P2.2.2 测试用例：代码重构任务
│
└─ P2.3 文档更新 ─────────────────────────────────
   ├─ P2.3.1 更新 multi-agent-orchestration skill
   │
   └─ P2.3.2 编写使用指南
```

### 7.2 P0.1 心跳实现代码

**文件**: `agent_heartbeat.py`

```python
#!/usr/bin/env python3
"""
Agent Heartbeat System - Agent 心跳系统

每个 Agent 窗口运行心跳循环，协调者检测心跳判断状态
"""
import aiofiles
import asyncio
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

# 默认心跳目录
HEARTBEATS_DIR = Path(__file__).parent / ".ai-team" / "agents"

# 状态枚举
class AgentStatus:
    IDLE = "idle"           # 空闲
    WORKING = "working"     # 工作中
    WAITING = "waiting"     # 等待输入/确认
    STUCK = "stuck"         # 卡住
    OFFLINE = "offline"     # 离线（检测端使用）


@dataclass
class Heartbeat:
    """心跳数据结构"""
    agent: str
    timestamp: str
    status: str = AgentStatus.IDLE
    current_task: str = ""
    progress: int = 0
    last_output: str = ""
    needs_help: bool = False
    help_request: Optional[str] = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str: str) -> 'Heartbeat':
        data = json.loads(json_str)
        return cls(**data)


class HeartbeatWriter:
    """心跳写入器 - Agent 端使用"""

    def __init__(self, agent_name: str, interval: int = 10):
        self.agent_name = agent_name
        self.interval = interval
        self.heartbeat_file = HEARTBEATS_DIR / agent_name / "heartbeat.json"
        self._status = AgentStatus.IDLE
        self._task = ""
        self._progress = 0
        self._last_output = ""
        self._needs_help = False
        self._help_request = None
        self._running = False

    def set_status(self, status: str, task: str = "", progress: int = 0):
        """更新状态"""
        self._status = status
        self._task = task
        self._progress = progress

    def set_output(self, output: str):
        """更新最后输出"""
        self._last_output = output[:200]  # 截断

    def request_help(self, message: str):
        """请求帮助"""
        self._needs_help = True
        self._help_request = message
        self._status = AgentStatus.STUCK

    def clear_help(self):
        """清除帮助请求"""
        self._needs_help = False
        self._help_request = None

    async def _write_heartbeat(self):
        """写入心跳文件"""
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)

        heartbeat = Heartbeat(
            agent=self.agent_name,
            timestamp=datetime.now().isoformat(),
            status=self._status,
            current_task=self._task,
            progress=self._progress,
            last_output=self._last_output,
            needs_help=self._needs_help,
            help_request=self._help_request
        )

        async with aiofiles.open(self.heartbeat_file, 'w') as f:
            await f.write(heartbeat.to_json())

    async def start(self):
        """启动心跳循环"""
        self._running = True
        print(f"[Heartbeat] {self.agent_name} 心跳启动，间隔 {self.interval}s")

        while self._running:
            try:
                await self._write_heartbeat()
                await asyncio.sleep(self.interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Heartbeat] 写入错误: {e}")
                await asyncio.sleep(self.interval)

        print(f"[Heartbeat] {self.agent_name} 心跳停止")

    def stop(self):
        """停止心跳"""
        self._running = False


class HeartbeatChecker:
    """心跳检测器 - 协调者使用"""

    def __init__(self, timeout: int = 60):
        self.timeout = timeout

    async def check(self, agent_name: str) -> Heartbeat:
        """检查 Agent 心跳状态"""
        heartbeat_file = HEARTBEATS_DIR / agent_name / "heartbeat.json"

        if not heartbeat_file.exists():
            return Heartbeat(
                agent=agent_name,
                timestamp="",
                status=AgentStatus.OFFLINE
            )

        try:
            async with aiofiles.open(heartbeat_file, 'r') as f:
                content = await f.read()
            heartbeat = Heartbeat.from_json(content)

            # 检查超时
            last_time = datetime.fromisoformat(heartbeat.timestamp)
            elapsed = (datetime.now() - last_time).total_seconds()

            if elapsed > self.timeout:
                heartbeat.status = AgentStatus.OFFLINE

            return heartbeat

        except Exception as e:
            return Heartbeat(
                agent=agent_name,
                timestamp="",
                status=AgentStatus.OFFLINE
            )

    async def check_all(self, agents: list[str]) -> dict[str, Heartbeat]:
        """检查所有 Agent 状态"""
        results = {}
        for agent in agents:
            results[agent] = await self.check(agent)
        return results

    async def get_online_agents(self, agents: list[str]) -> list[str]:
        """获取在线 Agent 列表"""
        online = []
        for agent in agents:
            hb = await self.check(agent)
            if hb.status != AgentStatus.OFFLINE:
                online.append(agent)
        return online


# 便捷函数
async def start_heartbeat(agent_name: str, interval: int = 10) -> HeartbeatWriter:
    """启动 Agent 心跳"""
    writer = HeartbeatWriter(agent_name, interval)
    asyncio.create_task(writer.start())
    return writer


# 测试
async def test_heartbeat():
    """测试心跳系统"""
    # Agent 端：启动心跳
    writer = await start_heartbeat("test-agent", interval=5)
    writer.set_status(AgentStatus.WORKING, "T1-测试任务", 50)
    writer.set_output("正在处理数据...")

    # 协调者端：检测心跳
    checker = HeartbeatChecker(timeout=30)

    await asyncio.sleep(2)

    hb = await checker.check("test-agent")
    print(f"检测结果: {hb.agent} - {hb.status} - {hb.progress}%")

    writer.stop()
    await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(test_heartbeat())
```

### 7.3 P0.2 Solo 记忆实现代码

**文件**: `agent_solo.py`

```python
#!/usr/bin/env python3
"""
Agent Solo Memory - Agent 个体记忆系统

存储当前会话的决策记录、学习笔记、待办事项
"""
import aiofiles
from datetime import datetime
from pathlib import Path
from typing import Optional

SOLO_DIR = Path(__file__).parent / ".ai-team" / "agents"


class SoloMemory:
    """Solo 记忆管理器"""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.solo_file = SOLO_DIR / agent_name / "solo.md"
        self._ensure_file()

    def _ensure_file(self):
        """确保文件存在"""
        self.solo_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.solo_file.exists():
            self._init_file()

    def _init_file(self):
        """初始化 Solo 记忆文件"""
        template = f"""# @{self.agent_name} Solo 记忆

## 当前会话
- 启动时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- 分配任务：-

## 决策记录
<!--
格式：
### [时间] 决策标题
- 考虑选项：{选项列表}
- 最终决策：{决策}
- 决策原因：{原因}
-->

## 学习笔记
<!--
记录从协作中学到的内容
-->

## 待办事项
- [ ] （待填充）
"""
        with open(self.solo_file, 'w', encoding='utf-8') as f:
            f.write(template)

    async def record_decision(
        self,
        title: str,
        options: list[str],
        decision: str,
        reason: str
    ):
        """记录决策"""
        timestamp = datetime.now().strftime("%H:%M")
        block = f"""
### [{timestamp}] {title}
- 考虑选项：{', '.join(options)}
- 最终决策：{decision}
- 决策原因：{reason}
"""
        async with aiofiles.open(self.solo_file, 'a', encoding='utf-8') as f:
            await f.write(block)

    async def add_learning_note(self, note: str):
        """添加学习笔记"""
        timestamp = datetime.now().strftime("%H:%M")
        block = f"\n### [{timestamp}] 学习\n{note}\n"
        async with aiofiles.open(self.solo_file, 'a', encoding='utf-8') as f:
            await f.write(block)

    async def add_todo(self, item: str):
        """添加待办"""
        block = f"- [ ] {item}\n"
        async with aiofiles.open(self.solo_file, 'a', encoding='utf-8') as f:
            await f.write(block)

    async def complete_todo(self, item: str):
        """完成待办"""
        async with aiofiles.open(self.solo_file, 'r', encoding='utf-8') as f:
            content = await f.read()

        content = content.replace(f"- [ ] {item}", f"- [x] {item}")

        async with aiofiles.open(self.solo_file, 'w', encoding='utf-8') as f:
            await f.write(content)

    async def set_current_task(self, task: str):
        """设置当前任务"""
        async with aiofiles.open(self.solo_file, 'r', encoding='utf-8') as f:
            content = await f.read()

        # 更新分配任务行
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('- 分配任务：'):
                lines[i] = f'- 分配任务：{task}'
                break

        async with aiofiles.open(self.solo_file, 'w', encoding='utf-8') as f:
            await f.write('\n'.join(lines))

    async def get_context(self) -> str:
        """获取完整上下文"""
        async with aiofiles.open(self.solo_file, 'r', encoding='utf-8') as f:
            return await f.read()
```

### 7.4 P0.3 共享记忆实现代码

**文件**: `shared_memory.py`

```python
#!/usr/bin/env python3
"""
Shared Memory - 团队共享记忆系统

存储项目知识、共识决策、Agent 能力档案
"""
import aiofiles
from datetime import datetime
from pathlib import Path

SHARED_DIR = Path(__file__).parent / ".ai-team" / "shared"
MEMORY_FILE = SHARED_DIR / "memory.md"


class SharedMemory:
    """共享记忆管理器"""

    def __init__(self):
        self.memory_file = MEMORY_FILE
        self._ensure_file()

    def _ensure_file(self):
        """确保文件存在"""
        SHARED_DIR.mkdir(parents=True, exist_ok=True)
        if not self.memory_file.exists():
            self._init_file()

    def _init_file(self):
        """初始化共享记忆文件"""
        template = """# 团队共享记忆

## 项目知识

### 领域知识
- **行业**：（待填充）
- **目标用户**：（待填充）
- **核心价值**：（待填充）

### 技术约束
- （待填充）

### 代码规范
- （待填充）

## 共识决策
<!--
格式：
### [日期] 决策标题
- 决策内容
- 参与者
-->

## 通用模式

### 任务拆解模板
```markdown
| ID | 描述 | 依赖 | 预估 |
|----|------|------|------|
```

### 汇报格式
```markdown
### @{agent} 汇报
**完成**：{完成的任务}
**进行**：{进行中的任务}
**阻塞**：{阻塞原因}
```

## Agent 能力档案

| Agent | 专长 | 偏好 |
|-------|------|------|
| @gemini | 分析、创意 | 图表、详细解释 |
| @codex | 编码、重构 | 代码优先、简洁 |
| @claude-worker | 执行、验证 | 结构化输出 |

## 外部资源
- API 文档：（待填充）
- 测试环境：（待填充）
"""
        with open(self.memory_file, 'w', encoding='utf-8') as f:
            f.write(template)

    async def add_knowledge(self, category: str, key: str, value: str):
        """添加项目知识"""
        # 简化实现：追加到文件末尾
        block = f"\n### {key}\n{value}\n"
        async with aiofiles.open(self.memory_file, 'a', encoding='utf-8') as f:
            await f.write(block)

    async def add_consensus(self, title: str, content: str, participants: list[str]):
        """添加共识决策"""
        date = datetime.now().strftime("%Y-%m-%d")
        block = f"""
### [{date}] {title}
- 决策内容：{content}
- 参与者：{', '.join(participants)}
"""
        async with aiofiles.open(self.memory_file, 'a', encoding='utf-8') as f:
            await f.write(block)

    async def update_capability(self, agent: str, specialty: str, preference: str):
        """更新 Agent 能力档案"""
        async with aiofiles.open(self.memory_file, 'r', encoding='utf-8') as f:
            content = await f.read()

        # 简化实现：追加
        block = f"\n| @{agent} | {specialty} | {preference} |\n"
        async with aiofiles.open(self.memory_file, 'a', encoding='utf-8') as f:
            await f.write(block)

    async def get_full_memory(self) -> str:
        """获取完整共享记忆"""
        async with aiofiles.open(self.memory_file, 'r', encoding='utf-8') as f:
            return await f.read()
```

### 7.5 执行检查清单

```markdown
## Phase 0 检查清单

### P0.1 心跳机制
- [x] 创建 `.ai-team/agents/{gemini,codex,claude-worker}/` 目录
- [x] 实现 `agent_heartbeat.py`
- [x] 测试心跳写入（10秒间隔）
- [x] 测试心跳检测（60秒超时）
- [x] 测试状态更新（idle→working→stuck）
- [x] 创建 `heartbeat_daemon.py` 独立守护进程
- [x] 集成心跳到 iTerm2 窗口启动 (`iterm_manager.py`)

### P0.2 Solo 记忆
- [ ] 创建 `solo.md` 模板
- [ ] 实现 `agent_solo.py`
- [ ] 测试决策记录
- [ ] 测试学习笔记
- [ ] 测试待办管理

### P0.3 共享记忆
- [x] 创建 `.ai-team/shared/memory.md`
- [x] 实现 `shared_memory.py`
- [x] 测试知识添加
- [x] 测试共识记录
- [x] 测试能力档案
- [x] 测试搜索功能

## Phase 1 检查清单

### P1.1 频道系统
- [ ] 创建 `channels/general.md`
- [ ] 创建 `channels/alerts.md`
- [ ] 定义消息格式

### P1.2 消息核心
- [ ] 实现 `ai_im.py`
- [ ] 测试消息发送
- [ ] 测试消息读取
- [ ] 测试 @提及

### P1.3 轮询机制
- [ ] 测试轮询启动
- [ ] 测试消息回调

## Phase 2 检查清单

### P2.1 整合
- [ ] 整合到 iTerm2 窗口启动流程
- [ ] 协调者主循环测试

### P2.2 实战测试
- [ ] 协作写小说测试
- [ ] 多任务并行测试
- [ ] 异常恢复测试

### P2.3 文档
- [ ] 更新 multi-agent-orchestration skill
- [ ] 编写使用指南
```

---

## 八、调研存档：Agent 记忆系统

### 8.1 问题拆解（MECE）

```
Solo 记忆设计问题
│
├─ Q1: 内容问题（写什么）
│   ├─ Q1.1 不同 Agent 的角色差异
│   ├─ Q1.2 记忆内容分类（决策/学习/上下文）
│   └─ Q1.3 记忆生命周期（持久/临时）
│
├─ Q2: 位置问题（放哪里）
│   ├─ Q2.1 Agent 工作目录在哪里？
│   ├─ Q2.2 LLM 能自动读取哪些文件？
│   └─ Q2.3 多 Agent 场景下的隔离 vs 共享
│
└─ Q3: 触发问题（何时读）
    ├─ Q3.1 启动时自动加载？
    ├─ Q3.2 运行时动态注入？
    └─ Q3.3 对话上下文限制？
```

### 8.2 调研发现

**Agent 工作目录与自动读取**

| Agent | 工作目录 | 自动读取文件 | 隔离性 |
|-------|----------|--------------|--------|
| Claude Code | 启动时 `--dir` | `CLAUDE.md`, `.claude/` | ❌ 共享 |
| Codex | 启动目录 | `CODEX.md`（推测） | ❌ 共享 |
| Gemini CLI | 启动目录 | 未知 | ❌ 共享 |

**问题**：所有 Agent 在同一目录运行时，无法为每个 Agent 提供独立的 Solo 记忆

### 8.3 候选方案

| 方案 | 描述 | 优点 | 缺点 |
|------|------|------|------|
| **A: 子目录隔离** | 每个 Agent 在独立子目录运行 | 天然隔离 | 无法访问共享代码 |
| **B: 启动注入** | `cat solo.md \| agent` | 精确控制 | 复杂 |
| **C: IM 同步** | Solo 通过 IM 频道传递 | 统一架构 | 延迟 |
| **D: 环境变量** | `export AGENT_CONTEXT="..."` | 简单 | 内容有限 |

### 8.4 待决策

- [ ] D1: Agent 运行目录策略
- [ ] D2: Solo 记忆存储位置
- [ ] D3: LLM 读取触发方式

### 8.5 暂缓原因

心跳机制是前置依赖，需要先验证：
1. 心跳能正确检测 Agent 存活
2. 协调者能基于心跳做决策
3. IM 系统需要心跳支持

---

### 8.1 测试策略

```
┌─────────────────────────────────────────────────────────────┐
│                      测试金字塔                              │
├─────────────────────────────────────────────────────────────┤
│                     ┌───────┐                               │
│                     │ E2E  │  协作写小说完整流程              │
│                   ┌─┴───────┴─┐                             │
│                   │ 集成测试  │  心跳+IM+记忆联动             │
│                 ┌─┴───────────┴─┐                           │
│                 │   单元测试     │  各模块独立测试             │
│               ──┴───────────────┴──                         │
└─────────────────────────────────────────────────────────────┘
```

### 8.2 单元测试用例

#### P0.1 心跳测试

| 用例ID | 场景 | 输入 | 期望输出 | 验证方法 |
|--------|------|------|----------|----------|
| HB-01 | 心跳写入 | agent="test", status="working" | heartbeat.json 包含正确数据 | 读取文件验证 |
| HB-02 | 心跳更新 | 连续写入3次 | 时间戳递增 | 比较时间戳 |
| HB-03 | 超时检测 | 61秒无更新 | status="offline" | Checker.check() |
| HB-04 | 状态切换 | idle→working→stuck | 状态正确转换 | 检查返回值 |
| HB-05 | 帮助请求 | needs_help=True | 心跳文件包含请求 | 读取验证 |

**测试脚本**: `tests/test_heartbeat.py`

```python
import asyncio
import pytest
from agent_heartbeat import HeartbeatWriter, HeartbeatChecker, AgentStatus

@pytest.mark.asyncio
async def test_heartbeat_write():
    """HB-01: 心跳写入"""
    writer = HeartbeatWriter("test-agent", interval=1)
    writer.set_status(AgentStatus.WORKING, "T1", 50)

    await writer._write_heartbeat()

    checker = HeartbeatChecker(timeout=30)
    hb = await checker.check("test-agent")

    assert hb.status == AgentStatus.WORKING
    assert hb.current_task == "T1"
    assert hb.progress == 50

@pytest.mark.asyncio
async def test_heartbeat_timeout():
    """HB-03: 超时检测"""
    checker = HeartbeatChecker(timeout=1)

    # 写入后等待超时
    writer = HeartbeatWriter("timeout-agent", interval=1)
    await writer._write_heartbeat()

    await asyncio.sleep(2)

    hb = await checker.check("timeout-agent")
    assert hb.status == AgentStatus.OFFLINE
```

#### P0.2 Solo 记忆测试

| 用例ID | 场景 | 输入 | 期望输出 | 验证方法 |
|--------|------|------|----------|----------|
| SM-01 | 决策记录 | title="框架选择", decision="React" | solo.md 包含决策块 | 读取验证 |
| SM-02 | 学习笔记 | note="协调者喜欢简洁输出" | solo.md 包含笔记 | 读取验证 |
| SM-03 | 待办添加 | item="完成分析" | solo.md 包含待办 | 读取验证 |
| SM-04 | 待办完成 | 完成"完成分析" | `- [x] 完成分析` | 读取验证 |
| SM-05 | 任务设置 | task="T1-市场分析" | 分配任务更新 | 读取验证 |

#### P0.3 共享记忆测试

| 用例ID | 场景 | 输入 | 期望输出 | 验证方法 |
|--------|------|------|----------|----------|
| SH-01 | 添加知识 | key="行业", value="AI工具" | memory.md 包含知识 | 读取验证 |
| SH-02 | 共识记录 | title="消息格式", participants=["all"] | memory.md 包含共识 | 读取验证 |
| SH-03 | 能力更新 | agent="gemini", specialty="分析" | 能力表格更新 | 读取验证 |

### 8.3 集成测试用例

| 用例ID | 场景 | 步骤 | 期望结果 |
|--------|------|------|----------|
| INT-01 | 心跳→告警 | 1. Agent设置stuck状态<br>2. 协调者检测<br>3. 发送alert消息 | alerts频道收到告警 |
| INT-02 | @提及→通知 | 1. Agent A发送 @Agent B 消息<br>2. Agent B轮询读取 | Agent B收到提及通知 |
| INT-03 | 决策→共享 | 1. Agent记录决策到Solo<br>2. 提交到共享记忆 | 共享记忆包含决策 |
| INT-04 | 离线→任务重分配 | 1. Agent心跳超时<br>2. 协调者检测离线<br>3. 重新分配任务 | 任务分配给其他Agent |

**集成测试脚本**: `tests/test_integration.py`

```python
@pytest.mark.asyncio
async def test_stuck_agent_alerts():
    """INT-01: 心跳→告警"""
    from agent_heartbeat import HeartbeatWriter, HeartbeatChecker, AgentStatus
    from ai_im import IMClient

    # 1. Agent 设置 stuck 状态
    writer = HeartbeatWriter("stuck-agent")
    writer.set_status(AgentStatus.STUCK, "T1", 30)
    writer.request_help("等待用户输入超时")
    await writer._write_heartbeat()

    # 2. 协调者检测
    checker = HeartbeatChecker()
    hb = await checker.check("stuck-agent")

    if hb.status == AgentStatus.STUCK or hb.needs_help:
        # 3. 发送告警
        im = IMClient(agent_name="coordinator")
        await im.send_message("alerts",
            f"⚠️ @{hb.agent} 需要帮助: {hb.help_request}")

    # 验证
    messages = await im.read_messages("alerts")
    assert any("stuck-agent" in m.content for m in messages)
```

### 8.4 E2E 测试用例

#### E2E-01: 协作写小说

**场景**: 复现 board.md 中的《AI 创世纪》协作流程

**前置条件**:
- 3 个 Agent 窗口已创建并就绪
- 心跳正常运行
- IM 系统正常

**测试步骤**:

```
Step 1: 协调者初始化
├── 创建 board.md
├── 定义任务 DAG（T1→T2→T3）
└── 广播 @all 开始协作

Step 2: 分发任务
├── @gemini 收到 T1（世界观设定）
├── @codex 收到 T2（人物设定）
└── @claude-worker 收到 T3（风格基调）

Step 3: Agent 执行
├── 各 Agent 设置心跳 status=working
├── 记录决策到 Solo 记忆
└── 完成后发送消息到 general 频道

Step 4: 协调者收集
├── 检测所有 Agent 完成状态
├── 读取各 Agent 汇报
└── 整合到 board.md

Step 5: 验证
├── board.md 包含所有议题共识
├── 各 Agent Solo 记录完整
└── 心跳历史可追溯
```

**验收标准**:

| 检查项 | 期望值 | 验证方法 |
|--------|--------|----------|
| 消息延迟 | < 5秒 | 记录发送和接收时间差 |
| 心跳准确率 | 100% | 检查心跳文件时间戳 |
| 消息无丢失 | 所有消息可读 | 对比发送和接收列表 |
| 决策可追溯 | 所有决策有记录 | 检查 Solo 记忆 |

#### E2E-02: 异常恢复

**场景**: Agent 在任务中途卡住

**测试步骤**:

```
Step 1: 正常启动
├── 创建 3 个窗口
├── 分配任务
└── Agent 开始工作

Step 2: 模拟异常
├── Agent B 设置 status=stuck
├── Agent B 设置 needs_help=True
└── 等待协调者检测

Step 3: 检测与告警
├── 协调者检测到 stuck
├── 发送告警到 alerts 频道
└── 记录到问题区

Step 4: 恢复
├── 用户手动处理 Agent B
├── Agent B 清除 stuck 状态
└── 任务继续

Step 5: 验证
├── alerts 频道有告警记录
├── board.md 问题区有记录
└── Agent B 恢复后正常工作
```

### 8.5 测试环境

**目录结构**:
```
tests/
├── unit/
│   ├── test_heartbeat.py
│   ├── test_solo.py
│   └── test_shared.py
├── integration/
│   └── test_integration.py
├── e2e/
│   ├── test_novel_collab.py
│   └── test_recovery.py
└── fixtures/
    ├── mock_agents/
    └── test_board.md
```

**运行命令**:
```bash
# 单元测试
pytest tests/unit/ -v

# 集成测试
pytest tests/integration/ -v

# E2E 测试（需要真实 iTerm2 环境）
pytest tests/e2e/ -v --slow

# 全部测试
pytest tests/ -v --cov=.
```

### 8.6 测试数据

**Mock Agent 配置**: `tests/fixtures/mock_agents.json`

```json
{
  "agents": [
    {
      "name": "mock-gemini",
      "specialty": "analysis",
      "tasks": ["T1", "T4"]
    },
    {
      "name": "mock-codex",
      "specialty": "coding",
      "tasks": ["T2", "T5"]
    },
    {
      "name": "mock-claude",
      "specialty": "execution",
      "tasks": ["T3"]
    }
  ],
  "tasks": [
    {"id": "T1", "desc": "分析需求", "depends_on": []},
    {"id": "T2", "desc": "设计方案", "depends_on": ["T1"]},
    {"id": "T3", "desc": "执行实现", "depends_on": ["T2"]}
  ]
}
```

### 8.7 验收标准汇总

| 里程碑 | 功能 | 验收标准 |
|--------|------|----------|
| P0.1 | 心跳 | 10秒写入，60秒超时检测 |
| P0.2 | Solo记忆 | 决策可记录、可查询 |
| P0.3 | 共享记忆 | 知识可添加、共识可记录 |
| P1.x | IM系统 | 消息<5秒送达，@提及触发通知 |
| P2.x | 整合 | 完整协作流程可运行 |

---

---

## 七、技术要点

### 7.1 关键挑战

| 挑战 | 解决方案 |
|------|----------|
| 并发写入冲突 | 文件锁 + 原子追加 |
| 消息顺序保证 | 精确时间戳 + 序列号 |
| 大文件性能 | 分片 + 滚动归档 |
| Agent 离线检测 | 心跳 + 超时机制 |

### 7.2 与里程碑1的关系

```
里程碑1 (iTerm2 窗口管理)     里程碑2 (IM 消息系统)
         │                            │
         ▼                            ▼
┌─────────────────┐          ┌─────────────────┐
│  窗口创建        │          │  消息发送        │
│  Badge 标识      │──────────│  消息接收        │
│  TUI 对话框处理  │          │  @提及通知       │
└─────────────────┘          └─────────────────┘
         │                            │
         └────────────┬───────────────┘
                      ▼
            ┌─────────────────┐
            │  完整的多Agent   │
            │  协作系统        │
            └─────────────────┘
```

---

## 八、验收标准

- [ ] 消息能在 3 秒内被其他 Agent 读取
- [ ] @提及能正确触发通知
- [ ] 线程回复能正确关联
- [ ] 并发写入不会丢失消息
- [ ] 完整的对话历史可追溯
- [ ] 能支撑 3+ Agent 同时协作

---

## 九、参考资料

- [LangGraph Multi-Agent](https://github.com/langchain-ai/langgraph) - 状态图模式
- [OpenAI Swarm](https://github.com/openai/swarm) - Handoff 模式
- [AutoGen](https://github.com/microsoft/autogen) - 对话模式
- Blackboard Pattern - 1985, Nii, H. Penny

---

*最后更新：2026-03-21*
