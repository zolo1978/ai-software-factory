#!/usr/bin/env python3
"""Agent 主动更新心跳 - 由 Agent 调用"""
import json
import sys
from datetime import datetime
from pathlib import Path

HEARTBEAT_FILE = Path(__file__).parent / "heartbeat.json"

def update_heartbeat(status: str = None, task: str = None, progress: int = None, 
                     needs_help: bool = None, help_request: str = None):
    """更新心跳状态"""
    if HEARTBEAT_FILE.exists():
        with open(HEARTBEAT_FILE, 'r') as f:
            data = json.load(f)
    else:
        data = {"agent": "codex", "timestamp": "", "status": "idle"}
    
    if status is not None:
        data["status"] = status
    if task is not None:
        data["current_task"] = task
    if progress is not None:
        data["progress"] = progress
    if needs_help is not None:
        data["needs_help"] = needs_help
    if help_request is not None:
        data["help_request"] = help_request
    
    data["timestamp"] = datetime.now().isoformat()
    
    with open(HEARTBEAT_FILE, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"[Heartbeat] 已更新: status={data['status']}, needs_help={data.get('needs_help', False)}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", help="状态: idle/working/waiting/stuck")
    parser.add_argument("--task", help="当前任务")
    parser.add_argument("--progress", type=int, help="进度 0-100")
    parser.add_argument("--needs-help", action="store_true", help="请求帮助")
    parser.add_argument("--help-request", help="帮助请求内容")
    args = parser.parse_args()
    
    update_heartbeat(
        status=args.status,
        task=args.task,
        progress=args.progress,
        needs_help=args.needs_help if args.needs_help else None,
        help_request=args.help_request
    )
