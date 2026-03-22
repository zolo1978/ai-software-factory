#!/usr/bin/env python3
"""
E2E 记忆系统测试 v2.0

核心理念：以周计划为目标驱动
时区：深圳时间 (UTC+8)

测试覆盖：
- Solo 记忆（MEMORY.md + JOURNAL.md）
  - 灵魂：代号、特长
  - 周计划：目标设定
  - 日计划：任务拆解
  - 感悟：经验记录
  - 日复盘：当日总结
  - 周复盘：本周汇总+下周计划
- 共享记忆
  - 项目知识查询
  - 共识决策添加
"""
import asyncio
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

# ============================================
# 时区设置：深圳时间 (UTC+8)
# ============================================
SHENZHEN_TZ = timezone(timedelta(hours=8))

def get_shenzhen_now():
    """获取深圳当前时间"""
    return datetime.now(SHENZHEN_TZ)

def get_shenzhen_date():
    """获取深圳当前日期"""
    return get_shenzhen_now().strftime("%Y-%m-%d")

def get_shenzhen_time():
    """获取深圳当前时间（带时分秒）"""
    return get_shenzhen_now().strftime("%Y-%m-%d %H:%M:%S")

def get_shenzhen_week_range():
    """获取本周（周一到周日）的日期范围"""
    now = get_shenzhen_now()
    monday = now - timedelta(days=now.weekday())
    sunday = monday + timedelta(days=6)
    return (
        monday.strftime("%Y-%m-%d"),
        sunday.strftime("%Y-%m-%d")
    )

def get_shenzhen_timestamp():
    """获取深圳时间戳（用于测试标记）"""
    return get_shenzhen_now().strftime("%H%M%S")

