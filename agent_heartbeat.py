#!/usr/bin/env python3
"""
Agent Heartbeat System - Agent 心跳系统

MECE 拆分：
- P0.1.3.1: 常量与枚举
- P0.1.3.2: HeartbeatWriter 类
- P0.1.3.3: 状态更新方法
- P0.1.3.4: 文件写入方法
- P0.1.3.5: 循环启动方法
"""
from __future__ import annotations

# === P0.1.3.1: 常量与枚举 ===

from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import Optional
import json

# 默认心跳目录
HEARTBEATS_DIR = Path(__file__).parent / ".ai-team" / "agents"

# 默认心跳间隔（秒）
DEFAULT_INTERVAL = 10

# 默认超时（秒）
DEFAULT_TIMEOUT = 60


class AgentStatus:
    """Agent 状态枚举"""
    IDLE = "idle"           # 空闲，可分配任务
    WORKING = "working"     # 工作中
    WAITING = "waiting"     # 等待输入/确认
    STUCK = "stuck"         # 卡住，需要帮助
    OFFLINE = "offline"     # 离线（仅检测端使用）


# === P0.1.3.2: HeartbeatWriter 类骨架 ===

class HeartbeatWriter:
    """
    心跳写入器 - Agent 端使用

    职责：
    - 管理本 Agent 的心跳状态
    - 定时写入心跳文件
    - 提供状态更新接口
    """

    def __init__(self, agent_name: str, interval: int = DEFAULT_INTERVAL):
        """
        初始化心跳写入器

        Args:
            agent_name: Agent 名称（如 gemini, codex）
            interval: 心跳间隔（秒），默认 10
        """
        self.agent_name = agent_name
        self.interval = interval
        self.heartbeat_file = HEARTBEATS_DIR / agent_name / "heartbeat.json"

        # 内部状态
        self._status = AgentStatus.IDLE
        self._task = ""
        self._progress = 0
        self._last_output = ""
        self._needs_help = False
        self._help_request = None
        self._running = False

    # === P0.1.3.3: 状态更新方法 ===

    def set_status(self, status: str, task: str = "", progress: int = 0) -> None:
        """
        更新 Agent 状态

        Args:
            status: 状态值（使用 AgentStatus 常量）
            task: 当前任务 ID
            progress: 任务进度 (0-100)
        """
        self._status = status
        self._task = task
        self._progress = max(0, min(100, progress))

    def set_output(self, output: str) -> None:
        """
        更新最后输出摘要

        Args:
            output: 输出内容（会被截断到 200 字符）
        """
        self._last_output = output[:200] if output else ""

    def request_help(self, message: str) -> None:
        """
        请求帮助（自动设置 stuck 状态）

        Args:
            message: 帮助请求详情
        """
        self._needs_help = True
        self._help_request = message
        self._status = AgentStatus.STUCK

    def clear_help(self) -> None:
        """清除帮助请求"""
        self._needs_help = False
        self._help_request = None

    # === P0.1.3.4: 文件写入方法 ===

    def _build_heartbeat_data(self) -> dict:
        """
        构建心跳数据字典

        Returns:
            心跳数据字典，符合 heartbeat.schema.json
        """
        return {
            "agent": self.agent_name,
            "timestamp": datetime.now().isoformat(),
            "status": self._status,
            "current_task": self._task,
            "progress": self._progress,
            "last_output": self._last_output,
            "needs_help": self._needs_help,
            "help_request": self._help_request
        }

    def _write_heartbeat(self) -> None:
        """
        同步写入心跳文件

        创建目录（如不存在）并写入 JSON
        """
        import json

        # 确保目录存在
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)

        # 构建数据
        data = self._build_heartbeat_data()

        # 写入文件
        with open(self.heartbeat_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # === P0.1.3.5: 循环启动方法 ===

    def start(self) -> None:
        """
        启动心跳循环（同步版本）

        在后台线程中运行心跳写入循环
        """
        import time
        import threading

        self._running = True
        print(f"[Heartbeat] {self.agent_name} 启动，间隔 {self.interval}s")

        def _loop():
            while self._running:
                try:
                    self._write_heartbeat()
                except Exception as e:
                    print(f"[Heartbeat] 写入错误: {e}")
                time.sleep(self.interval)
            print(f"[Heartbeat] {self.agent_name} 停止")

        thread = threading.Thread(target=_loop, daemon=True)
        thread.start()

    def stop(self) -> None:
        """停止心跳循环"""
        self._running = False


# === P0.1.4: HeartbeatChecker 读取模块 ===

@dataclass
class Heartbeat:
    """心跳数据结构"""
    agent: str
    timestamp: str
    status: str = AgentStatus.IDLE
    current_task: str = ""
    progress: int = 0
    last_output: str = ""
    needs_help: bool = False
    help_request: Optional[str] = None

    @property
    def is_alive(self) -> bool:
        """是否存活（非离线）"""
        return self.status != AgentStatus.OFFLINE

    @property
    def is_stuck(self) -> bool:
        """是否卡住"""
        return self.status == AgentStatus.STUCK or self.needs_help


class HeartbeatChecker:
    """
    心跳检测器 - 协调者使用

    职责：
    - 读取 Agent 心跳文件
    - 检测超时和离线状态
    - 提供批量检测接口
    """

    def __init__(self, timeout: int = DEFAULT_TIMEOUT):
        """
        初始化检测器

        Args:
            timeout: 超时时间（秒），默认 60
        """
        self.timeout = timeout

    # === P0.1.4.2: check 方法 ===

    def check(self, agent_name: str) -> Heartbeat:
        """
        检查单个 Agent 心跳

        Args:
            agent_name: Agent 名称

        Returns:
            Heartbeat 对象，如果离线则 status=offline
        """
        heartbeat_file = HEARTBEATS_DIR / agent_name / "heartbeat.json"

        # 文件不存在
        if not heartbeat_file.exists():
            return Heartbeat(
                agent=agent_name,
                timestamp="",
                status=AgentStatus.OFFLINE
            )

        try:
            with open(heartbeat_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            heartbeat = Heartbeat(
                agent=data.get("agent", agent_name),
                timestamp=data.get("timestamp", ""),
                status=data.get("status", AgentStatus.IDLE),
                current_task=data.get("current_task", ""),
                progress=data.get("progress", 0),
                last_output=data.get("last_output", ""),
                needs_help=data.get("needs_help", False),
                help_request=data.get("help_request")
            )

            # 检查超时
            if heartbeat.timestamp:
                last_time = datetime.fromisoformat(heartbeat.timestamp)
                elapsed = (datetime.now() - last_time).total_seconds()
                if elapsed > self.timeout:
                    heartbeat.status = AgentStatus.OFFLINE

            return heartbeat

        except Exception as e:
            return Heartbeat(
                agent=agent_name,
                timestamp="",
                status=AgentStatus.OFFLINE
            )

    # === P0.1.4.3: check_all 方法 ===

    def check_all(self, agents: list[str]) -> dict[str, Heartbeat]:
        """
        批量检查多个 Agent

        Args:
            agents: Agent 名称列表

        Returns:
            {agent_name: Heartbeat} 字典
        """
        return {agent: self.check(agent) for agent in agents}

    def get_online_agents(self, agents: list[str]) -> list[str]:
        """
        获取在线 Agent 列表

        Args:
            agents: Agent 名称列表

        Returns:
            在线的 Agent 名称列表
        """
        results = self.check_all(agents)
        return [agent for agent, hb in results.items() if hb.is_alive]

    def get_stuck_agents(self, agents: list[str]) -> list[Heartbeat]:
        """
        获取卡住的 Agent 列表

        Args:
            agents: Agent 名称列表

        Returns:
            卡住的 Heartbeat 列表
        """
        results = self.check_all(agents)
        return [hb for hb in results.values() if hb.is_stuck]
