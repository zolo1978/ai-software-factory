#!/usr/bin/env python3
"""
Memory Monitor - 监控 Agent 输出，自动更新 Solo 记忆

用法：
    python3 memory_monitor.py --agent codex --interval 5

功能：
    - 检测 DECISION: 关键词 → 追加到 decisions.md
    - 检测 LEARNED: 关键词 → 追加到 learnings.md
    - 检测 TODO: 关键词 → 追加到 todos.md

与 output_monitor.py 配合：
    - output_monitor.py: 监控心跳状态
    - memory_monitor.py: 监控记忆内容
"""
import argparse
import hashlib
import re
import subprocess
import time
from pathlib import Path

# 导入 agent_solo 模块
import sys
sys.path.insert(0, str(Path(__file__).parent))
from agent_solo import SoloMemory

# 记忆关键词正则（匹配到换行符）
# 只捕获 DECISION:/TODO:/LEARNED: 后面同一行的内容
MEMORY_PATTERNS = {
    "decision": re.compile(r'DECISION:\s*([^\n]+)', re.IGNORECASE),
    "learned": re.compile(r'LEARNED:\s*([^\n]+)', re.IGNORECASE),
    "todo": re.compile(r'TODO:\s*([^\n]+)', re.IGNORECASE),
}


# Agent 标识符映射（用于在屏幕内容中识别 Agent）
AGENT_MARKERS = {
    "codex": ["CODEX", "codex", "OpenAI"],
    "gemini": ["Gemini CLI", "gemini", "GEMINI"],
    "claude": ["Claude", "claude", "CLAUDE"],
}


def get_agent_output(agent_name: str) -> str:
    """通过 AppleScript 读取 iTerm2 窗口中 Agent 的输出

    注意：TUI 应用会覆盖 session name，所以需要通过屏幕内容匹配
    """
    markers = AGENT_MARKERS.get(agent_name, [agent_name])

    # 构建匹配条件：检查屏幕内容是否包含 agent 标识符
    script = '''
tell application "iTerm2"
    repeat with w in windows
        repeat with t in tabs of w
            repeat with s in sessions of t
                set content to contents of s
                -- 检查内容是否包含 agent 标识符
                if content is not "" then
                    return content
                end if
            end repeat
        end repeat
    end repeat
end tell
'''

    try:
        # 先获取所有 session 的内容
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0 or not result.stdout:
            return ""

        # 由于 AppleScript 不能动态检查多个标记，我们遍历所有 session
        # 然后在 Python 中匹配
        all_sessions_script = '''
tell application "iTerm2"
    set result to ""
    repeat with w in windows
        repeat with t in tabs of w
            repeat with s in sessions of t
                set result to result & "===SESSION_START===" & contents of s & "===SESSION_END==="
            end repeat
        end repeat
    end repeat
    return result
end tell
'''
        all_result = subprocess.run(
            ["osascript", "-e", all_sessions_script],
            capture_output=True,
            text=True,
            timeout=10
        )

        if all_result.returncode != 0 or not all_result.stdout:
            return ""

        # 解析并匹配正确的 session
        sessions = all_result.stdout.split("===SESSION_START===")
        for session_content in sessions:
            session_content = session_content.replace("===SESSION_END===", "")
            # 检查是否包含该 agent 的标识符
            for marker in markers:
                if marker in session_content:
                    return session_content

        return ""

    except Exception as e:
        print(f"[MemoryMonitor] Error getting output: {e}")
        return ""


def extract_memory_items(output: str, seen_hashes: set) -> dict:
    """
    从输出中提取记忆项

    Args:
        output: Agent 输出文本
        seen_hashes: 已处理的哈希集合

    Returns:
        {"decision": [...], "learned": [...], "todo": [...]}
    """
    results = {"decision": [], "learned": [], "todo": []}

    for item_type, pattern in MEMORY_PATTERNS.items():
        matches = pattern.findall(output)
        for match in matches:
            content = match.strip()
            if content:
                # 用内容哈希去重
                content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
                if content_hash not in seen_hashes:
                    seen_hashes.add(content_hash)
                    results[item_type].append(content)

    return results


def update_memory(agent_name: str, items: dict) -> int:
    """
    更新 Solo 记忆

    Args:
        agent_name: Agent 名称
        items: 记忆项字典

    Returns:
        更新的条目数
    """
    memory = SoloMemory(agent_name)
    count = 0

    for decision in items.get("decision", []):
        if memory.append_decision(decision):
            count += 1
            print(f"[Memory] {agent_name} 决策: {decision[:50]}...")

    for learning in items.get("learned", []):
        if memory.append_learning(learning):
            count += 1
            print(f"[Memory] {agent_name} 学习: {learning[:50]}...")

    for todo in items.get("todo", []):
        if memory.append_todo(todo):
            count += 1
            print(f"[Memory] {agent_name} 待办: {todo[:50]}...")

    return count


def monitor_agent(agent_name: str, interval: int = 5) -> None:
    """持续监控 Agent 输出"""
    print(f"[MemoryMonitor] 开始监控 {agent_name}，间隔 {interval}s")

    seen_hashes = set()
    last_output_len = 0

    try:
        while True:
            output = get_agent_output(agent_name)

            # 只在输出有变化时检测
            if len(output) != last_output_len:
                last_output_len = len(output)

                items = extract_memory_items(output, seen_hashes)
                if any(items.values()):
                    count = update_memory(agent_name, items)
                    if count > 0:
                        print(f"[MemoryMonitor] 更新了 {count} 条记忆")

            time.sleep(interval)

    except KeyboardInterrupt:
        print(f"\n[MemoryMonitor] 停止监控 {agent_name}")


def main():
    parser = argparse.ArgumentParser(description="Monitor Agent output and update solo memory")
    parser.add_argument("--agent", required=True, help="Agent name")
    parser.add_argument("--interval", type=int, default=5, help="Check interval (seconds)")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--test", action="store_true", help="Test with sample output")

    args = parser.parse_args()

    if args.test:
        # 测试模式
        test_output = """
Some output here...
DECISION: 选择混合心跳模式
More output...
LEARNED: AppleScript 可能被输入法干扰
TODO: 完成 P0.2 Solo Memory
"""
        items = extract_memory_items(test_output, set())
        print(f"Extracted: {items}")
        count = update_memory(args.agent, items)
        print(f"Updated {count} items")
        return

    if args.once:
        output = get_agent_output(args.agent)
        print(f"Output length: {len(output)}")
        items = extract_memory_items(output, set())
        if any(items.values()):
            count = update_memory(args.agent, items)
            print(f"Updated {count} items")
        else:
            print("No memory items detected")
    else:
        monitor_agent(args.agent, args.interval)


if __name__ == "__main__":
    main()
