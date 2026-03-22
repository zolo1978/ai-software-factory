#!/usr/bin/env python3
"""
Output Monitor - 监控 Agent 输出，自动更新心跳状态

用法：
    python3 output_monitor.py --agent codex --interval 5

功能：
    - 定期读取 iTerm2 窗口中 Agent 的输出
    - 检测关键词：stuck, help, error, failed 等
    - 检测到后自动更新心跳状态
"""
import argparse
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

HEARTBEATS_DIR = Path(__file__).parent / ".ai-team" / "agents"

# 关键词 -> 心跳状态映射
KEYWORDS = {
    # 请求帮助
    "need help": {"status": "stuck", "needs_help": True, "help_request": "Detected: need help"},
    "i'm stuck": {"status": "stuck", "needs_help": True, "help_request": "Detected: I'm stuck"},
    "help me": {"status": "stuck", "needs_help": True, "help_request": "Detected: help me"},
    "cannot proceed": {"status": "stuck", "needs_help": True, "help_request": "Detected: cannot proceed"},
    
    # 错误状态
    "error:": {"status": "stuck", "needs_help": True, "help_request": "Detected error"},
    "failed:": {"status": "stuck", "needs_help": True, "help_request": "Detected failure"},
    "exception": {"status": "stuck", "needs_help": True, "help_request": "Detected exception"},
    
    # 特殊信号
    "NEEDS_HELP": {"status": "stuck", "needs_help": True, "help_request": "Agent signal: NEEDS_HELP"},
    "999": {"status": "stuck", "needs_help": True, "help_request": "Agent signal: 999"},
    
    # 工作状态
    "working on": {"status": "working"},
    "completed": {"status": "idle", "progress": 100},
    "done": {"status": "idle", "progress": 100},
}


def get_agent_output(agent_name: str) -> str:
    """通过 AppleScript 读取 iTerm2 窗口中 Agent 的输出"""
    script = f'''
tell application "iTerm2"
    repeat with w in windows
        repeat with t in tabs of w
            repeat with s in sessions of t
                if name of s contains "{agent_name}" then
                    return contents of s
                end if
            end repeat
        end repeat
    end repeat
end tell
'''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout.lower() if result.returncode == 0 else ""
    except Exception:
        return ""


def update_heartbeat(agent_name: str, updates: dict) -> None:
    """更新心跳文件"""
    heartbeat_file = HEARTBEATS_DIR / agent_name / "heartbeat.json"
    
    if heartbeat_file.exists():
        with open(heartbeat_file, 'r') as f:
            data = json.load(f)
    else:
        data = {"agent": agent_name, "timestamp": "", "status": "idle"}
    
    for key, value in updates.items():
        data[key] = value
    
    data["timestamp"] = datetime.now().isoformat()
    
    with open(heartbeat_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"[Monitor] {agent_name}: updated {updates}")


def check_keywords(output: str, seen_hashes: set) -> dict:
    """检测关键词，返回需要更新的字段"""
    # 用 hash 避免重复检测同一段内容
    output_hash = hash(output[-500:])  # 只看最后500字符
    
    if output_hash in seen_hashes:
        return None
    
    seen_hashes.add(output_hash)
    
    for keyword, updates in KEYWORDS.items():
        if keyword.lower() in output:
            return updates
    
    return None


def monitor_agent(agent_name: str, interval: int = 5) -> None:
    """监控 Agent 输出"""
    print(f"[Monitor] Starting monitor for {agent_name}, interval={interval}s")
    
    seen_hashes = set()
    last_output_len = 0
    
    try:
        while True:
            output = get_agent_output(agent_name)
            
            # 只在输出有变化时检测
            if len(output) != last_output_len:
                last_output_len = len(output)
                
                updates = check_keywords(output, seen_hashes)
                if updates:
                    update_heartbeat(agent_name, updates)
            
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print(f"\n[Monitor] Stopped monitoring {agent_name}")


def main():
    parser = argparse.ArgumentParser(description="Monitor Agent output and update heartbeat")
    parser.add_argument("--agent", required=True, help="Agent name")
    parser.add_argument("--interval", type=int, default=5, help="Check interval (seconds)")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    
    args = parser.parse_args()
    
    if args.once:
        output = get_agent_output(args.agent)
        print(f"Output length: {len(output)}")
        updates = check_keywords(output, set())
        if updates:
            update_heartbeat(args.agent, updates)
            print(f"Updated: {updates}")
        else:
            print("No keywords detected")
    else:
        monitor_agent(args.agent, args.interval)


if __name__ == "__main__":
    main()
