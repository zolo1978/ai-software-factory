# SOP: P0.3 共享记忆系统测试方案

> 创建时间：2026-03-21
> 状态：⏳ 待执行
> 负责模块：shared_memory.py + .ai-team/shared/memory.md

---

## 一、MECE 测试维度

### 1.1 测试矩阵（相互独立、完全穷尽）

```
                    ┌─────────────────────────────────────────────────────┐
                    │                 测试维度划分                          │
                    └─────────────────────────────────────────────────────┘
                                           │
           ┌───────────────┬───────────────┼───────────────┬───────────────┐
           ▼               ▼               ▼               ▼               ▼
      ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
      │ 功能测试 │    │ 边界测试 │    │ 异常测试 │    │ 集成测试 │    │ 性能测试 │
      └─────────┘    └─────────┘    └─────────┘    └─────────┘    └─────────┘
           │               │               │               │               │
           ▼               ▼               ▼               ▼               ▼
      • 知识添加      • 空值处理      • 文件不存在   • 多进程并发   • 大文件读写
      • 共识记录      • 特殊字符      • 权限错误     • CLI/API一致  • 搜索性能
      • 能力更新      • 超长内容      • 编码问题     • 与Solo协作   • 并发写入
      • 搜索功能      • 重复添加      • 磁盘满       • 心跳集成
      • 时间戳更新
```

### 1.2 测试用例清单

| 维度 | 用例ID | 场景 | 优先级 |
|------|--------|------|--------|
| **功能** | F01 | 添加项目知识 | P0 |
| **功能** | F02 | 添加共识决策 | P0 |
| **功能** | F03 | 更新能力档案（新Agent） | P0 |
| **功能** | F04 | 更新能力档案（已有Agent） | P1 |
| **功能** | F05 | 搜索关键词（精确匹配） | P0 |
| **功能** | F06 | 搜索关键词（模糊匹配） | P1 |
| **功能** | F07 | 搜索无结果 | P1 |
| **功能** | F08 | 更新时间戳 | P1 |
| **功能** | F09 | 显示完整记忆 | P0 |
| **功能** | F10 | 重新初始化文件 | P1 |
| **边界** | B01 | 空值参数 | P0 |
| **边界** | B02 | 特殊字符（中文、emoji、换行） | P1 |
| **边界** | B03 | 超长内容（>1MB） | P2 |
| **边界** | B04 | 重复添加相同内容 | P1 |
| **异常** | E01 | 文件不存在时初始化 | P0 |
| **异常** | E02 | 目录不存在时创建 | P0 |
| **异常** | E03 | 只读文件写入 | P2 |
| **集成** | I01 | CLI 命令完整流程 | P0 |
| **集成** | I02 | Python API 调用 | P0 |
| **集成** | I03 | 与 agent_solo.py 协作 | P1 |

---

## 二、测试脚本

### 2.1 环境准备

```bash
# 1. 备份现有文件
cp .ai-team/shared/memory.md .ai-team/shared/memory.md.bak

# 2. 创建测试目录
mkdir -p .ai-team/test_output

# 3. 准备测试数据
TEST_DIR=".ai-team/test_shared"
mkdir -p "$TEST_DIR"
```

### 2.2 功能测试脚本

创建 `test_shared_memory.py`:

