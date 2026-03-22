# SOP: P0.3 端到端真实交互测试

> 创建时间：2026-03-21
> 状态：⏳ 待执行
> 目标：验证真实多 Agent 协作场景下的记忆系统

---

## 一、测试理念

### 1.1 为什么单元测试不够？

```
❌ 单元测试验证的是：
   "函数调用后文件是否被修改"

✅ 真实场景验证的是：
   "Agent 在 iTerm 窗口中交互后，能否正确读写记忆"
```

### 1.2 真实使用场景

```
┌─────────────────────────────────────────────────────────────────┐
│                     真实交互流程                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   [iTerm 窗口]              [记忆文件]              [共享记忆]   │
│                                                                 │
│   codex> 今天我完成          solo.md ←────┐                      │
│          了重构任务...                     │                      │
│          记录: 完成重构      ──────────────┘                      │
│                                                                 │
│   gemini> 我分析完           solo.md                            │
│           成需求...                                              │
│           记录: 分析完成                                         │
│                                    ↓                            │
│   codex> 我们达成共识：                              memory.md   │
│          采用串行处理        ──────────────────────→ 共识记录    │
│                                                                 │
│   claude> 我需要了解         读取 memory.md ──→ 获取团队共识     │
│           项目知识...                                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 二、测试场景设计

### 2.1 场景矩阵（MECE）

| 场景 | 触发方式 | 预期结果 | 验证方法 |
|------|----------|----------|----------|
| **S1** | Agent 在 iTerm 中"写日记" | solo.md 更新 | 读取文件验证 |
| **S2** | Agent 触发"团队共识" | memory.md 共识区更新 | 读取文件验证 |
| **S3** | Agent 查询"团队知识" | 能正确回答 | 屏幕内容验证 |
| **S4** | Agent 添加"项目知识" | memory.md 知识区更新 | 读取文件验证 |
| **S5** | 多 Agent 并发写 | 无冲突，内容完整 | 文件完整性检查 |

### 2.2 测试流程

```
┌────────────────────────────────────────────────────────────────┐
│                     E2E 测试执行流程                            │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  Phase 1: 环境准备                                              │
│  ├── 启动 iTerm Manager                                        │
│  ├── 等待所有 Agent 就绪                                        │
│  └── 记录初始记忆文件状态                                        │
│                                                                │
│  Phase 2: Solo 记忆测试                                         │
│  ├── 向 codex 发送: "写日记：今天完成了心跳模块测试"              │
│  ├── 验证 codex/solo.md 包含该内容                              │
│  ├── 向 gemini 发送: "记录决策：选择 iTerm2 API 作为窗口管理"    │
│  └── 验证 gemini/solo.md 包含该决策                             │
│                                                                │
│  Phase 3: 共享记忆测试                                          │
│  ├── 向 codex 发送: "添加团队知识：AppleScript 是唯一可靠的      │
│  │                  回车键发送方式"                              │
│  ├── 验证 shared/memory.md 包含该知识                           │
│  ├── 向 gemini 发送: "记录共识：所有 Agent 必须等待 LLM 就绪     │
│  │                  后才能发送命令"                              │
│  └── 验证 shared/memory.md 包含该共识                           │
│                                                                │
│  Phase 4: 记忆查询测试                                          │
│  ├── 向 claude 发送: "查询团队知识：回车键如何发送？"            │
│  ├── 验证回答包含 "AppleScript"                                 │
│  ├── 向 codex 发送: "查询 gemini 的决策记录"                    │
│  └── 验证能访问其他 Agent 的 solo 记忆                          │
│                                                                │
│  Phase 5: 清理与报告                                            │
│  ├── 关闭 iTerm 窗口                                            │
│  ├── 生成测试报告                                               │
│  └── 恢复记忆文件（可选）                                        │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

---

## 三、测试脚本

### 3.1 核心测试脚本

创建 `test_e2e_memory.py`:

