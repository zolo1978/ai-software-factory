#!/usr/bin/env python3
"""
P0.2 Solo Memory 测试脚本

测试项：
- T1: Agent 读取记忆
- T2: 自动记录决策
- T3: 自动记录学习
- T4: 自动记录待办
- T5: 记忆持久化
- T6: 空记忆处理
- T7: 主文件超长检查
- T8: 并发写入

运行：
    python3 test_solo_memory.py
"""
import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from agent_solo import SoloMemory, AGENTS_DIR
from memory_monitor import extract_memory_items, update_memory


class TestResult:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.results = []

    def add(self, test_id: str, passed: bool, message: str = ""):
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append((test_id, status, message))
        if passed:
            self.passed += 1
        else:
            self.failed += 1
        print(f"  {test_id}: {status} {message}")

    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*50}")
        print(f"测试结果: {self.passed}/{total} 通过")
        if self.failed > 0:
            print(f"失败项:")
            for tid, status, msg in self.results:
                if "FAIL" in status:
                    print(f"  - {tid}: {msg}")
        return self.failed == 0


def test_t1_read_memory():
    """T1: Agent 读取记忆"""
    print("\n[T1] Agent 读取记忆测试")
    result = TestResult()

    memory = SoloMemory("codex")
    content = memory.read_main()

    # 验证内容
    result.add("T1.1", len(content) > 0, "主文件非空")
    result.add("T1.2", "codex" in content.lower(), "包含 Agent 名称")
    result.add("T1.3", "当前状态" in content, "包含状态区块")

    return result


def test_t2_decision():
    """T2: 自动记录决策"""
    print("\n[T2] 决策记录测试")
    result = TestResult()

    # 测试提取
    test_cases = [
        ("DECISION: 选择方案 A", ["选择方案 A"]),
        ("正在分析... DECISION: 使用 Python 因为熟悉", ["使用 Python 因为熟悉"]),
        ("DECISION: 方案X 理由Y", ["方案X 理由Y"]),
    ]

    for i, (text, expected) in enumerate(test_cases):
        items = extract_memory_items(text, set())
        extracted = items.get("decision", [])
        passed = len(extracted) == len(expected) and all(e in extracted for e in expected)
        result.add(f"T2.{i+1}", passed, f"'{text[:30]}...' -> {extracted}")

    return result


def test_t3_learning():
    """T3: 自动记录学习"""
    print("\n[T3] 学习记录测试")
    result = TestResult()

    test_cases = [
        ("LEARNED: 需要先安装依赖", ["需要先安装依赖"]),
        ("测试中... LEARNED: API 有速率限制", ["API 有速率限制"]),
    ]

    for i, (text, expected) in enumerate(test_cases):
        items = extract_memory_items(text, set())
        extracted = items.get("learned", [])
        passed = len(extracted) > 0
        result.add(f"T3.{i+1}", passed, f"'{text[:30]}...' -> {extracted}")

    return result


def test_t4_todo():
    """T4: 自动记录待办"""
    print("\n[T4] 待办记录测试")
    result = TestResult()

    test_cases = [
        ("TODO: 明天完成测试", ["明天完成测试"]),
        ("TODO: 修复bug并提交", ["修复bug并提交"]),
    ]

    for i, (text, expected) in enumerate(test_cases):
        items = extract_memory_items(text, set())
        extracted = items.get("todo", [])
        passed = len(extracted) > 0
        result.add(f"T4.{i+1}", passed, f"'{text[:30]}...' -> {extracted}")

    return result


def test_t5_persistence():
    """T5: 记忆持久化"""
    print("\n[T5] 记忆持久化测试")
    result = TestResult()

    test_agent = "test_persistence"

    # 清理旧数据
    test_dir = AGENTS_DIR / test_agent
    if test_dir.exists():
        shutil.rmtree(test_dir)

    # 创建新记忆
    memory = SoloMemory(test_agent)
    memory.init_memory()

    # 写入数据
    test_decision = f"测试决策_{time.time()}"
    memory.append_decision(test_decision, "测试理由")

    test_learning = f"测试学习_{time.time()}"
    memory.append_learning(test_learning)

    test_todo = f"测试待办_{time.time()}"
    memory.append_todo(test_todo)

    # 重新读取
    memory2 = SoloMemory(test_agent)
    decisions = memory2.read_decisions()
    learnings = memory2.read_learnings()
    todos = memory2.read_todos()

    result.add("T5.1", len(decisions) > 0, f"决策记录存在: {len(decisions)} 条")
    result.add("T5.2", len(learnings) > 0, f"学习记录存在: {len(learnings)} 条")
    result.add("T5.3", len(todos) > 0, f"待办记录存在: {len(todos)} 条")

    # 验证最新记录
    latest_decision = decisions[0]["cells"][1] if decisions else ""
    result.add("T5.4", test_decision in latest_decision, f"最新决策匹配: '{latest_decision[:30]}'")

    return result


