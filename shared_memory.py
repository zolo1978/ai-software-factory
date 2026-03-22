#!/usr/bin/env python3
"""
Shared Memory - 团队共享记忆系统

存储项目知识、共识决策、Agent 能力档案

Usage:
    from shared_memory import SharedMemory

    memory = SharedMemory()
    await memory.add_knowledge("领域知识", "行业", "AI工具开发")
    await memory.add_consensus("采用串行处理", "AppleScript回车键问题", ["codex", "gemini"])
    content = await memory.get_full_memory()
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

# 使用同步文件操作（与 agent_solo.py 保持一致）
# aiofiles 需要额外安装，这里用标准库实现

SHARED_DIR = Path(__file__).parent / ".ai-team" / "shared"
MEMORY_FILE = SHARED_DIR / "memory.md"


class SharedMemory:
    """共享记忆管理器

    管理团队共享的知识、决策和能力档案。
    文件位置：.ai-team/shared/memory.md
    """

    def __init__(self, memory_file: Optional[Path] = None):
        self.memory_file = memory_file or MEMORY_FILE
        self.logger = self._get_logger()
        self._ensure_file()

    def _get_logger(self) -> logging.Logger:
        logger = logging.getLogger("shared_memory")
        logger.setLevel(logging.DEBUG)
        if not logger.handlers:
            handler = logging.StreamHandler()
            handler.setLevel(logging.DEBUG)
            fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
            handler.setFormatter(fmt)
            logger.addHandler(handler)
        return logger

    def _ensure_file(self) -> None:
        """确保文件存在"""
        # 创建父目录（支持自定义路径）
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.memory_file.exists():
            self._init_file()
            self.logger.info(f"Created initial memory file: {self.memory_file}")

    def _init_file(self) -> None:
        """初始化共享记忆文件"""
        template = f"""# 团队共享记忆

> 最后更新: {datetime.now().strftime("%Y-%m-%d")}
> 状态: ✅ 初始化完成

---

## 项目知识

### 领域知识
- **行业**：（待填充）
- **目标用户**：（待填充）
- **核心价值**：（待填充）

### 技术约束
- （待填充）

### 代码规范
- （待填充）

## 共识决策

<!--
格式：
### [日期] 决策标题
- 决策内容：{{决策}}
- 参与者：{{agents}}
-->

## 通用模式

### 任务拆解模板
```markdown
| ID | 描述 | 依赖 | 预估 |
|----|------|------|------|
| T1 | 任务1 | - | 1h |
```

### 汇报格式
```markdown
### @{{agent}} 汇报
**完成**：{{完成的任务}}
**进行**：{{进行中的任务}}
**阻塞**：{{阻塞原因}}
```

## Agent 能力档案

| Agent | 专长 | 偏好 |
|-------|------|------|
| @gemini | 分析、创意 | 图表、详细解释 |
| @codex | 编码、重构 | 代码优先、简洁 |
| @claude | 执行、验证 | 结构化输出 |

## 外部资源
- API 文档：（待填充）
- 测试环境：（待填充）
"""
        with open(self.memory_file, "w", encoding="utf-8") as f:
            f.write(template)

    def add_knowledge(self, category: str, key: str, value: str) -> None:
        """添加项目知识

        Args:
            category: 知识分类（如"领域知识"、"技术约束"）
            key: 知识键名
            value: 知识内容
        """
        block = f"\n### {key}\n{value}\n"
        with open(self.memory_file, "a", encoding="utf-8") as f:
            f.write(block)
        self.logger.info(f"Added knowledge: [{category}] {key}")

    def add_consensus(self, title: str, content: str, participants: List[str]) -> None:
        """添加共识决策

        Args:
            title: 决策标题
            content: 决策内容
            participants: 参与者列表
        """
        date = datetime.now().strftime("%Y-%m-%d")
        block = f"""
