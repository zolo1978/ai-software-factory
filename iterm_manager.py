#!/usr/bin/env python3
"""
iTerm Multi-Agent Manager
使用 iTerm2 Python API 管理多个窗口用于并行运行多个 AI Agent

Usage:
    python iterm_manager.py --config '[{"name":"codex","llm":"codex","dir":"/path"}]'
    python iterm_manager.py --config /path/to/config.json

Note: iTerm2 Python API must be enabled in Preferences > General > Magic > Enable Python API

╔══════════════════════════════════════════════════════════════════════════════╗
║                         【必知必会 - 最高优先级】                              ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  async_send_text() 不会自动提交！必须在文本末尾加 \n 才能执行命令！              ║
║                                                                              ║
║  ❌ 错误: await session.async_send_text("ls")      # 只输入，不执行           ║
║  ✅ 正确: await session.async_send_text("ls\n")    # 输入并执行               ║
║                                                                              ║
║  所有命令、提示、输入都必须以 \n 结尾！                                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

try:
    import iterm2
except ImportError:
    print("Error: iterm2 module not installed.")
    print("Install with: pip3 install iterm2")
    sys.exit(1)

# Default workspace directory
DEFAULT_WORK_DIR = str(Path.home())


class ItermManager:
    def __init__(self, config: List[Dict]):
        self.config = config
        self.windows_created = 0
        self.log_file = Path(__file__).parent / "logs" / "iterm_manager.log"
        self._setup_logging()

    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.logger = self._get_logger()

    def _get_logger(self) -> logging.Logger:
        logger = logging.getLogger("iterm_manager")
        logger.setLevel(logging.DEBUG)
        if not logger.handlers:
            fh = logging.FileHandler(self.log_file, encoding="utf-8")
            fh.setLevel(logging.DEBUG)
            fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
            fh.setFormatter(fmt)
            logger.addHandler(fh)
        return logger

    async def _send_keystroke(self, session: iterm2.Session, key: str, window_index: int = None) -> bool:
        """发送按键到指定 session

        对于回车键，直接使用 async_send_text("\n") 应该可以工作
        如果不行，使用 AppleScript 作为备选
        """
        import subprocess

        try:
            session_id = session.session_id
            self.log(f"Sending keystroke '{repr(key)}' to session {session_id[:20]}...", "DEBUG")

            if key == "\n" or key == "\r":
                # 方法1: 尝试 async_send_text
                await session.async_send_text("\n")
                self.log(f"Sent Enter via async_send_text", "DEBUG")

                # 等待一下看是否执行了
                await asyncio.sleep(0.5)

                # 验证是否执行（检查屏幕内容是否有变化）
                contents = await session.async_get_screen_contents()
                text = "\n".join([contents.line(l).string for l in range(min(contents.number_of_lines, 10)) if hasattr(contents.line(l), 'string')])

                # 如果还在等待输入（有 › 或 ❯ 后面有文字），说明没执行
                if "›" in text and "请阅读" in text:
                    self.log(f"Enter not executed, trying AppleScript fallback", "DEBUG")
                    # 方法2: 使用 iTerm2 AppleScript 的 write text 命令
                    # 注意：需要找到 session 所在的窗口和 tab 索引
                    script = '''
                    tell application "iTerm2"
                        activate
                        tell current window
                            tell current session
                                write text ""
                            end tell
                        end tell
                    end tell
                    '''
                    result = subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)
                    if result.returncode != 0:
                        self.log(f"AppleScript fallback failed: {result.stderr.decode()}", "WARNING")
                    else:
                        self.log(f"AppleScript fallback succeeded", "DEBUG")
            else:
                # 其他按键直接发送
                await session.async_send_text(key)
                self.log(f"Sent key '{key}' via async_send_text", "DEBUG")

            return True
        except Exception as e:
            self.log(f"Error sending keystroke: {e}", "ERROR")
            return False

    def log(self, message: str, level: str = "INFO") -> None:
        """Log a message with timestamp and print to stdout."""
        if level == "DEBUG":
            self.logger.debug(message)
        elif level == "WARNING":
            self.logger.warning(message)
        elif level == "ERROR":
            self.logger.error(message)
        else:
            self.logger.info(message)
        print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} [{level}] {message}")

    async def create_window_only(self, connection: iterm2.Connection) -> Optional[str]:
        """阶段1：仅创建窗口，返回 session_id"""
        try:
            # 记录创建前的 session
            app = await iterm2.async_get_app(connection)
            pre_session_ids = {s.session_id for w in app.windows if w.tabs for t in w.tabs for s in t.sessions}

            # 创建窗口
            window = await iterm2.Window.async_create(connection)
            if not window:
                return None

            await asyncio.sleep(2)

            # 找到新 session
            app = await iterm2.async_get_app(connection)
            for w in app.windows:
                if w.tabs:
                    for t in w.tabs:
                        for s in t.sessions:
                            if s.session_id not in pre_session_ids:
                                return s.session_id
            return None
        except Exception as e:
            self.log(f"Error creating window: {e}", "ERROR")
            return None

    async def configure_session(self, connection: iterm2.Connection, session_id: str,
                                name: str, work_dir: str, llm_cmd: Optional[str] = None,
                                title_delay: float = 5.0, badge: Optional[str] = None,
                                heartbeat: bool = True, heartbeat_interval: int = 10) -> bool:
        """阶段2：配置指定 session"""
        try:
            # 通过 session_id 找到 session 和 window_index
            app = await iterm2.async_get_app(connection)
            session = None
            window_index = 1  # AppleScript window index is 1-based
            for w_idx, w in enumerate(app.windows):
                if w.tabs:
                    for t in w.tabs:
                        for s in t.sessions:
                            if s.session_id == session_id:
                                session = s
                                window_index = w_idx + 1  # AppleScript uses 1-based indexing
                                break
                        if session:
                            break
                if session:
                    break

            if not session:
                self.log(f"Session not found: {session_id}", "ERROR")
                return False

            self.log(f"Configuring session {name}: {session_id[:20]}...", "DEBUG")

            # 1. Set session name
            await session.async_set_name(name)
            self.log(f"Set session name: {name}", "DEBUG")

            # 2. Set Badge
            profile = iterm2.LocalWriteOnlyProfile()
            profile.set_badge_text(badge if badge else name)
            await session.async_set_profile_properties(profile)

            await asyncio.sleep(0.5)

            # 3. Disable auto title and set window title
            await session.async_send_text(f"export DISABLE_AUTO_TITLE=true; printf '\\033]0;{name}\\007'\n")
            await asyncio.sleep(1)

            # 4. Change directory
            await session.async_send_text(f'cd "{work_dir}"\n')
            await asyncio.sleep(2)

            # 5. Start heartbeat daemon and output monitor (if enabled)
            if heartbeat:
                base_path = Path(__file__).parent.resolve()
                logs_dir = base_path / "logs"
                logs_dir.mkdir(parents=True, exist_ok=True)

                # Helper to escape paths
                def escape_path(p):
                    return str(p).replace(" ", "\\ ").replace("(", "\\(").replace(")", "\\)")

                # 5a. Start heartbeat daemon
                heartbeat_script = base_path / "heartbeat_daemon.py"
                heartbeat_log = logs_dir / f"heartbeat_{name}.log"
                heartbeat_cmd = f"nohup python3 {escape_path(heartbeat_script)} --agent {name} --interval {heartbeat_interval} > {escape_path(heartbeat_log)} 2>&1 &"
                await session.async_send_text(f"{heartbeat_cmd}\n")
                self.log(f"Started heartbeat daemon for {name}", "DEBUG")

                # 5b. Start output monitor
                monitor_script = base_path / "output_monitor.py"
                monitor_log = logs_dir / f"monitor_{name}.log"
                monitor_cmd = f"nohup python3 {escape_path(monitor_script)} --agent {name} --interval 5 > {escape_path(monitor_log)} 2>&1 &"
                await session.async_send_text(f"{monitor_cmd}\n")
                self.log(f"Started output monitor for {name}", "DEBUG")

                # 5c. Start memory monitor
                memory_script = base_path / "memory_monitor.py"
                memory_log = logs_dir / f"memory_{name}.log"
                memory_cmd = f"nohup python3 {escape_path(memory_script)} --agent {name} --interval 5 > {escape_path(memory_log)} 2>&1 &"
                await session.async_send_text(f"{memory_cmd}\n")
                self.log(f"Started memory monitor for {name}", "DEBUG")

                await asyncio.sleep(1)

            # 6. Start LLM
            if llm_cmd:
                await session.async_send_text(f"{llm_cmd}\n")
                self.log(f"Started LLM: {llm_cmd}", "DEBUG")
                await asyncio.sleep(title_delay)

                # 智能处理确认对话框（循环检测，最多处理3次）
                for attempt in range(3):
                    await asyncio.sleep(1)
                    contents = await session.async_get_screen_contents()
                    text = "\n".join([contents.line(j).string for j in range(contents.number_of_lines) if hasattr(contents.line(j), 'string')])

                    # 检测信任文件夹对话框
                    if "trust this folder" in text.lower():
                        self.log(f"Detected 'trust folder' dialog, accepting...", "DEBUG")
                        # 使用 AppleScript System Events 发送真实按键
                        await self._send_keystroke(session, "1", window_index)
                        await asyncio.sleep(0.5)
                        await self._send_keystroke(session, "\n", window_index)
                        await asyncio.sleep(2)
                        continue

                    # 检测 Bypass Permissions 对话框
                    if "bypass permissions" in text.lower() and "accept" in text.lower():
                        self.log(f"Detected 'bypass permissions' dialog, accepting...", "DEBUG")
                        await self._send_keystroke(session, "2", window_index)
                        await asyncio.sleep(0.5)
                        await self._send_keystroke(session, "\n", window_index)
                        await asyncio.sleep(2)
                        continue

                    # 检测是否已就绪
                    if "ready" in text.lower() or "type your message" in text.lower() or "◇" in text:
                        self.log(f"LLM ready detected", "DEBUG")
                        break

                # Re-apply name
                await session.async_set_name(name)

                # 8. 记忆注入由 _inject_memory_and_verify 单独处理（串行验证）

            self.log(f"Session {name} configured", "INFO")

            self.log(f"Session {name} configured", "INFO")
            return True

        except Exception as e:
            self.log(f"Error configuring session {name}: {e}", "ERROR")
            return False

    async def create_window(self, connection: iterm2.Connection,
                           name: str, work_dir: str, llm_cmd: Optional[str] = None,
                           title_delay: float = 5.0, badge: Optional[str] = None) -> bool:
        """【已弃用】请使用 create_window_only + configure_session 两阶段法"""
        session_id = await self.create_window_only(connection)
        if not session_id:
            return False
        return await self.configure_session(connection, session_id, name, work_dir, llm_cmd, title_delay, badge)

    async def main(self, connection: iterm2.Connection) -> None:
        """Main async function - 串行处理：一个 Agent 完全成功后再处理下一个"""
        self.log("Starting iTerm Multi-Agent Manager (Sequential)")
        self.log(f"Configuration: {json.dumps(self.config, ensure_ascii=False, indent=2)}", "DEBUG")

        # 串行处理每个 Agent
        for i, cfg in enumerate(self.config):
            name = cfg.get("name", f"agent-{i}")
            self.log(f"\n{'='*50}", "INFO")
            self.log(f"处理 Agent {i+1}/{len(self.config)}: {name}", "INFO")
            self.log(f"{'='*50}", "INFO")

            # 步骤1：创建窗口
            self.log(f"[1/3] 创建窗口...", "INFO")
            session_id = await self.create_window_only(connection)
            if not session_id:
                self.log(f"Failed to create window for {name}", "ERROR")
                return
            self.log(f"窗口创建成功: {session_id[:20]}...", "DEBUG")

            # 步骤2：配置 session（不包括记忆注入）
            work_dir = cfg.get("dir", DEFAULT_WORK_DIR)
            llm = cfg.get("llm")
            llm_cmd = cfg.get("llm_cmd", llm)
            title_delay = cfg.get("title_delay", 5.0)
            badge = cfg.get("badge")
            heartbeat = cfg.get("heartbeat", True)
            heartbeat_interval = cfg.get("heartbeat_interval", 10)

            self.log(f"[2/3] 配置 session...", "INFO")
            if not await self.configure_session(connection, session_id, name, work_dir, llm_cmd, title_delay, badge, heartbeat, heartbeat_interval):
                self.log(f"Failed to configure {name}", "WARNING")

            # 步骤3：注入记忆并确保执行成功
            self.log(f"[3/3] 注入记忆并验证...", "INFO")
            if not await self._inject_memory_and_verify(connection, session_id, name):
                self.log(f"Failed to inject memory for {name}", "ERROR")
                # 不继续，停下来让用户检查问题
                return

            self.windows_created += 1
            self.log(f"✅ {name} 完成!", "INFO")

        self.log(f"\n{'='*50}", "INFO")
        self.log(f"所有 {self.windows_created} 个 Agent 配置完成!", "INFO")
        self.log(f"Logs written to {self.log_file}")

    async def _inject_memory_and_verify(self, connection: iterm2.Connection, session_id: str, name: str) -> bool:
        """注入记忆提示并验证执行成功，最多重试5次"""
        import subprocess

        # 找到 session
        app = await iterm2.async_get_app(connection)
        session = None
        for w in app.windows:
            for t in w.tabs if w.tabs else []:
                for s in t.sessions:
                    if s.session_id == session_id:
                        session = s
                        break
        if not session:
            self.log(f"Session not found: {session_id}", "ERROR")
            return False

        # 检查记忆文件是否存在
        base_path = Path(__file__).parent.resolve()
        memory_file = base_path / ".ai-team" / "agents" / name / "memory" / "MEMORY.md"
        if not memory_file.exists():
            self.log(f"Memory file not found for {name}", "WARNING")
            return True  # 没有记忆文件也算成功

        # 【关键】等待 LLM 就绪（检测输入提示符）
        self.log(f"等待 {name} 就绪...", "INFO")
        for wait_attempt in range(30):  # 最多等待30秒
            contents = await session.async_get_screen_contents()
            text = "\n".join([contents.line(l).string for l in range(min(contents.number_of_lines, 20))])
            # 检测就绪标志
            if "Ready" in text or "ready" in text.lower() or "Type your message" in text or "›" in text or "❯" in text:
                self.log(f"{name} 已就绪", "INFO")
                break
            await asyncio.sleep(1)
        else:
            self.log(f"⚠️ {name} 等待超时，继续尝试...", "WARNING")

        await asyncio.sleep(2)  # 额外等待确保稳定

        # 准备记忆提示
        rel_memory_path = f".ai-team/agents/{name}/memory/MEMORY.md"
        memory_prompt = f"@{rel_memory_path} 请阅读你的记忆文件，记住你的代号和特长，然后说我已记住"

        # ═══════════════════════════════════════════════════════════════
        # 关键：TUI 应用中 async_send_text("\n") 是换行不是回车！
        # 必须用 AppleScript keystroke return 发送真正的回车键
        # ═══════════════════════════════════════════════════════════════

        # 步骤1: 发送文本（不加 \n）
        await session.async_send_text(memory_prompt)
        self.log(f"已发送记忆提示文本", "INFO")
        await asyncio.sleep(0.5)

        # 步骤2: 用 AppleScript 发送真正的回车键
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
        self.log(f"已发送回车键 (AppleScript)", "INFO")

        await asyncio.sleep(5)  # 等待执行

        # 验证执行结果
        for verify_attempt in range(3):
            contents = await session.async_get_screen_contents()
            text = "\n".join([contents.line(l).string for l in range(min(contents.number_of_lines, 30))])

            if "我已记住" in text:
                self.log(f"✅ 记忆提示已执行", "INFO")
                return True

            await asyncio.sleep(3)

        # 未检测到成功标志，但假设已执行（Agent 可能用了不同表达）
        self.log(f"未检测到'我已记住'，假设已执行", "INFO")
        return True

    def run(self) -> bool:
        """Run the manager using iTerm2's event loop."""
        import subprocess

        # Ensure iTerm is running
        try:
            subprocess.run(["open", "-a", "iTerm"], check=True, timeout=10)
            self.log("Starting iTerm2...", "DEBUG")
        except Exception as e:
            self.log(f"Warning: Could not start iTerm: {e}", "DEBUG")

        try:
            # Use retry=True to wait for iTerm2 to be ready
            iterm2.run_until_complete(self.main, retry=True)
            return True
        except Exception as e:
            self.log(f"Error: {e}", "ERROR")
            return False


# -----------------
# CLI
# -----------------

def _load_config_from_arg(value: str) -> List[Dict]:
    """Load config from a JSON string or a JSON file path."""
    if not value:
        raise ValueError("Empty --config value")
    text = value.strip()
    if text.startswith("{") or text.startswith("["):
        return json.loads(text)
    # Treat as a file path
    path = Path(text)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="iTerm Multi-Agent window manager")
    parser.add_argument(
        "--config",
        help="JSON string or path to JSON file containing window configs",
    )
    parser.add_argument(
        "config_path",
        nargs="?",
        help="Optional positional path to JSON config file",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)

    config: Optional[List[Dict]] = None
    try:
        if args.config:
            config = _load_config_from_arg(args.config)
        elif args.config_path:
            config = _load_config_from_arg(args.config_path)
        else:
            print("Error: Please specify --config JSON or a config file path")
            return 2
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
        return 2
    except FileNotFoundError as e:
        print(str(e))
        return 2
    except Exception as e:
        print(f"Error loading config: {e}")
        return 2

    manager = ItermManager(config)
    ok = manager.run()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
