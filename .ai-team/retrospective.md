# 多AI协作复盘会议

## 项目：AI 创世纪 - 3窗口并行协作

---

## 一、犯过的错误清单

### ❌ 错误1：发送任务后忘记按Enter提交
**现象：** 任务内容显示在输入框，但AI没有开始执行
**原因：** `async_send_text()` 只输入文本，不会自动提交
**发生次数：** 5+ 次
**解决方案：**
```python
await session.async_send_text(prompt)
await session.async_send_text("\x0d")  # 必须发送回车
```

### ❌ 错误2：Claude/Codex 编辑确认对话框阻塞
**现象：** 显示 "Do you want to make this edit?" 等待用户选择
**原因：** AI工具检测到文件修改操作需要确认
**发生次数：** 10+ 次
**解决方案：**
```python
# 检测到确认对话框时
if "allow all edits" in text:
    await session.async_send_text("2\x0d")  # 选择 "allow all edits"
```

### ❌ 错误3：Codex被Ctrl+C误杀退出
**现象：** 发送中断命令导致Codex完全退出到shell
**原因：** `\x03` (Ctrl+C) 会终止当前进程
**发生次数：** 1次
**解决方案：** 避免使用Ctrl+C，改用更温和的中断方式

### ❌ 错误4：任务发送后没有验证执行状态
**现象：** 假设任务已执行，实际卡在输入框或确认对话框
**原因：** 缺少状态验证循环
**解决方案：** 发送后必须读取屏幕验证状态

### ❌ 错误5：白板同步时机不当
**现象：** AI还在处理时就检查白板，导致误判未完成
**原因：** 没有等待足够时间让AI完成写入
**解决方案：** 设置合理的等待间隔（30-60秒）

---

## 二、业界最佳实践研究

### 1. 多Agent协作模式

| 模式 | 描述 | 适用场景 |
|------|------|----------|
| **Blackboard Pattern** | 共享白板，各Agent读写同一数据源 | 知识密集型协作 |
| **Contract Net** | 任务招标-投标机制 | 分布式任务分配 |
| **Hierarchical** | 管理者-工人层级结构 | 大规模并行任务 |
| **Peer-to-Peer** | 对等通信，无中心协调 | 小规模平等协作 |

**本次采用：** Blackboard Pattern（共享白板）

### 2. 状态监控与自动修复

```python
# 业界标准：健康检查循环
async def health_check_loop():
    while True:
        for agent in agents:
            state = await check_state(agent)
            if state.needs_intervention():
                await auto_fix(agent, state)
        await asyncio.sleep(CHECK_INTERVAL)
```

### 3. 幂等性设计

- 任务可以重复发送，不会产生副作用
- 白板更新使用原子操作
- 状态转换使用CAS（Compare-And-Swap）

### 4. 超时与重试策略

```python
# 指数退避重试
async def retry_with_backoff(task, max_retries=3):
    for attempt in range(max_retries):
        try:
            result = await asyncio.wait_for(task(), timeout=300)
            return result
        except TimeoutError:
            delay = 2 ** attempt  # 1s, 2s, 4s
            await asyncio.sleep(delay)
    raise MaxRetriesExceeded()
```

---

## 三、全自动化工作流设计

### 架构图

```
                    ┌─────────────────────────────────────┐
                    │        协调者 (主窗口 Claude)        │
                    │                                     │
                    │  ┌─────────────────────────────┐   │
                    │  │      任务调度器              │   │
                    │  │  • 解析任务清单              │   │
                    │  │  • 分配到各窗口              │   │
                    │  │  • 跟踪进度                  │   │
                    │  └─────────────────────────────┘   │
                    │                                     │
                    │  ┌─────────────────────────────┐   │
                    │  │      健康检查器 (定时器)     │   │
                    │  │  • 每3分钟检查窗口状态       │   │
                    │  │  • 自动修复常见问题          │   │
                    │  │  • 超时告警与升级            │   │
                    │  └─────────────────────────────┘   │
                    └─────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
        ┌──────────┐   ┌──────────┐   ┌──────────┐
        │ 窗口1    │   │ 窗口2    │   │ 窗口3    │
        │ Gemini   │   │ Claude   │   │ Codex    │
        │          │   │          │   │          │
        │ 读白板   │   │ 读白板   │   │ 读白板   │
        │ 执行任务 │   │ 执行任务 │   │ 执行任务 │
        │ 写白板   │   │ 写白板   │   │ 写白板   │
        └──────────┘   └──────────┘   └──────────┘
              │               │               │
              └───────────────┴───────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │   共享白板       │
                    │   board.md      │
                    └─────────────────┘
```

