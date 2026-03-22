#!/usr/bin/env python3
"""
Agent Solo Memory - Agent 独立记忆系统

MECE 拆分：
- P0.2.1.3.1: 常量与路径
- P0.2.1.3.2: 初始化方法
- P0.2.1.3.3: 读取方法
- P0.2.1.3.4: 追加方法
- P0.2.1.3.5: 文件操作
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

# === P0.2.1.3.1: 常量与路径 ===

AGENTS_DIR = Path(__file__).parent / ".ai-team" / "agents"

MEMORY_FILES = {
    "main": "MEMORY.md",
    "decisions": "decisions.md",
    "learnings": "learnings.md",
    "todos": "todos.md"
}

MAX_MAIN_LINES = 200  # 主文件最大行数


class SoloMemory:
    """
    Agent Solo 记忆管理器

    职责：
    - 管理单个 Agent 的记忆文件
    - 提供读写追加接口
    - 自动处理文件不存在的情况
    """

    def __init__(self, agent_name: str):
        """
        初始化记忆管理器

        Args:
            agent_name: Agent 名称（如 codex, gemini）
        """
        self.agent_name = agent_name
        self.memory_dir = AGENTS_DIR / agent_name / "memory"

        # 文件路径
        self.main_file = self.memory_dir / MEMORY_FILES["main"]
        self.decisions_file = self.memory_dir / MEMORY_FILES["decisions"]
        self.learnings_file = self.memory_dir / MEMORY_FILES["learnings"]
        self.todos_file = self.memory_dir / MEMORY_FILES["todos"]

    # === P0.2.1.3.2: 初始化方法 ===

    def init_memory(self) -> bool:
        """
        初始化记忆目录和文件

        Returns:
            是否成功创建
        """
        try:
            # 创建目录
            self.memory_dir.mkdir(parents=True, exist_ok=True)

            # 创建文件（如不存在）
            if not self.main_file.exists():
                self._create_main_template()

            for file in [self.decisions_file, self.learnings_file, self.todos_file]:
                if not file.exists():
                    self._create_table_template(file)

            return True
        except Exception as e:
            print(f"[SoloMemory] 初始化失败: {e}")
            return False

    def _create_main_template(self) -> None:
        """创建 MEMORY.md 主模板"""
        now = datetime.now().strftime("%Y-%m-%d")
        template = f"""# {self.agent_name.capitalize()} Solo 记忆

> 最后更新: {now}
> 自动同步: memory_monitor.py

---

## 当前状态

- 正在执行: 无
- 上次任务: 无

## 快速参考

- 项目路径: (待填写)

## 关键决策

> 详见 [decisions.md](./decisions.md)

## 学习笔记

> 详见 [learnings.md](./learnings.md)

## 待办事项

> 详见 [todos.md](./todos.md)
"""
        self.main_file.write_text(template, encoding="utf-8")

    def _create_table_template(self, file: Path) -> None:
        """创建表格模板文件"""
        name = file.stem
        titles = {
            "decisions": "决策记录",
            "learnings": "学习笔记",
            "todos": "待办事项"
        }

        if name == "decisions":
            template = f"""# {titles[name]}

> 自动记录包含 DECISION: 的输出

---

| 时间 | 决策 | 理由 |
|------|------|------|
"""
        elif name == "learnings":
            template = f"""# {titles[name]}

> 自动记录包含 LEARNED: 的输出

---

| 时间 | 学习内容 |
|------|----------|
"""
        else:  # todos
            template = f"""# {titles[name]}

> 自动记录包含 TODO: 的输出

---