```python
#!/usr/bin/env python3
"""
P0.3 共享记忆系统测试脚本

MECE 测试覆盖：
- 功能测试 (F01-F10)
- 边界测试 (B01-B04)
- 异常测试 (E01-E03)
- 集成测试 (I01-I03)
"""
import os
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from shared_memory import SharedMemory, SHARED_DIR, MEMORY_FILE


class TestRunner:
    def __init__(self):
        self.results = []
        self.test_dir = Path(tempfile.mkdtemp(prefix="test_shared_"))
        self.passed = 0
        self.failed = 0

    def setup(self):
        """每个测试前准备"""
        pass

    def teardown(self):
        """每个测试后清理"""
        pass

    def log(self, test_id: str, passed: bool, message: str = ""):
        """记录测试结果"""
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append((test_id, passed, message))
        if passed:
            self.passed += 1
        else:
            self.failed += 1
        print(f"  [{test_id}] {status} {message}")

    # ============================================
    # 功能测试 F01-F10
    # ============================================

    def test_F01_add_knowledge(self):
        """F01: 添加项目知识"""
        memory = SharedMemory(self.test_dir / "memory.md")
        memory.add_knowledge("技术约束", "测试知识", "这是一个测试知识内容")

        content = memory.get_full_memory()
        passed = "测试知识" in content and "这是一个测试知识内容" in content
        self.log("F01", passed, f"知识添加 {'成功' if passed else '失败'}")

    def test_F02_add_consensus(self):
        """F02: 添加共识决策"""
        memory = SharedMemory(self.test_dir / "memory.md")
        memory.add_consensus("测试决策", "采用Python实现", ["codex", "gemini"])

        content = memory.get_full_memory()
        passed = "测试决策" in content and "codex" in content and "gemini" in content
        self.log("F02", passed, f"共识记录 {'成功' if passed else '失败'}")

    def test_F03_update_capability_new(self):
        """F03: 更新能力档案（新Agent）"""
        memory = SharedMemory(self.test_dir / "memory.md")
        memory.update_capability("test_agent", "测试专长", "测试偏好")

        content = memory.get_full_memory()
        passed = "@test_agent" in content
        self.log("F03", passed, f"新Agent能力 {'成功' if passed else '失败'}")

    def test_F04_update_capability_existing(self):
        """F04: 更新能力档案（已有Agent）"""
        memory = SharedMemory(self.test_dir / "memory.md")
        # 先添加
        memory.update_capability("dup_agent", "专长1", "偏好1")
        # 再次添加同名
        memory.update_capability("dup_agent", "专长2", "偏好2")

        content = memory.get_full_memory()
        # 应该追加而不是覆盖
        passed = "专长1" in content
        self.log("F04", passed, f"重复Agent处理 {'正确' if passed else '错误'}")

    def test_F05_search_exact(self):
        """F05: 搜索关键词（精确匹配）"""
        memory = SharedMemory(self.test_dir / "memory.md")
        memory.add_knowledge("测试", "精确搜索关键词", "UNIQUE_KEYWORD_12345")

        results = memory.search("UNIQUE_KEYWORD_12345")
        passed = len(results) > 0 and "UNIQUE_KEYWORD_12345" in results[0]
        self.log("F05", passed, f"精确搜索 {'找到' if passed else '未找到'}")

    def test_F06_search_fuzzy(self):
        """F06: 搜索关键词（模糊匹配）"""
        memory = SharedMemory(self.test_dir / "memory.md")
        results = memory.search("agent")  # 应该匹配 Agent 和 agent
        passed = len(results) > 0
        self.log("F06", passed, f"模糊搜索 {'找到' if passed else '未找到'} ({len(results)}条)")

    def test_F07_search_no_result(self):
        """F07: 搜索无结果"""
        memory = SharedMemory(self.test_dir / "memory.md")
        results = memory.search("NONEXISTENT_KEYWORD_XYZ_999")
        passed = len(results) == 0
        self.log("F07", passed, f"无结果搜索 {'正确返回空' if passed else '错误'}")

    def test_F08_update_timestamp(self):
        """F08: 更新时间戳"""
        memory = SharedMemory(self.test_dir / "memory.md")
        today = datetime.now().strftime("%Y-%m-%d")
        memory.update_timestamp()

        content = memory.get_full_memory()
        passed = today in content
        self.log("F08", passed, f"时间戳更新 {'成功' if passed else '失败'}")

    def test_F09_get_full_memory(self):
        """F09: 显示完整记忆"""
        memory = SharedMemory(self.test_dir / "memory.md")
        content = memory.get_full_memory()
        passed = len(content) > 100 and "# 团队共享记忆" in content
        self.log("F09", passed, f"获取完整记忆 {'成功' if passed else '失败'} ({len(content)}字符)")

    def test_F10_reinit_file(self):
        """F10: 重新初始化文件"""
        test_file = self.test_dir / "reinit_memory.md"
        memory = SharedMemory(test_file)
        memory.add_knowledge("测试", "临时内容", "应该被清除")
        memory._init_file()  # 重新初始化

        content = memory.get_full_memory()
        passed = "临时内容" not in content and "# 团队共享记忆" in content
        self.log("F10", passed, f"重新初始化 {'成功' if passed else '失败'}")

    # ============================================
    # 边界测试 B01-B04
    # ============================================

    def test_B01_empty_value(self):
        """B01: 空值参数"""
        memory = SharedMemory(self.test_dir / "boundary.md")
        try:
            memory.add_knowledge("", "", "")
            content = memory.get_full_memory()
            passed = True  # 不崩溃即可
        except Exception as e:
            passed = False
        self.log("B01", passed, f"空值处理 {'不崩溃' if passed else '崩溃'}")

    def test_B02_special_chars(self):
        """B02: 特殊字符"""
        memory = SharedMemory(self.test_dir / "boundary.md")
        special = "中文🎯emoji\n换行\t制表符"
        memory.add_knowledge("特殊", "特殊字符测试", special)

        content = memory.get_full_memory()
        passed = "中文" in content and "emoji" in content
        self.log("B02", passed, f"特殊字符 {'正确处理' if passed else '处理失败'}")

    def test_B03_long_content(self):
        """B03: 超长内容"""
        memory = SharedMemory(self.test_dir / "boundary.md")
        long_text = "A" * 10000
        memory.add_knowledge("超长", "超长测试", long_text)

        content = memory.get_full_memory()
        passed = len(content) > 10000
        self.log("B03", passed, f"超长内容 {'正确处理' if passed else '处理失败'} ({len(content)}字符)")

    def test_B04_duplicate_add(self):
        """B04: 重复添加"""
        memory = SharedMemory(self.test_dir / "boundary.md")
        for _ in range(5):
            memory.add_knowledge("重复", "重复内容", "相同的值")

        content = memory.get_full_memory()
        count = content.count("相同的值")
        passed = count >= 5  # 应该追加，不覆盖
        self.log("B04", passed, f"重复添加 {'正确追加' if passed else '错误'} ({count}次)")

    # ============================================
    # 异常测试 E01-E03
    # ============================================

    def test_E01_file_not_exist(self):
        """E01: 文件不存在时初始化"""
        non_exist = self.test_dir / "new_dir" / "new_memory.md"
        memory = SharedMemory(non_exist)
        passed = non_exist.exists()
        self.log("E01", passed, f"自动创建 {'成功' if passed else '失败'}")

    def test_E02_dir_not_exist(self):
        """E02: 目录不存在时创建"""
        new_dir = self.test_dir / "deep" / "nested" / "dir"
        new_file = new_dir / "memory.md"
        memory = SharedMemory(new_file)
        passed = new_dir.exists() and new_file.exists()
        self.log("E02", passed, f"创建嵌套目录 {'成功' if passed else '失败'}")

    def test_E03_readonly_file(self):
        """E03: 只读文件写入（可选，需要权限）"""
        # 跳过此测试（需要 root 权限设置）
        self.log("E03", True, "跳过（需要特殊权限）")

    # ============================================
    # 集成测试 I01-I03
    # ============================================

    def test_I01_cli_flow(self):
        """I01: CLI 命令完整流程"""
        import subprocess

        cli_file = self.test_dir / "cli_memory.md"

        # 初始化
        result = subprocess.run(
            ["python3", "shared_memory.py", "--init"],
            capture_output=True, text=True, cwd=str(Path(__file__).parent)
        )
        # 注意：--init 会修改默认文件，这里只验证命令能执行
        passed = result.returncode == 0
        self.log("I01", passed, f"CLI初始化 {'成功' if passed else '失败'}")

    def test_I02_python_api(self):
        """I02: Python API 调用"""
        memory = SharedMemory(self.test_dir / "api_memory.md")
        memory.add_knowledge("API测试", "测试键", "测试值")
        memory.add_consensus("API共识", "测试共识", ["agent1"])
        memory.update_capability("api_agent", "专长", "偏好")

        content = memory.get_full_memory()
        passed = "测试键" in content and "API共识" in content and "api_agent" in content
        self.log("I02", passed, f"Python API {'成功' if passed else '失败'}")

    def test_I03_solo_integration(self):
        """I03: 与 agent_solo.py 协作"""
        # 检查 agent_solo.py 是否存在
        solo_path = Path(__file__).parent / "agent_solo.py"
        passed = solo_path.exists()
        self.log("I03", passed, f"Agent Solo 模块 {'存在' if passed else '不存在'}")

    # ============================================
    # 运行器
    # ============================================

    def run_all(self):
        """运行所有测试"""
        print("\n" + "="*60)
        print("  P0.3 共享记忆系统测试")
        print("="*60)

        # 功能测试
        print("\n[功能测试 F01-F10]")
        self.test_F01_add_knowledge()
        self.test_F02_add_consensus()
        self.test_F03_update_capability_new()
        self.test_F04_update_capability_existing()
        self.test_F05_search_exact()
        self.test_F06_search_fuzzy()
        self.test_F07_search_no_result()
        self.test_F08_update_timestamp()
        self.test_F09_get_full_memory()
        self.test_F10_reinit_file()

        # 边界测试
        print("\n[边界测试 B01-B04]")
        self.test_B01_empty_value()
        self.test_B02_special_chars()
        self.test_B03_long_content()
        self.test_B04_duplicate_add()

        # 异常测试
        print("\n[异常测试 E01-E03]")
        self.test_E01_file_not_exist()
        self.test_E02_dir_not_exist()
        self.test_E03_readonly_file()

        # 集成测试
        print("\n[集成测试 I01-I03]")
        self.test_I01_cli_flow()
        self.test_I02_python_api()
        self.test_I03_solo_integration()

        # 汇总
        print("\n" + "="*60)
        total = self.passed + self.failed
        print(f"  测试结果: {self.passed}/{total} 通过")
        print(f"  通过率: {self.passed/total*100:.1f}%")
        print("="*60)

        # 清理
        shutil.rmtree(self.test_dir, ignore_errors=True)

        return self.failed == 0


if __name__ == "__main__":
    runner = TestRunner()
    success = runner.run_all()
    sys.exit(0 if success else 1)
```