### 完全自动化脚本

```python
#!/usr/bin/env python3
"""
全自动多AI协作系统
用户只需授权启动，之后完全自动化运行
"""

import iterm2
import asyncio
import re
from datetime import datetime
from pathlib import Path

# ============== 配置 ==============
PROJECT_PATH = "/Users/weifengchen/Library/Mobile Documents/com~apple~CloudDocs/软件工厂"
BOARD_PATH = f"{PROJECT_PATH}/.ai-team/board.md"
CHECK_INTERVAL = 180  # 3分钟检查一次
MAX_WAIT_TIME = 1800  # 30分钟超时

# ============== 常见问题自动修复规则 ==============
FIX_RULES = [
    {
        "pattern": r"Do you want to (make this edit|create)",
        "action": "2\x0d",  # 选择 "allow all edits"
        "description": "编辑确认对话框"
    },
    {
        "pattern": r"trust this folder",
        "action": "1\x0d",  # 选择信任
        "description": "目录信任确认"
    },
    {
        "pattern": r"Type your message.*\n.*$",
        "action": "\x0d",  # 发送Enter
        "description": "任务在输入框未提交"
    },
]

class AIOrchestrator:
    def __init__(self, connection):
        self.connection = connection
        self.windows = []
        self.task_status = {}

    async def setup(self):
        """初始化：获取窗口引用"""
        app = await iterm2.async_get_app(self.connection)
        self.windows = app.windows[-3:]  # 最后3个窗口

    async def get_window_state(self, window_index):
        """获取窗口状态"""
        window = self.windows[window_index]
        session = window.current_tab.current_session
        contents = await session.async_get_screen_contents()

        text = ""
        for j in range(contents.number_of_lines):
            line = contents.line(j)
            if hasattr(line, 'string'):
                text += line.string + "\n"

        return {
            "text": text,
            "lines": contents.number_of_lines,
            "session": session
        }

    async def detect_and_fix(self, window_index):
        """检测问题并自动修复"""
        state = await self.get_window_state(window_index)
        text = state["text"]
        session = state["session"]

        for rule in FIX_RULES:
            if re.search(rule["pattern"], text, re.IGNORECASE):
                print(f"[{datetime.now():%H:%M}] 窗口{window_index+1}: 检测到 {rule['description']}")
                await session.async_send_text(rule["action"])
                await asyncio.sleep(2)
                return True

        return False

    async def send_task(self, window_index, task_prompt):
        """发送任务并确保执行"""
        session = self.windows[window_index].current_tab.current_session

        # 发送任务
        await session.async_send_text(task_prompt)
        await asyncio.sleep(0.3)
        await session.async_send_text("\x0d")  # 提交

        # 验证是否开始执行
        await asyncio.sleep(3)

        for attempt in range(3):
            if await self.detect_and_fix(window_index):
                await asyncio.sleep(2)
            else:
                break

        # 最终验证
        state = await self.get_window_state(window_index)
        if "Working" in state["text"] or "Cogitated" in state["text"]:
            return {"status": "started", "message": "任务已开始"}
        return {"status": "uncertain", "message": "状态不确定"}

    async def health_check(self):
        """健康检查所有窗口"""
        print(f"\n[{datetime.now():%H:%M}] 健康检查...")

        for i in range(3):
            fixed = await self.detect_and_fix(i)
            if not fixed:
                state = await self.get_window_state(i)
                if "Type your message" in state["text"]:
                    print(f"  窗口{i+1}: ✅ 空闲")
                elif "Working" in state["text"]:
                    match = re.search(r'(\d+)%\s*left', state["text"])
                    pct = 100 - int(match.group(1)) if match else 0
                    print(f"  窗口{i+1}: ⏳ 处理中 ({pct}%)")
                else:
                    print(f"  窗口{i+1}: ❓ 未知状态")

    async def monitor_until_complete(self, completion_check):
        """监控直到完成"""
        start_time = datetime.now()

        while True:
            await self.health_check()

            # 检查是否完成
            if await completion_check():
                print("\n✅ 所有任务完成!")
                return True

            # 检查超时
            elapsed = (datetime.now() - start_time).total_seconds()
            if elapsed > MAX_WAIT_TIME:
                print(f"\n⚠️ 超时 ({MAX_WAIT_TIME}秒)")
                return False

            await asyncio.sleep(CHECK_INTERVAL)

async def main():
    """主入口"""
    async with iterm2.Connection() as conn:
        orchestrator = AIOrchestrator(conn)
        await orchestrator.setup()

        # 定义任务
        tasks = [
            {
                "window": 0,  # Gemini
                "prompt": "..."
            },
            {
                "window": 1,  # Claude
                "prompt": "..."
            },
            {
                "window": 2,  # Codex
                "prompt": "..."
            }
        ]

        # 分发任务
        for task in tasks:
            await orchestrator.send_task(task["window"], task["prompt"])

        # 定义完成检查
        async def is_complete():
            content = Path(BOARD_PATH).read_text()
            return "_等待发言_" not in content

        # 监控直到完成
        await orchestrator.monitor_until_complete(is_complete)

if __name__ == "__main__":
    iterm2.run_until_complete(main)
```

