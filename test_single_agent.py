#!/usr/bin/env python3
"""
测试单个 Agent 的记忆注入 - 确保 Enter 键正确执行
"""
import asyncio
import subprocess
import iterm2

async def test_single_agent():
    async with iterm2.Connection() as conn:
        app = await iterm2.async_get_app(conn)

        # 找到 codex session
        target_session = None
        for w in app.windows:
            for t in w.tabs if w.tabs else []:
                for s in t.sessions:
                    name = s.name or ""
                    if "codex" in name.lower():
                        target_session = s
                        break

        if not target_session:
            print("❌ 未找到 codex session")
            return

        print(f"✅ 找到 codex session: {target_session.session_id[:20]}...")

        # 发送记忆提示（不带任何换行）
        memory_prompt = "@.ai-team/agents/codex/memory/MEMORY.md 请阅读你的记忆文件，记住你的代号和特长，然后说我已记住"
        await target_session.async_send_text(memory_prompt)
        print(f"📝 已发送记忆提示文本")

        await asyncio.sleep(1)

        # 检查当前状态
        contents = await target_session.async_get_screen_contents()
        text = "\n".join([contents.line(l).string for l in range(min(contents.number_of_lines, 20))])
        print(f"\n当前屏幕内容（最后500字符）:")
        print(text[-500:])

        # 用 AppleScript 发送真正的回车键
        print("\n发送回车键...")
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
        print(f"AppleScript 结果: returncode={result.returncode}")
        if result.stderr:
            print(f"错误: {result.stderr.decode()}")

        await asyncio.sleep(5)

        # 再次检查状态
        contents = await target_session.async_get_screen_contents()
        text = "\n".join([contents.line(l).string for l in range(min(contents.number_of_lines, 40))])
        print(f"\n发送回车后的屏幕内容:")
        print(text[-1500:])

        # 检查是否已执行
        if "我已记住" in text or "代号" in text:
            print("\n✅ Agent 已响应记忆提示!")
        elif "›" in text and "请阅读" in text:
            print("\n❌ 记忆提示未执行（仍在等待回车）")
        else:
            print("\n❓ 状态未知")

if __name__ == "__main__":
    iterm2.run_until_complete(test_single_agent)
