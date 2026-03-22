#!/usr/bin/env python3
"""
Heartbeat Daemon - 心跳守护进程

用法：
    python3 heartbeat_daemon.py --agent codex --interval 10

    # 或作为后台进程
    python3 heartbeat_daemon.py --agent codex &
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

# 心跳目录
HEARTBEATS_DIR = Path(__file__).parent / ".ai-team" / "agents"


def write_heartbeat(agent_name: str, status: str = "working", task: str = "", progress: int = 0):
    """写入心跳 - 只更新 timestamp，保留其他字段"""
    heartbeat_dir = HEARTBEATS_DIR / agent_name
    heartbeat_dir.mkdir(parents=True, exist_ok=True)
    heartbeat_file = heartbeat_dir / "heartbeat.json"

    # 读取现有数据（如果存在）
    if heartbeat_file.exists():
        try:
            with open(heartbeat_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            data = {}
    else:
        data = {}

    # 只更新必要字段，保留其他
    data["agent"] = agent_name
    data["timestamp"] = datetime.now().isoformat()
    # 只在首次写入时设置默认值
    if "status" not in data:
        data["status"] = status
    if "current_task" not in data:
        data["current_task"] = task
    if "progress" not in data:
        data["progress"] = progress
    if "last_output" not in data:
        data["last_output"] = ""
    if "needs_help" not in data:
        data["needs_help"] = False
    if "help_request" not in data:
        data["help_request"] = None

    with open(heartbeat_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="Agent Heartbeat Daemon")
    parser.add_argument("--agent", required=True, help="Agent 名称（如 codex, gemini）")
    parser.add_argument("--interval", type=int, default=10, help="心跳间隔（秒）")
    parser.add_argument("--task", default="", help="当前任务 ID")
    parser.add_argument("--once", action="store_true", help="只写一次然后退出")

    args = parser.parse_args()

    print(f"[Heartbeat] {args.agent} 启动，间隔 {args.interval}s")

    if args.once:
        write_heartbeat(args.agent, "idle", args.task, 0)
        print(f"[Heartbeat] {args.agent} 写入一次心跳，退出")
        return

    try:
        while True:
            write_heartbeat(args.agent, "working", args.task, 0)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        write_heartbeat(args.agent, "offline", args.task, 0)
        print(f"\n[Heartbeat] {args.agent} 停止")


if __name__ == "__main__":
    main()