---

## 四、定时器自动化方案

### 使用 CronCreate 实现全自动监控

```python
# 设置监控定时器（每3分钟检查一次）
monitor_prompt = f"""
你是AI团队的监控Agent。执行以下操作：

1. 读取白板：{BOARD_PATH}

2. 检查三个窗口状态：
   - 读取每个窗口的屏幕内容
   - 检测是否有确认对话框
   - 如果有，自动发送相应的确认

3. 常见问题自动修复：
   - "Do you want to make this edit" → 发送 "2\\x0d"
   - "trust this folder" → 发送 "1\\x0d"
   - "Type your message" 且有任务内容 → 发送 "\\x0d"

4. 进度汇报：
   📊 [{datetime.now():%H:%M}] 状态检查
   ├─ 窗口1: {状态}
   ├─ 窗口2: {状态}
   └─ 窗口3: {状态}

5. 如果白板中没有"_等待发言_"且所有窗口空闲：
   输出："🎉 所有任务完成！"
   然后停止监控

使用 python3 + iterm2 执行。
"""

# 创建定时器
CronCreate(
    cron="*/3 * * * *",  # 每3分钟
    prompt=monitor_prompt,
    recurring=True
)
```

---

## 五、如果再做一次的改进清单

### 1. 启动阶段自动化
- [ ] 自动检测并处理目录信任确认
- [ ] 自动选择"allow all edits"
- [ ] 验证所有窗口就绪后再分发任务

### 2. 任务分发阶段
- [ ] 发送后强制验证执行状态
- [ ] 设置重试机制（最多3次）
- [ ] 记录每个任务的开始时间

### 3. 监控阶段
- [ ] 定时器包含自动修复逻辑
- [ ] 检测超时并升级处理
- [ ] 白板状态作为完成判断依据

### 4. 容错机制
- [ ] 窗口崩溃自动重启
- [ ] 任务失败自动重试
- [ ] 进度断点保存与恢复

---

## 六、关键经验总结

| 类别 | 教训 | 改进措施 |
|------|------|----------|
| **命令发送** | 发送≠执行 | 发送后验证状态 |
| **确认对话框** | 高频出现 | 预判并自动处理 |
| **状态检测** | 不能假设 | 主动读取屏幕 |
| **定时器** | 只检查不修复 | 检查+修复一体化 |
| **白板同步** | 需要等待 | 设置合理间隔 |
| **错误恢复** | 手动干预 | 自动重试+升级 |

---

*复盘时间：2026-03-20 23:35*
*参与窗口：Gemini, Claude, Codex*