```python
#!/usr/bin/env python3
"""
P0.3 端到端真实交互测试

测试真实 iTerm 窗口中的 Agent 记忆交互：
- S1: 写日记（Solo 记忆）
- S2: 团队共识（共享记忆）
- S3: 查询知识（读取验证）
- S4: 添加知识（写入验证）
"""
import asyncio
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

try:
    import iterm2
except ImportError:
    print("Error: iterm2 module not installed.")
    sys.exit(1)


class E2EMemoryTest:
    def __init__(self):
        self.base_path = Path(__file__).parent
        self.agents = ["codex", "gemini", "claude"]
        self.sessions = {}  # name -> session
        self.results = []

    def log(self, test_id: str, passed: bool, message: str):
        """记录测试结果"""
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append((test_id, passed, message))
        print(f"  [{test_id}] {status} {message}")

    async def find_sessions(self, connection):
        """找到所有 Agent 的 session"""
        app = await iterm2.async_get_app(connection)

        for w in app.windows:
            for t in (w.tabs or []):
                for s in t.sessions:
                    name = (s.name or "").lower()
                    for agent in self.agents:
                        if agent in name:
                            self.sessions[agent] = s
                            break

        found = list(self.sessions.keys())
        print(f"找到 {len(found)} 个 Agent session: {found}")
        return len(found) == len(self.agents)

    async def send_and_wait(self, session, text: str, wait_seconds: int = 5) -> str:
        """发送文本并等待响应，返回屏幕内容"""
        # 发送文本
        await session.async_send_text(text)
        await asyncio.sleep(0.5)

        # 用 AppleScript 发送回车
        enter_script = '''
        tell application "iTerm2"
            activate
        end tell
        delay 0.3
        tell application "System Events"
            keystroke return
        end tell
        '''
        subprocess.run(["osascript", "-e", enter_script], capture_output=True, timeout=10)

        # 等待响应
        await asyncio.sleep(wait_seconds)

        # 获取屏幕内容
        contents = await session.async_get_screen_contents()
        return "\n".join([contents.line(l).string for l in range(contents.number_of_lines)])

    def read_memory_file(self, agent: str = None) -> str:
        """读取记忆文件"""
        if agent:
            path = self.base_path / ".ai-team" / "agents" / agent / "memory" / "MEMORY.md"
        else:
            path = self.base_path / ".ai-team" / "shared" / "memory.md"

        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""

    # ============================================
    # 测试用例
    # ============================================

    async def test_S1_write_diary(self, connection):
        """S1: Agent 写日记（Solo 记忆）"""
        print("\n[S1] Solo 记忆测试：写日记")

        if "codex" not in self.sessions:
            self.log("S1", False, "codex session 未找到")
            return

        session = self.sessions["codex"]

        # 记录初始状态
        initial_memory = self.read_memory_file("codex")

        # 发送写日记指令
        test_content = f"测试日记_{datetime.now().strftime('%H%M%S')}"
        prompt = f"请在你记忆文件的【学习笔记】部分添加一条记录：{test_content}"

        screen = await self.send_and_wait(session, prompt, wait_seconds=10)

        # 检查是否成功（Agent 应该确认已记录）
        passed = "已记录" in screen or "已添加" in screen or "完成" in screen
        self.log("S1-1", passed, f"写日记指令 {'成功' if passed else '失败'}")

        # 验证文件是否更新（需要等待 Agent 写入）
        await asyncio.sleep(3)
        updated_memory = self.read_memory_file("codex")
        file_updated = test_content in updated_memory or len(updated_memory) > len(initial_memory)
        self.log("S1-2", file_updated, f"记忆文件 {'已更新' if file_updated else '未更新'}")

    async def test_S2_team_consensus(self, connection):
        """S2: 团队共识（共享记忆）"""
        print("\n[S2] 共享记忆测试：团队共识")

        if "gemini" not in self.sessions:
            self.log("S2", False, "gemini session 未找到")
            return

        session = self.sessions["gemini"]

        # 记录初始状态
        initial_shared = self.read_memory_file()

        # 发送共识指令
        test_consensus = f"E2E测试共识_{datetime.now().strftime('%H%M%S')}"
        prompt = f"请在团队共享记忆(.ai-team/shared/memory.md)的【共识决策】部分添加一条：{test_consensus} - 参与者：all"

        screen = await self.send_and_wait(session, prompt, wait_seconds=10)

        # 检查是否成功
        passed = "已记录" in screen or "已添加" in screen or "完成" in screen
        self.log("S2-1", passed, f"共识指令 {'成功' if passed else '失败'}")

        # 验证文件
        await asyncio.sleep(3)
        updated_shared = self.read_memory_file()
        file_updated = test_consensus in updated_shared or len(updated_shared) > len(initial_shared)
        self.log("S2-2", file_updated, f"共享记忆 {'已更新' if file_updated else '未更新'}")

    async def test_S3_query_knowledge(self, connection):
        """S3: 查询团队知识"""
        print("\n[S3] 知识查询测试")

        if "claude" not in self.sessions:
            self.log("S3", False, "claude session 未找到")
            return

        session = self.sessions["claude"]

        # 查询已有的团队知识
        prompt = "@.ai-team/shared/memory.md 请告诉我，团队关于回车键发送的共识是什么？"

        screen = await self.send_and_wait(session, prompt, wait_seconds=10)

        # 验证回答包含关键信息
        passed = "AppleScript" in screen or "keystroke return" in screen
        self.log("S3", passed, f"知识查询 {'正确' if passed else '错误'}")

    async def test_S4_add_knowledge(self, connection):
        """S4: 添加项目知识"""
        print("\n[S4] 添加知识测试")

        if "claude" not in self.sessions:
            self.log("S4", False, "claude session 未找到")
            return

        session = self.sessions["claude"]

        # 记录初始状态
        initial_shared = self.read_memory_file()

        # 添加新知识
        test_knowledge = f"E2E测试知识_{datetime.now().strftime('%H%M%S')}"
        prompt = f"请在团队共享记忆的【项目知识】部分添加：测试知识={test_knowledge}"

        screen = await self.send_and_wait(session, prompt, wait_seconds=10)

        # 检查是否成功
        passed = "已添加" in screen or "完成" in screen
        self.log("S4-1", passed, f"添加知识指令 {'成功' if passed else '失败'}")

        # 验证文件
        await asyncio.sleep(3)
        updated_shared = self.read_memory_file()
        file_updated = test_knowledge in updated_shared
        self.log("S4-2", file_updated, f"知识文件 {'已更新' if file_updated else '未更新'}")

    # ============================================
    # 运行器
    # ============================================

    async def run_all(self, connection):
        """运行所有测试"""
        print("\n" + "="*60)
        print("  P0.3 端到端真实交互测试")
        print("="*60)

        # 找到所有 session
        print("\n[准备] 查找 Agent sessions...")
        if not await self.find_sessions(connection):
            print("❌ 未找到所有 Agent，请先运行 iTerm Manager")
            return False

        # 运行测试
        await self.test_S1_write_diary(connection)
        await self.test_S2_team_consensus(connection)
        await self.test_S3_query_knowledge(connection)
        await self.test_S4_add_knowledge(connection)

        # 汇总
        print("\n" + "="*60)
        passed = sum(1 for _, p, _ in self.results if p)
        total = len(self.results)
        print(f"  测试结果: {passed}/{total} 通过")
        print(f"  通过率: {passed/total*100:.1f}%")
        print("="*60)

        return passed == total


async def main():
    test = E2EMemoryTest()

    async with iterm2.Connection() as conn:
        success = await test.run_all(conn)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    iterm2.run_until_complete(main)
```