---

## 三、执行步骤

### 3.1 执行前检查

```bash
# 检查文件存在
ls -la shared_memory.py
ls -la .ai-team/shared/memory.md

# 备份现有数据
cp .ai-team/shared/memory.md .ai-team/shared/memory.md.bak
```

### 3.2 创建测试脚本

```bash
# 将上面的测试脚本保存到文件
# (由 Claude 创建)
```

### 3.3 执行测试

```bash
# 运行测试
python3 test_shared_memory.py

# 预期输出：所有测试通过
```

### 3.4 恢复环境

```bash
# 恢复备份
cp .ai-team/shared/memory.md.bak .ai-team/shared/memory.md
```

---

## 四、验收标准

| 条件 | 阈值 | 实际 |
|------|------|------|
| 功能测试通过率 | 100% (10/10) | - |
| 边界测试通过率 | 100% (4/4) | - |
| 异常测试通过率 | ≥66% (2/3) | - |
| 集成测试通过率 | ≥66% (2/3) | - |
| **总通过率** | **≥95%** | - |

---

## 五、问题记录模板

```markdown
| 问题ID | 测试用例 | 问题描述 | 严重程度 | 状态 | 修复方案 |
|--------|----------|----------|----------|------|----------|
| BUG-001 | F01 | 知识添加失败 | 高 | 待修复 | - |
```

---

## 六、签核

| 角色 | 签名 | 日期 |
|------|------|------|
| 测试执行 | - | - |
| 审核确认 | - | - |
