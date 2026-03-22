#!/usr/bin/env python3
"""串行检查每个 Agent 的记忆响应状态"""
import time
import subprocess
import iterm2

def send_enter_via_applescript():
    """用 AppleScript 发送真实回车键"""
    script = '''
    tell application "iTerm2"
        activate
    end tell
    delay 0.3
    tell application "System Events"
        keystroke return
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, timeout=10)
    return result.returncode == 0

async def check_and_fix_agents(connection):
    """串行检查每个 Agent，如果未执行则发送回车"""
    app = await iterm2.async_get_app(connection)

    agents = ["codex", "gemini", "claude"]

    for agent_name in agents:
        print(f"\n{'='*50}")
        print(f"检查 {agent_name}...")
        print(f"{'='*50}")

        # 找到对应的 session
        target_session = None
        for w in app.windows:
            for t in w.tabs if w.tabs else []:
                for s in t.sessions:
                    if agent_name in (s.name or "").lower():
                        target_session = s
                        break

        if not target_session:
            print(f"❌ 未找到 {agent_name} session")
            continue

        # 获取屏幕内容
        contents = await target_session.async_get_screen_contents()
        text = "\n".join([contents.line(l).string for l in range(contents.number_of_lines)])

        # 检查是否已响应
        if "我已记住" in text or "我已记住" in text:
            print(f"✅ {agent_name} 已响应记忆提示")
        elif "›" in text and "请阅读" in text:
            print(f"⏳ {agent_name} 记忆提示未执行，发送回车...")
            send_enter_via_applescript()
            time.sleep(3)
            # 重新检查
            contents = await target_session.async_get_screen_contents()
            text = "\n".join([contents.line(l).string for l in range(contents.number_of_lines)])
            if "我已记住" in text:
                print(f"✅ {agent_name} 现在已响应")
            else:
                print(f"❌ {agent_name} 仍未响应")
        else:
            print(f"❓ {agent_name} 状态未知")
            print(f"最近内容: {text[-300:]}")

        # 每个检查后等待
        time.sleep(2)

if __name__ == "__main__":
    iterm2.run_until_complete(check_and_fix_agents)