---

## 四、执行步骤

### 4.1 前置条件

```bash
# 1. 确认 iTerm Manager 已运行且所有 Agent 就绪
python3 iterm_manager.py test_solo_3agents.json

# 2. 等待所有 Agent 响应"我已记住"（约 60 秒）

# 3. 确认记忆文件存在
ls -la .ai-team/agents/*/memory/MEMORY.md
ls -la .ai-team/shared/memory.md
```

### 4.2 执行测试

```bash
# 运行 E2E 测试
python3 test_e2e_memory.py
```

### 4.3 预期输出

```
============================================================
  P0.3 端到端真实交互测试
============================================================

[准备] 查找 Agent sessions...
找到 3 个 Agent session: ['codex', 'gemini', 'claude']

[S1] Solo 记忆测试：写日记
  [S1-1] ✅ PASS 写日记指令 成功
  [S1-2] ✅ PASS 记忆文件 已更新

[S2] 共享记忆测试：团队共识
  [S2-1] ✅ PASS 共识指令 成功
  [S2-2] ✅ PASS 共享记忆 已更新

[S3] 知识查询测试
  [S3] ✅ PASS 知识查询 正确

[S4] 添加知识测试
  [S4-1] ✅ PASS 添加知识指令 成功
  [S4-2] ✅ PASS 知识文件 已更新

============================================================
  测试结果: 7/7 通过
  通过率: 100.0%
============================================================
```

---

## 五、验收标准

| 条件 | 阈值 | 说明 |
|------|------|------|
| S1 写日记 | ✅ | Agent 能更新自己的 solo 记忆 |
| S2 团队共识 | ✅ | Agent 能更新共享记忆 |
| S3 查询知识 | ✅ | Agent 能读取并回答共享知识 |
| S4 添加知识 | ✅ | Agent 能添加新知识到共享记忆 |
| **总通过率** | **100%** | 所有场景必须通过 |

---

## 六、问题记录

```markdown
| 问题ID | 场景 | 问题描述 | 严重程度 | 状态 |
|--------|------|----------|----------|------|
| - | - | - | - | - |
```