def test_t6_empty_memory():
    """T6: 空记忆处理"""
    print("\n[T6] 空记忆处理测试")
    result = TestResult()

    test_agent = "test_empty"

    # 确保目录不存在
    test_dir = AGENTS_DIR / test_agent
    if test_dir.exists():
        shutil.rmtree(test_dir)

    # 初始化
    memory = SoloMemory(test_agent)
    success = memory.init_memory()

    result.add("T6.1", success, "初始化成功")
    result.add("T6.2", test_dir.exists(), "目录创建成功")
    result.add("T6.3", memory.main_file.exists(), "主文件创建成功")
    result.add("T6.4", memory.decisions_file.exists(), "决策文件创建成功")

    # 清理
    if test_dir.exists():
        shutil.rmtree(test_dir)

    return result


def test_t7_length_check():
    """T7: 主文件超长检查"""
    print("\n[T7] 主文件长度检查测试")
    result = TestResult()

    memory = SoloMemory("codex")
    lines, is_long = memory.check_main_length()

    result.add("T7.1", lines > 0, f"主文件有内容: {lines} 行")
    result.add("T7.2", isinstance(is_long, bool), "返回超长标志")

    return result


def test_t8_concurrent_write():
    """T8: 并发写入测试"""
    print("\n[T8] 并发写入测试")
    result = TestResult()

    test_agent = "test_concurrent"

    # 清理并初始化
    test_dir = AGENTS_DIR / test_agent
    if test_dir.exists():
        shutil.rmtree(test_dir)

    memory = SoloMemory(test_agent)
    memory.init_memory()

    # 并发写入计数
    success_count = [0]
    errors = []

    def write_decision(i):
        try:
            m = SoloMemory(test_agent)
            if m.append_decision(f"并发决策_{i}", f"线程{i}"):
                success_count[0] += 1
        except Exception as e:
            errors.append(str(e))

    # 启动多个线程
    threads = []
    for i in range(5):
        t = threading.Thread(target=write_decision, args=(i,))
        threads.append(t)
        t.start()

    # 等待完成
    for t in threads:
        t.join()

    # 验证
    memory2 = SoloMemory(test_agent)
    decisions = memory2.read_decisions(limit=10)

    result.add("T8.1", len(errors) == 0, f"无写入错误: {errors if errors else 'OK'}")
    result.add("T8.2", success_count[0] == 5, f"所有写入成功: {success_count[0]}/5")
    result.add("T8.3", len(decisions) >= 5, f"记录数量正确: {len(decisions)} >= 5")

    # 清理
    if test_dir.exists():
        shutil.rmtree(test_dir)

    return result


def test_t9_mixed_keywords():
    """T9: 混合关键词提取（修复验证）"""
    print("\n[T9] 混合关键词提取测试")
    result = TestResult()

    # 一行中包含多个关键词
    mixed_text = "分析完成 DECISION: 选择方案A成本更低 LEARNED: 需要考虑并发 TODO: 明天提交代码"

    items = extract_memory_items(mixed_text, set())

    decision = items.get("decision", [])
    learned = items.get("learned", [])
    todo = items.get("todo", [])

    # 验证不会交叉捕获
    result.add("T9.1", len(decision) > 0, f"决策提取: {decision}")
    result.add("T9.2", len(learned) > 0, f"学习提取: {learned}")
    result.add("T9.3", len(todo) > 0, f"待办提取: {todo}")

    # 验证不会捕获到下一个关键词
    if decision:
        has_leaked = "LEARNED" in decision[0] or "TODO" in decision[0]
        result.add("T9.4", not has_leaked, f"决策无泄漏: '{decision[0][:30]}'")

    return result


def run_all_tests():
    """运行所有测试"""
    print("="*50)
    print("P0.2 Solo Memory 测试套件")
    print("="*50)

    all_results = []

    tests = [
        test_t1_read_memory,
        test_t2_decision,
        test_t3_learning,
        test_t4_todo,
        test_t5_persistence,
        test_t6_empty_memory,
        test_t7_length_check,
        test_t8_concurrent_write,
        test_t9_mixed_keywords,
    ]

    for test in tests:
        try:
            result = test()
            all_results.append(result)
        except Exception as e:
            print(f"\n❌ {test.__name__} 异常: {e}")
            import traceback
            traceback.print_exc()

    # 汇总
    print("\n" + "="*50)
    print("总汇总")
    print("="*50)

    total_passed = sum(r.passed for r in all_results)
    total_failed = sum(r.failed for r in all_results)
    total = total_passed + total_failed

    print(f"总计: {total_passed}/{total} 通过")

    if total_failed > 0:
        print(f"\n❌ 有 {total_failed} 项失败")
        return False
    else:
        print("\n✅ 所有测试通过!")
        return True


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