### [{date}] {title}
- 决策内容：{content}
- 参与者：{', '.join(participants)}
"""
        with open(self.memory_file, "a", encoding="utf-8") as f:
            f.write(block)
        self.logger.info(f"Added consensus: {title}")

    def update_capability(self, agent: str, specialty: str, preference: str) -> None:
        """更新 Agent 能力档案

        Args:
            agent: Agent 名称（如 "codex", "gemini"）
            specialty: 专长描述
            preference: 偏好描述
        """
        # 读取现有内容
        with open(self.memory_file, "r", encoding="utf-8") as f:
            content = f.read()

        # 检查是否已有该 Agent 的记录
        if f"@{agent}" in content:
            # 简化实现：追加新行（实际应用可能需要更新表格）
            self.logger.info(f"Agent @{agent} capability already exists, appending update")
        else:
            # 追加新行到能力表格
            block = f"| @{agent} | {specialty} | {preference} |\n"
            with open(self.memory_file, "a", encoding="utf-8") as f:
                f.write(block)
            self.logger.info(f"Added capability for @{agent}")

    def get_full_memory(self) -> str:
        """获取完整共享记忆"""
        with open(self.memory_file, "r", encoding="utf-8") as f:
            return f.read()

    def search(self, keyword: str) -> List[str]:
        """搜索包含关键词的行

        Args:
            keyword: 搜索关键词

        Returns:
            匹配的行列表
        """
        matches = []
        with open(self.memory_file, "r", encoding="utf-8") as f:
            for line in f:
                if keyword.lower() in line.lower():
                    matches.append(line.strip())
        return matches

    def update_timestamp(self) -> None:
        """更新文件头的时间戳"""
        with open(self.memory_file, "r", encoding="utf-8") as f:
            content = f.read()

        # 更新时间戳
        today = datetime.now().strftime("%Y-%m-%d")
        import re
        content = re.sub(
            r"> 最后更新: \d{4}-\d{2}-\d{2}",
            f"> 最后更新: {today}",
            content
        )

        with open(self.memory_file, "w", encoding="utf-8") as f:
            f.write(content)


# -----------------
# CLI
# -----------------

def main() -> int:
    """CLI 入口"""
    import argparse

    parser = argparse.ArgumentParser(description="Shared Memory 管理")
    parser.add_argument("--add-knowledge", nargs=3, metavar=("CATEGORY", "KEY", "VALUE"),
                        help="添加项目知识")
    parser.add_argument("--add-consensus", nargs=3, metavar=("TITLE", "CONTENT", "PARTICIPANTS"),
                        help="添加共识决策（participants 用逗号分隔）")
    parser.add_argument("--update-capability", nargs=3, metavar=("AGENT", "SPECIALTY", "PREFERENCE"),
                        help="更新 Agent 能力档案")
    parser.add_argument("--search", metavar="KEYWORD", help="搜索关键词")
    parser.add_argument("--show", action="store_true", help="显示完整记忆")
    parser.add_argument("--init", action="store_true", help="重新初始化记忆文件")

    args = parser.parse_args()

    memory = SharedMemory()

    if args.init:
        memory._init_file()
        print(f"✅ 重新初始化: {memory.memory_file}")
        return 0

    if args.add_knowledge:
        category, key, value = args.add_knowledge
        memory.add_knowledge(category, key, value)
        print(f"✅ 添加知识: [{category}] {key}")
        return 0

    if args.add_consensus:
        title, content, participants_str = args.add_consensus
        participants = [p.strip() for p in participants_str.split(",")]
        memory.add_consensus(title, content, participants)
        print(f"✅ 添加共识: {title}")
        return 0

    if args.update_capability:
        agent, specialty, preference = args.update_capability
        memory.update_capability(agent, specialty, preference)
        print(f"✅ 更新能力: @{agent}")
        return 0

    if args.search:
        matches = memory.search(args.search)
        if matches:
            print(f"找到 {len(matches)} 个匹配:")
            for m in matches[:20]:  # 最多显示20个
                print(f"  - {m[:100]}")
        else:
            print("未找到匹配")
        return 0

    if args.show:
        print(memory.get_full_memory())
        return 0

    # 默认显示文件路径
    print(f"Shared Memory 文件: {memory.memory_file}")
    print("使用 --help 查看可用命令")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
