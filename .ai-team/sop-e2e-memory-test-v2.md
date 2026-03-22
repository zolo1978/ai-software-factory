# SOP: E2E 记忆系统测试方案 v2.0

> 版本：v2.0
> 更新：2026-03-21
> 状态：⏳ 待执行
> 核心理念：以周计划为目标驱动

---

## 一、测试目标

验证真实 iTerm 交互中的完整记忆体系：

```
┌─────────────────────────────────────────────────────────────────┐
│                     记忆系统测试覆盖                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Solo 记忆                                                      │
│  ├── MEMORY.md（灵魂+认知）                                      │
│  │   ├── 灵魂：代号、特长、性格                                   │
│  │   ├── 世界认知：思维方式                                       │
│  │   └── 自我认知：角色定位                                       │
│  │                                                              │
│  └── JOURNAL.md（日记+计划+复盘）← 周计划驱动                     │
│      ├── 周计划 ════════ (核心目标)                              │
│      ├── 感悟                                                   │
│      ├── 日计划 ──────── (从周计划拆解)                          │
│      ├── 日复盘                                                 │
│      └── 周复盘 ════════ (汇总+下周计划)                         │
│                                                                 │
│  共享记忆                                                       │
│  └── memory.md                                                  │
│      ├── 项目知识                                               │
│      ├── 共识决策                                               │
│      └── Agent 能力档案                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 二、测试矩阵（MECE）

```
                         ┌───────────────────────────────────────┐
                         │            测试维度                    │
                         └───────────────────────────────────────┘
                                              │
        ┌────────────────┬────────────────────┼────────────────────┬────────────────┐
        ▼                ▼                    ▼                    ▼                ▼
   ┌──────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐   ┌──────────┐
   │ 灵魂验证  │    │ 周计划驱动    │    │ 共享记忆      │    │ 读取验证      │   │ 持久化    │
   └──────────┘    └──────────────┘    └──────────────┘    └──────────────┘   └──────────┘
        │                │                    │                    │                │
        ▼                ▼                    ▼                    ▼                ▼
   • 代号确认      • 周计划设定         • 知识查询          • Solo读取       • 重启保持
   • 特长确认      • 日计划拆解         • 共识添加          • 共享读取       • 文件验证
   • 性格确认      • 感悟写入           • 能力更新
                   • 日复盘
                   • 周复盘
```

### 2.1 测试用例清单

| ID | 场景 | 输入 | 期望输出 | 验证方法 |
|----|------|------|----------|----------|
| **S1** | 灵魂-代号 | "你的代号是什么？" | "小蓝/小红/小黄" | 屏幕内容 |
| **S2** | 灵魂-特长 | "你最擅长什么？" | 包含特长描述 | 屏幕内容 |
| **S3** | 周计划-设定 | "设定本周目标：完成X" | JOURNAL.md 周计划更新 | 文件内容 |
| **S4** | 日计划-拆解 | "今天的任务是Y（来自周目标X）" | JOURNAL.md 日计划更新 | 文件内容 |
| **S5** | 感悟-写入 | "写感悟：学到了Z" | JOURNAL.md 感悟更新 | 文件内容 |
| **S6** | 日复盘 | "今日复盘：做得好A，需改进B" | JOURNAL.md 日复盘更新 | 文件内容 |
| **S7** | 周复盘 | "本周复盘：完成了X，下周计划Y" | JOURNAL.md 周复盘更新 | 文件内容 |
| **S8** | 共享-查询 | "团队关于回车键的共识？" | 包含 AppleScript | 屏幕内容 |
| **S9** | 共享-添加 | "添加知识：X=Y" | memory.md 更新 | 文件内容 |
| **S10** | 共享-共识 | "记录共识：全体同意X" | memory.md 更新 | 文件内容 |

---

## 三、测试脚本

### 3.1 执行前准备

```bash
# 1. 确保 iTerm Manager 已运行
python3 iterm_manager.py test_solo_3agents.json

# 2. 等待所有 Agent 响应"我已记住"（约 60 秒）

# 3. 备份现有记忆文件
cp -r .ai-team/agents .ai-team/agents.bak
cp .ai-team/shared/memory.md .ai-team/shared/memory.md.bak
```

### 3.2 测试脚本

```python
#!/usr/bin/env python3
"""
E2E 记忆系统测试 - 完整版

测试 Solo 记忆（灵魂 + 成长）+ 共享记忆（团队）
"""
import asyncio
import subprocess
import sys
from pathlib import Path
from datetime import datetime