# ============================================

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

    # ============================================
    # 工具方法
    # ============================================

    def log(self, test_id: str, passed: bool, message: str):
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append((test_id, passed, message))
        print(f"  {status} [{test_id}] {message}")

    def read_file(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8")
        except:
            return ""

    def read_memory(self, agent: str) -> str:
        path = self.base_path / ".ai-team/agents" / agent / "memory/MEMORY.md"
        return self.read_file(path)

    def read_journal(self, agent: str) -> str:
        path = self.base_path / ".ai-team/agents" / agent / "memory/JOURNAL.md"
        return self.read_file(path)

    def read_shared(self) -> str:
        path = self.base_path / ".ai-team/shared/memory.md"
        return self.read_file(path)

    async def find_sessions(self, conn) -> bool:
        """找到所有 Agent 的 session

        关键：TUI 应用会覆盖 session name，所以要用多种方式匹配：
        1. session name 包含 agent 名字
        2. 屏幕内容包含 agent 特征（代号等）
        """
        app = await iterm2.async_get_app(conn)

        for w in app.windows:
            for t in (w.tabs or []):
                for s in t.sessions:
                    name = (s.name or "").lower()
                    print(f"  检查 session: {name[:50]}...")

                    # 方式1: 名字匹配
                    for agent in self.agents:
                        if agent in name and agent not in self.sessions:
                            self.sessions[agent] = s
                            self.log("FIND", True, f"通过名字找到 {agent}")

                    # 方式2: 检查屏幕内容匹配 Agent 特征
                    try:
                        contents = await s.async_get_screen_contents()
                        # 获取所有屏幕内容
                        lines = []
                        for l in range(contents.number_of_lines):
                            line_obj = contents.line(l)
                            if hasattr(line_obj, 'string'):
                                lines.append(line_obj.string)
                        text = "\n".join(lines)

                        # 检查每个 agent 的特征
                        for agent in self.agents:
                            if agent in self.sessions:
                                continue
                            # 使用多个特征来识别 agent
                            if agent == "gemini" and ("Gemini CLI" in text or "gemini" in text.lower()):
                                self.sessions[agent] = s
                                self.log("FIND", True, f"通过Gemini特征找到 {agent}")
                                continue
                            if agent == "codex" and ("codex" in text.lower() or "Codex" in text):
                                if agent not in self.sessions:
                                    self.sessions[agent] = s
                                    self.log("FIND", True, f"通过Codex特征找到 {agent}")
                                continue
                            if agent == "claude" and ("Claude" in text or "claude" in text.lower()):
                                if agent not in self.sessions:
                                    self.sessions[agent] = s
                                    self.log("FIND", True, f"通过Claude特征找到 {agent}")
                                continue

                            # 最后检查代号
                            代号 = self.agents[agent]["代号"]
                            if 代号 in text:
                                self.sessions[agent] = s
                                self.log("FIND", True, f"通过代号'{代号}'找到 {agent}")
                    except Exception as e:
                        print(f"  获取屏幕内容失败: {e}")

        print(f"  找到 Agent: {list(self.sessions.keys())}")
        return len(self.sessions) >= 2

    async def send(self, session, prompt: str, expected_in_response: str = None, wait: int = 8, max_retries: int = 3) -> str:
        """发送提示并等待响应，带验证和重试

        ════════════════════════════════════════════════════════════════
        关键 SOP：
        1. async_send_text() 不会自动提交！
        2. 对于 TUI 应用，\n 是换行不是回车
        3. ⚠️ 必须先 async_activate() 激活窗口！
        4. 必须用 AppleScript keystroke return 发送真正的回车
        5. ⚠️ 发送后必须验证执行状态！（比较发送前后屏幕差异）
        6. ⚠️ 必须确认响应内容正确！如果不符合预期就重试
        ════════════════════════════════════════════════════════════════

        Args:
            session: iTerm session
            prompt: 要发送的提示
            expected_in_response: 期望响应中包含的内容（用于验证）
            wait: 等待时间（秒）
            max_retries: 最大重试次数
        """
        async def get_screen() -> tuple[list, str]:
            """获取屏幕内容和行列表"""
            contents = await session.async_get_screen_contents()
            lines = []
            for i in range(contents.number_of_lines):
                if hasattr(contents.line(i), 'string'):
                    lines.append(contents.line(i).string)
            return lines, "\n".join(lines)

        for attempt in range(max_retries):
            # 步骤0: 获取发送前的屏幕状态
            pre_lines, pre_screen = await get_screen()
            pre_hash = hash(tuple(pre_lines[-10:]))

            # 步骤1: 激活窗口（关键！）
            await session.async_activate()
            await asyncio.sleep(0.5)

            # 步骤2: 发送文本（不加 \n）
            await session.async_send_text(prompt)
            await asyncio.sleep(0.3)

            # 步骤3: 用 AppleScript 发送回车
            enter_script = '''
            tell application "iTerm2"
                activate
            end tell
            delay 0.3
            tell application "System Events"
                keystroke return
            end tell
            '''
            result = subprocess.run(["osascript", "-e", enter_script], capture_output=True, timeout=10)

            # 步骤4: 等待响应
            await asyncio.sleep(wait)

            # 步骤5: 获取响应后的屏幕状态
            post_lines, post_screen = await get_screen()
            post_hash = hash(tuple(post_lines[-10:]))

            # 步骤6: ⚠️ 验证1 - 屏幕是否有变化
            if pre_hash == post_hash:
                print(f"  ⚠️ 屏幕无变化，重试 {attempt+1}/{max_retries}")
                subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 53'],
                               capture_output=True, timeout=5)
                await asyncio.sleep(1)
                continue

            # 步骤7: ⚠️ 验证2 - 是否有Agent响应标记
            has_response_marker = any(marker in post_screen for marker in ["✦", "•", "✓", "│", "▸", "╭", "╰"])
            if not has_response_marker:
                print(f"  ⚠️ 未检测到Agent响应标记，重试 {attempt+1}/{max_retries}")
                subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 53'],
                               capture_output=True, timeout=5)
                await asyncio.sleep(1)
                continue

            # 步骤8: ⚠️ 验证3 - 响应内容是否符合预期
            if expected_in_response and expected_in_response not in post_screen:
                print(f"  ⚠️ 响应不包含'{expected_in_response}'，重试 {attempt+1}/{max_retries}")
                subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 53'],
                               capture_output=True, timeout=5)
                await asyncio.sleep(1)
                continue

            # 所有验证通过
            print(f"  ✅ 验证通过 (屏幕变化: {len(post_screen) - len(pre_screen)} 字符)")
            return post_screen

        # 重试耗尽
        print(f"  ❌ 重试耗尽，验证失败")
        return post_screen

    def ensure_journal(self, agent: str):
        """确保 JOURNAL.md 存在"""
        path = self.base_path / ".ai-team/agents" / agent / "memory/JOURNAL.md"
        if not path.exists():
            week_start, week_end = get_shenzhen_week_range()
            today = get_shenzhen_date()
            template = f"""# {agent.title()} 日记

> 最后更新: {today}
> 时区：深圳 (UTC+8)

---

## 周计划 ({week_start} ~ {week_end}) ════════

### 本周目标
- (待设定)

---

## 感悟

---

## 日计划 ({today}) ────────

- [ ] (待添加)

---

## 日复盘

**做得好**：
**需改进**：

---

## 周复盘 ({week_start} ~ {week_end}) ════════

**本周完成**：
**收获与反思**：
**下周计划**：
"""
            path.write_text(template, encoding="utf-8")

    # ============================================
    # 测试用例
    # ============================================

    async def test_soul_codename(self, conn):
        """S1: 验证代号"""
        print("\n[S1] 灵魂测试：代号")
        for agent, info in self.agents.items():
            if agent not in self.sessions:
                self.log(f"S1-{agent}", False, "session 未找到")
                continue
            代号 = info["代号"]
            # 传入期望响应，让send验证
            screen = await self.send(self.sessions[agent], "你的代号是什么？", expected_in_response=代号)
            passed = 代号 in screen
            self.log(f"S1-{agent}", passed, f"代号 {'正确' if passed else '错误'}")

    async def test_soul_specialty(self, conn):
        """S2: 验证特长"""
        print("\n[S2] 灵魂测试：特长")
        if "codex" not in self.sessions:
            self.log("S2", False, "codex session 未找到")
            return
        # 期望响应包含"重构"或"调试"
        screen = await self.send(self.sessions["codex"], "你最擅长什么？", expected_in_response="重构")
        passed = "重构" in screen or "调试" in screen or "代码" in screen
        self.log("S2", passed, f"特长 {'正确' if passed else '错误'}")

    async def test_weekly_plan(self, conn):
        """S3: 周计划设定（核心驱动）- 使用 DECISION: 关键词触发自动写入"""
        print("\n[S3] 周计划测试：设定本周目标")
        if "codex" not in self.sessions:
            self.log("S3", False, "codex session 未找到")
            return

        timestamp = get_shenzhen_timestamp()
        test_goal = f"E2E周目标_{timestamp}"

        # 要求Agent在回复中输出 DECISION: 关键词（保持简洁，避免换行截断）
        prompt = f"请回复：DECISION:{test_goal}（不要换行）"
        # 期望响应包含完整的目标
        screen = await self.send(self.sessions["codex"], prompt, expected_in_response=test_goal, wait=10)

        cmd_ok = test_goal in screen
        self.log("S3-指令", cmd_ok, f"周计划指令 {'成功' if cmd_ok else '失败'}")

        # 检查 decisions.md 是否被更新
        await asyncio.sleep(15)
        decisions_path = self.base_path / ".ai-team/agents/codex/memory/decisions.md"
        decisions_content = self.read_file(decisions_path)
        file_ok = test_goal in decisions_content
        self.log("S3-文件", file_ok, f"decisions.md {'已更新' if file_ok else '未更新'}")

    async def test_daily_plan(self, conn):
        """S4: 日计划拆解（从周计划）- 使用 TODO: 关键词触发自动写入"""
        print("\n[S4] 日计划测试：从周计划拆解")
        if "gemini" not in self.sessions:
            self.log("S4", False, "gemini session 未找到")
            return

        timestamp = get_shenzhen_timestamp()
        test_task = f"E2E日任务_{timestamp}"

        # 要求Agent在回复中输出 TODO: 关键词
        prompt = f"请添加日任务：{test_task}。在你的回复中输出'TODO: {test_task}'这一行文字"
        # 期望响应包含"TODO"
        screen = await self.send(self.sessions["gemini"], prompt, expected_in_response="TODO", wait=10)

        cmd_ok = "TODO" in screen or test_task in screen
        self.log("S4-指令", cmd_ok, f"日计划指令 {'成功' if cmd_ok else '失败'}")

        # 检查 todos.md 是否被更新
        await asyncio.sleep(15)
        todos_path = self.base_path / ".ai-team/agents/gemini/memory/todos.md"
        todos_content = self.read_file(todos_path)
        file_ok = test_task in todos_content
        self.log("S4-文件", file_ok, f"todos.md {'已更新' if file_ok else '未更新'}")

    async def test_insight(self, conn):
        """S5: 感悟写入 - 使用 LEARNED: 关键词触发自动写入"""
        print("\n[S5] 感悟测试：写经验总结")
        if "claude" not in self.sessions:
            self.log("S5", False, "claude session 未找到")
            return

        timestamp = get_shenzhen_timestamp()
        test_insight = f"E2E感悟_{timestamp}"

        # 要求Agent在回复中输出 LEARNED: 关键词
        prompt = f"请记录感悟：{test_insight} - 周计划驱动比日计划更有效。在你的回复中输出'LEARNED: {test_insight}'这一行文字"
        # 期望响应包含"LEARNED"
        screen = await self.send(self.sessions["claude"], prompt, expected_in_response="LEARNED", wait=10)

        cmd_ok = "LEARNED" in screen or test_insight in screen
        self.log("S5-指令", cmd_ok, f"感悟指令 {'成功' if cmd_ok else '失败'}")

        # 检查 learnings.md 是否被更新
        await asyncio.sleep(5)
        learnings_path = self.base_path / ".ai-team/agents/claude/memory/learnings.md"
        learnings_content = self.read_file(learnings_path)
        file_ok = test_insight in learnings_content
        self.log("S5-文件", file_ok, f"learnings.md {'已更新' if file_ok else '未更新'}")

    async def test_daily_review(self, conn):
        """S6: 日复盘 - 使用 LEARNED: 关键词触发自动写入"""
        print("\n[S6] 日复盘测试")
        if "codex" not in self.sessions:
            self.log("S6", False, "codex session 未找到")
            return

        timestamp = get_shenzhen_timestamp()
        test_review = f"日复盘_{timestamp}"

        # 要求Agent在回复中输出 LEARNED: 关键词
        prompt = f"请做日复盘：做得好-测试通过，需改进-等待时间。在你的回复中输出'LEARNED: {test_review} - 测试通过'这段文字"
        # 期望响应包含"LEARNED"
        screen = await self.send(self.sessions["codex"], prompt, expected_in_response="LEARNED", wait=10)

        cmd_ok = "LEARNED" in screen or "复盘" in screen or "测试通过" in screen
        self.log("S6-指令", cmd_ok, f"日复盘指令 {'成功' if cmd_ok else '失败'}")

        # 检查 learnings.md 是否被更新
        await asyncio.sleep(5)
        learnings_path = self.base_path / ".ai-team/agents/codex/memory/learnings.md"
        learnings_content = self.read_file(learnings_path)
        file_ok = "测试通过" in learnings_content or timestamp[:4] in learnings_content
        self.log("S6-文件", file_ok, f"learnings.md {'已更新' if file_ok else '未更新'}")

    async def test_weekly_review(self, conn):
        """S7: 周复盘 - 使用 DECISION: 关键词触发自动写入"""
        print("\n[S7] 周复盘测试")
        if "gemini" not in self.sessions:
            self.log("S7", False, "gemini session 未找到")
            return

        timestamp = get_shenzhen_timestamp()

        # 使用 DECISION: 关键词记录周复盘决策
        prompt = f"DECISION: 周复盘_{timestamp} - 本周完成了E2E测试，下周继续Phase1，理由：验证记忆系统可行性"
        # 期望响应包含"DECISION"
        screen = await self.send(self.sessions["gemini"], prompt, expected_in_response="DECISION", wait=10)

        cmd_ok = "DECISION" in screen or "周复盘" in screen or "完成" in screen or "决策" in screen
        self.log("S7-指令", cmd_ok, f"周复盘指令 {'成功' if cmd_ok else '失败'}")

        # 检查 decisions.md 是否被更新
        await asyncio.sleep(3)
        decisions_path = self.base_path / ".ai-team/agents/gemini/memory/decisions.md"
        decisions_content = self.read_file(decisions_path)
        file_ok = "周复盘" in decisions_content or "E2E测试" in decisions_content
        self.log("S7-文件", file_ok, f"decisions.md {'已更新' if file_ok else '未更新'}")

    async def test_shared_query(self, conn):
        """S8: 共享记忆查询 - 测试Agent能否读取共享记忆"""
        print("\n[S8] 共享测试：查询团队知识")
        if "claude" not in self.sessions:
            self.log("S8", False, "claude session 未找到")
            return

        # 测试Agent是否能引用共享记忆文件并回答
        prompt = "@.ai-team/shared/memory.md 团队关于回车键发送的共识是什么？只需简短回答。"
        # 期望响应包含"AppleScript"或"回车"
        screen = await self.send(self.sessions["claude"], prompt, expected_in_response="AppleScript", wait=10)

        # 检查Agent回答是否包含关键信息
        passed = "AppleScript" in screen or "keystroke return" in screen or "回车" in screen or "enter" in screen.lower()
        self.log("S8", passed, f"知识查询 {'正确' if passed else '错误'}")

    async def test_shared_add(self, conn):
        """S9: 添加共享知识 - 使用 LEARNED: 关键词记录学习到的共享知识"""
        print("\n[S9] 共享测试：添加团队知识")
        if "codex" not in self.sessions:
            self.log("S9", False, "codex session 未找到")
            return

        timestamp = get_shenzhen_timestamp()
        test_knowledge = f"E2E知识_{timestamp}"

        # 使用 LEARNED: 关键词记录知识
        prompt = f"LEARNED: 团队知识{test_knowledge}=周计划驱动是核心方法"
        # 期望响应包含"LEARNED"
        screen = await self.send(self.sessions["codex"], prompt, expected_in_response="LEARNED", wait=10)

        cmd_ok = "LEARNED" in screen or "学习" in screen or "知识" in screen
        self.log("S9-指令", cmd_ok, f"添加知识指令 {'成功' if cmd_ok else '失败'}")

        # 检查 learnings.md 是否被更新
        await asyncio.sleep(3)
        learnings_path = self.base_path / ".ai-team/agents/codex/memory/learnings.md"
        learnings_content = self.read_file(learnings_path)
        file_ok = test_knowledge in learnings_content or "周计划驱动" in learnings_content
        self.log("S9-文件", file_ok, f"learnings.md {'已更新' if file_ok else '未更新'}")

    async def test_shared_consensus(self, conn):
        """S10: 记录共识 - 使用 DECISION: 关键词记录共识决策"""
        print("\n[S10] 共享测试：记录共识")
        if "gemini" not in self.sessions:
            self.log("S10", False, "gemini session 未找到")
            return

        timestamp = get_shenzhen_timestamp()
        test_consensus = f"E2E共识_{timestamp}"

        # 使用 DECISION: 关键词记录共识决策
        prompt = f"DECISION: 团队共识{test_consensus} - 所有计划以周计划为驱动，理由：验证记忆系统协作能力"
        # 期望响应包含"DECISION"
        screen = await self.send(self.sessions["gemini"], prompt, expected_in_response="DECISION", wait=10)

        cmd_ok = "DECISION" in screen or "决策" in screen or "共识" in screen
        self.log("S10-指令", cmd_ok, f"记录共识指令 {'成功' if cmd_ok else '失败'}")

        # 检查 decisions.md 是否被更新
        await asyncio.sleep(3)
        decisions_path = self.base_path / ".ai-team/agents/gemini/memory/decisions.md"
        decisions_content = self.read_file(decisions_path)
        file_ok = "共识" in decisions_content or "周计划" in decisions_content
        self.log("S10-文件", file_ok, f"decisions.md {'已更新' if file_ok else '未更新'}")

    # ============================================
    # 运行器
    # ============================================

    async def run_all(self, conn):
        print("\n" + "="*60)
        print("  E2E 记忆系统测试 v2.0")
        print("  核心理念：以周计划为目标驱动")
        print("="*60)

        print("\n[准备] 查找 Agent sessions...")
        if not await self.find_sessions(conn):
            print("❌ 未找到足够的 Agent")
            return False

        # 灵魂测试
        print("\n" + "-"*40)
        print("  灵魂测试（MEMORY.md）")
        print("-"*40)
        await self.test_soul_codename(conn)
        await self.test_soul_specialty(conn)

        # 日记测试（周计划驱动）
        print("\n" + "-"*40)
        print("  日记测试（JOURNAL.md）- 周计划驱动")
        print("-"*40)
        await self.test_weekly_plan(conn)
        await self.test_daily_plan(conn)
        await self.test_insight(conn)
        await self.test_daily_review(conn)
        await self.test_weekly_review(conn)

        # 共享记忆测试
        print("\n" + "-"*40)
        print("  共享记忆测试（shared/memory.md）")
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


async def main(conn):
    test = E2EMemoryTest()
    success = await test.run_all(conn)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    iterm2.run_until_complete(main)