| 时间 | 待办 | 状态 |
|------|------|------|
"""

        file.write_text(template, encoding="utf-8")

    # === P0.2.1.3.3: 读取方法 ===

    def read_main(self) -> str:
        """
        读取主记忆文件

        Returns:
            MEMORY.md 内容
        """
        if not self.main_file.exists():
            self.init_memory()
        return self.main_file.read_text(encoding="utf-8")

    def read_decisions(self, limit: int = 20) -> list[dict]:
        """
        读取最近决策

        Args:
            limit: 最大返回条数

        Returns:
            决策列表
        """
        return self._read_table(self.decisions_file, limit)

    def read_learnings(self, limit: int = 20) -> list[dict]:
        """读取最近学习"""
        return self._read_table(self.learnings_file, limit)

    def read_todos(self, limit: int = 20) -> list[dict]:
        """读取待办事项"""
        return self._read_table(self.todos_file, limit)

    def _read_table(self, file: Path, limit: int) -> list[dict]:
        """解析表格内容"""
        if not file.exists():
            return []

        lines = file.read_text(encoding="utf-8").split("\n")
        results = []

        # 跳过标题和分隔符，读取数据行
        in_data = False
        for line in lines:
            if line.startswith("|--") or line.startswith("| --"):
                in_data = True
                continue
            if in_data and line.startswith("|"):
                cells = [c.strip() for c in line.split("|")[1:-1]]
                if cells and cells[0]:  # 非空行
                    results.append({"cells": cells})
                    if len(results) >= limit:
                        break

        return results

    # === P0.2.1.3.4: 追加方法 ===

    def append_decision(self, decision: str, reason: str = "") -> bool:
        """
        追加决策记录

        Args:
            decision: 决策内容
            reason: 决策理由

        Returns:
            是否成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        line = f"| {now} | {decision} | {reason} |\n"
        return self._append_line(self.decisions_file, line)

    def append_learning(self, content: str) -> bool:
        """
        追加学习笔记

        Args:
            content: 学习内容

        Returns:
            是否成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        line = f"| {now} | {content} |\n"
        return self._append_line(self.learnings_file, line)

    def append_todo(self, task: str, status: str = "待办") -> bool:
        """
        追加待办事项

        Args:
            task: 任务内容
            status: 状态（待办/进行中/完成）

        Returns:
            是否成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        line = f"| {now} | {task} | {status} |\n"
        return self._append_line(self.todos_file, line)

    def update_status(self, executing: str = "", last_task: str = "") -> bool:
        """
        更新 MEMORY.md 中的状态

        Args:
            executing: 当前执行的任务
            last_task: 上次完成的任务

        Returns:
            是否成功
        """
        try:
            content = self.read_main()
            lines = content.split("\n")
            new_lines = []
            now = datetime.now().strftime("%Y-%m-%d")

            for line in lines:
                if line.startswith("> 最后更新:"):
                    new_lines.append(f"> 最后更新: {now}")
                elif line.startswith("- 正在执行:"):
                    new_lines.append(f"- 正在执行: {executing or '无'}")
                elif line.startswith("- 上次任务:"):
                    new_lines.append(f"- 上次任务: {last_task}")
                else:
                    new_lines.append(line)

            self.main_file.write_text("\n".join(new_lines), encoding="utf-8")
            return True
        except Exception as e:
            print(f"[SoloMemory] 更新状态失败: {e}")
            return False

    # === P0.2.1.3.5: 文件操作 ===

    def _append_line(self, file: Path, line: str) -> bool:
        """
        追加一行到文件

        Args:
            file: 目标文件
            line: 要追加的行

        Returns:
            是否成功
        """
        try:
            if not file.exists():
                self._create_table_template(file)

            with open(file, "a", encoding="utf-8") as f:
                f.write(line)
            return True
        except Exception as e:
            print(f"[SoloMemory] 追加失败: {e}")
            return False

    def check_main_length(self) -> tuple[int, bool]:
        """
        检查主文件是否超长

        Returns:
            (行数, 是否超长)
        """
        if not self.main_file.exists():
            return 0, False

        lines = len(self.main_file.read_text(encoding="utf-8").split("\n"))
        return lines, lines > MAX_MAIN_LINES


# === CLI 入口 ===

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Agent Solo Memory Manager")
    parser.add_argument("--agent", required=True, help="Agent 名称")
    parser.add_argument("--init", action="store_true", help="初始化记忆")
    parser.add_argument("--decision", help="追加决策")
    parser.add_argument("--learning", help="追加学习")
    parser.add_argument("--todo", help="追加待办")
    parser.add_argument("--status", help="更新当前执行状态")

    args = parser.parse_args()

    memory = SoloMemory(args.agent)

    if args.init:
        memory.init_memory()
        print(f"[SoloMemory] {args.agent} 记忆已初始化")

    if args.decision:
        memory.append_decision(args.decision)
        print(f"[SoloMemory] 已追加决策: {args.decision}")

    if args.learning:
        memory.append_learning(args.learning)
        print(f"[SoloMemory] 已追加学习: {args.learning}")

    if args.todo:
        memory.append_todo(args.todo)
        print(f"[SoloMemory] 已追加待办: {args.todo}")

    if args.status:
        memory.update_status(executing=args.status)
        print(f"[SoloMemory] 已更新状态: {args.status}")


if __name__ == "__main__":
    main()