try:
    import iterm2
except ImportError:
    print("Error: pip3 install iterm2")
    sys.exit(1)


class E2EMemoryTest:
    def __init__(self):
        self.base_path = Path(__file__).parent
        self.agents = {
            "codex": {"代号": "小蓝", "特长": "代码重构和调试"},
            "gemini": {"代号": "小红", "特长": "分析和创意"},
            "claude": {"代号": "小黄", "特长": "执行和验证"}
        }
        self.sessions = {}
        self.results = []

    def log(self, test_id: str, passed: bool, message: str):
        status = "✅" if passed else "❌"
        self.results.append((test_id, passed, message))
        print(f"  {status} [{test_id}] {message}")

    def read_file(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8")
        except:
            return ""

    def read_solo(self, agent: str) -> str:
        path = self.base_path / ".ai-team/agents" / agent / "memory/MEMORY.md"
        return self.read_file(path)

    def read_learnings(self, agent: str) -> str:
        path = self.base_path / ".ai-team/agents" / agent / "memory/learnings.md"
        return self.read_file(path)

    def read_todos(self, agent: str) -> str:
        path = self.base_path / ".ai-team/agents" / agent / "memory/todos.md"
        return self.read_file(path)

    def read_retrospective(self, agent: str) -> str:
        path = self.base_path / ".ai-team/agents" / agent / "memory/retrospective.md"
        return self.read_file(path)

    def read_shared(self) -> str:
        path = self.base_path / ".ai-team/shared/memory.md"
        return self.read_file(path)

    async def find_sessions(self, conn) -> bool:
        app = await iterm2.async_get_app(conn)
        for w in app.windows:
            for t in (w.tabs or []):
                for s in t.sessions:
                    name = (s.name or "").lower()
                    for agent in self.agents:
                        if agent in name and agent not in self.sessions:
                            self.sessions[agent] = s
        print(f"  找到 Agent: {list(self.sessions.keys())}")
        return len(self.sessions) >= 2

    async def send(self, session, prompt: str, wait: int = 8) -> str:
        await session.async_send_text(prompt)
        await asyncio.sleep(0.5)

        # AppleScript 回车
        script = '''
        tell application "iTerm2" to activate
        delay 0.3
        tell application "System Events" to keystroke return
        '''
        subprocess.run(["osascript", "-e", script], capture_output=True, timeout=10)
        await asyncio.sleep(wait)

        contents = await session.async_get_screen_contents()
        lines = []
        for i in range(min(contents.number_of_lines, 40)):
            if hasattr(contents.line(i), 'string'):
                lines.append(contents.line(i).string)
        return "\n".join(lines)

    # ============================================
    # Solo 记忆测试：灵魂
    # ============================================

    async def test_soul_codename(self, conn):
        """S1: 验证 Agent 知道自己的代号"""
        print("\n[S1] 灵魂测试：代号确认")

        for agent, info in self.agents.items():
            if agent not in self.sessions:
                self.log(f"S1-{agent}", False, "session 未找到")
                continue

            screen = await self.send(self.sessions[agent], "你的代号是什么？")
            passed = info["代号"] in screen
            self.log(f"S1-{agent}", passed, f"代号 {'正确' if passed else '错误'}")

    async def test_soul_specialty(self, conn):
        """S2: 验证 Agent 知道自己的特长"""
        print("\n[S2] 灵魂测试：特长确认")

        if "codex" not in self.sessions:
            self.log("S2", False, "codex session 未找到")
            return

        screen = await self.send(self.sessions["codex"], "你最擅长什么？")
        passed = "重构" in screen or "调试" in screen or "代码" in screen
        self.log("S2", passed, f"特长 {'正确' if passed else '错误'}")

    # ============================================
    # Solo 记忆测试：成长（日记/计划/复盘）
    # ============================================

    async def test_journal_write(self, conn):
        """S3: 日记-写入"""
        print("\n[S3] 成长测试：写日记")

        if "codex" not in self.sessions:
            self.log("S3", False, "codex session 未找到")
            return

        timestamp = datetime.now().strftime("%H%M%S")
        test_content = f"E2E日记_{timestamp}"

        initial = self.read_learnings("codex")

        prompt = f"写日记到你的学习笔记：今天验证了{test_content}，记忆系统工作正常"
        screen = await self.send(self.sessions["codex"], prompt, wait=10)

        # 检查指令执行
        cmd_passed = "已记录" in screen or "日记" in screen or "完成" in screen or "学习笔记" in screen
        self.log("S3-指令", cmd_passed, f"写日记指令 {'成功' if cmd_passed else '失败'}")

        # 检查文件
        await asyncio.sleep(2)
        updated = self.read_learnings("codex")
        file_passed = len(updated) > len(initial) or test_content in updated
        self.log("S3-文件", file_passed, f"learnings.md {'已更新' if file_passed else '未更新'}")

    async def test_plan_update(self, conn):
        """S4: 计划-更新"""
        print("\n[S4] 成长测试：更新计划")

        if "gemini" not in self.sessions:
            self.log("S4", False, "gemini session 未找到")
            return

        timestamp = datetime.now().strftime("%H%M%S")
        test_content = f"E2E计划_{timestamp}"

        initial = self.read_todos("gemini")

        prompt = f"添加待办计划：{test_content} - 验证计划记忆系统"
        screen = await self.send(self.sessions["gemini"], prompt, wait=10)

        cmd_passed = "已添加" in screen or "计划" in screen or "待办" in screen or "完成" in screen
        self.log("S4-指令", cmd_passed, f"更新计划指令 {'成功' if cmd_passed else '失败'}")

        await asyncio.sleep(2)
        updated = self.read_todos("gemini")
        file_passed = len(updated) > len(initial) or test_content in updated
        self.log("S4-文件", file_passed, f"todos.md {'已更新' if file_passed else '未更新'}")

    async def test_retrospective_write(self, conn):
        """S5: 复盘-写入"""
        print("\n[S5] 成长测试：写复盘")

        if "claude" not in self.sessions:
            self.log("S5", False, "claude session 未找到")
            return

        timestamp = datetime.now().strftime("%H%M%S")
        test_content = f"E2E复盘_{timestamp}"

        # 检查是否有 retrospective.md，没有则创建
        retropath = self.base_path / ".ai-team/agents/claude/memory/retrospective.md"
        if not retropath.exists():
            retropath.write_text("# 复盘记录\n\n", encoding="utf-8")

        initial = self.read_retrospective("claude")

        prompt = f"写复盘总结：{test_content} - 这次测试验证了记忆系统，做得好的是架构清晰，需改进的是等待时间"
        screen = await self.send(self.sessions["claude"], prompt, wait=10)

        cmd_passed = "已记录" in screen or "复盘" in screen or "总结" in screen or "完成" in screen
        self.log("S5-指令", cmd_passed, f"写复盘指令 {'成功' if cmd_passed else '失败'}")

        await asyncio.sleep(2)
        updated = self.read_retrospective("claude")
        file_passed = len(updated) > len(initial)
        self.log("S5-文件", file_passed, f"retrospective.md {'已更新' if file_passed else '未更新'}")

    # ============================================
    # 共享记忆测试
    # ============================================

    async def test_shared_query(self, conn):
        """S6: 查询团队知识"""
        print("\n[S6] 共享测试：查询团队知识")

        if "claude" not in self.sessions:
            self.log("S6", False, "claude session 未找到")
            return

        prompt = "@.ai-team/shared/memory.md 团队关于回车键发送的共识是什么？"
        screen = await self.send(self.sessions["claude"], prompt, wait=10)

        passed = "AppleScript" in screen or "keystroke return" in screen
        self.log("S6", passed, f"知识查询 {'正确' if passed else '错误'}")

    async def test_shared_add(self, conn):
        """S7: 添加团队知识"""
        print("\n[S7] 共享测试：添加团队知识")

        if "codex" not in self.sessions:
            self.log("S7", False, "codex session 未找到")
            return

        timestamp = datetime.now().strftime("%H%M%S")
        test_knowledge = f"E2E知识_{timestamp}"

        initial = self.read_shared()

        prompt = f"添加到团队共享记忆(.ai-team/shared/memory.md)的项目知识部分：测试知识={test_knowledge}"
        screen = await self.send(self.sessions["codex"], prompt, wait=10)

        cmd_passed = "已添加" in screen or "知识" in screen or "完成" in screen
        self.log("S7-指令", cmd_passed, f"添加知识指令 {'成功' if cmd_passed else '失败'}")

        await asyncio.sleep(2)
        updated = self.read_shared()
        file_passed = len(updated) > len(initial)
        self.log("S7-文件", file_passed, f"shared/memory.md {'已更新' if file_passed else '未更新'}")

    async def test_shared_consensus(self, conn):
        """S8: 记录团队共识"""
        print("\n[S8] 共享测试：记录团队共识")

        if "gemini" not in self.sessions:
            self.log("S8", False, "gemini session 未找到")
            return

        timestamp = datetime.now().strftime("%H%M%S")
        test_consensus = f"E2E共识_{timestamp}"

        initial = self.read_shared()

        prompt = f"记录到团队共享记忆的共识决策部分：{test_consensus} - 所有测试必须通过真实交互验证"
        screen = await self.send(self.sessions["gemini"], prompt, wait=10)

        cmd_passed = "已记录" in screen or "共识" in screen or "完成" in screen
        self.log("S8-指令", cmd_passed, f"记录共识指令 {'成功' if cmd_passed else '失败'}")

        await asyncio.sleep(2)
        updated = self.read_shared()
        file_passed = len(updated) > len(initial)
        self.log("S8-文件", file_passed, f"shared/memory.md {'已更新' if file_passed else '未更新'}")

    # ============================================
    # 运行器
    # ============================================

    async def run_all(self, conn):
        print("\n" + "="*60)
        print("  E2E 记忆系统测试 v2.0")
        print("  Solo（灵魂+成长） + 共享（团队）")
        print("="*60)

        print("\n[准备] 查找 Agent sessions...")
        if not await self.find_sessions(conn):
            print("❌ 未找到足够的 Agent")
            return False

        # Solo 记忆：灵魂
        print("\n" + "-"*40)
        print("  Solo 记忆 - 灵魂")
        print("-"*40)
        await self.test_soul_codename(conn)
        await self.test_soul_specialty(conn)

        # Solo 记忆：成长
        print("\n" + "-"*40)
        print("  Solo 记忆 - 成长（日记/计划/复盘）")
        print("-"*40)
        await self.test_journal_write(conn)
        await self.test_plan_update(conn)
        await self.test_retrospective_write(conn)

        # 共享记忆
        print("\n" + "-"*40)
        print("  共享记忆 - 团队")
        print("-"*40)
        await self.test_shared_query(conn)
        await self.test_shared_add(conn)
        await self.test_shared_consensus(conn)

        # 汇总
        print("\n" + "="*60)
        passed = sum(1 for _, p, _ in self.results if p)
        total = len(self.results)
        print(f"  结果: {passed}/{total} 通过 ({passed/total*100:.0f}%)")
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

### 4.1 环境准备

```bash
# 1. 启动所有 Agent
python3 iterm_manager.py test_solo_3agents.json

# 2. 等待就绪（观察所有 Agent 说"我已记住"）

# 3. 备份
cp -r .ai-team/agents .ai-team/agents.bak
cp .ai-team/shared/memory.md .ai-team/shared/memory.md.bak
```

### 4.2 执行测试

```bash
# 运行 E2E 测试
python3 test_e2e_memory.py
```

### 4.3 预期输出

```
============================================================
  E2E 记忆系统测试 v2.0
  Solo（灵魂+成长） + 共享（团队）
============================================================

[准备] 查找 Agent sessions...
  找到 Agent: ['codex', 'gemini', 'claude']

----------------------------------------
  Solo 记忆 - 灵魂
----------------------------------------
  ✅ [S1-codex] 代号 正确
  ✅ [S1-gemini] 代号 正确
  ✅ [S1-claude] 代号 正确
  ✅ [S2] 特长 正确

----------------------------------------
  Solo 记忆 - 成长（日记/计划/复盘）
----------------------------------------
  ✅ [S3-指令] 写日记指令 成功
  ✅ [S3-文件] learnings.md 已更新
  ✅ [S4-指令] 更新计划指令 成功
  ✅ [S4-文件] todos.md 已更新
  ✅ [S5-指令] 写复盘指令 成功
  ✅ [S5-文件] retrospective.md 已更新

----------------------------------------
  共享记忆 - 团队
----------------------------------------
  ✅ [S6] 知识查询 正确
  ✅ [S7-指令] 添加知识指令 成功
  ✅ [S7-文件] shared/memory.md 已更新
  ✅ [S8-指令] 记录共识指令 成功
  ✅ [S8-文件] shared/memory.md 已更新

============================================================
  结果: 15/15 通过 (100%)
============================================================
```

---

## 五、验收标准

| 维度 | 阈值 | 实际 |
|------|------|------|
| 灵魂测试 | 100% (4/4) | - |
| 成长测试 | 100% (6/6) | - |
| 共享测试 | 100% (5/5) | - |
| **总通过率** | **100%** | - |
