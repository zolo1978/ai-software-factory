# iTerm Manager SOP

> 最后更新: 2026-03-22
> 状态: ✅ 已验证 (100% E2E 通过)

---

## 必知必会（最高优先级）

### 1. async_send_text() 不会自动提交！

```
╔══════════════════════════════════════════════════════════════════════════════╗
║  async_send_text() 不会自动提交！必须在文本末尾加 \n 才能执行命令！              ║
║                                                                              ║
║  ❌ 错误: await session.async_send_text("ls")      # 只输入，不执行           ║
║  ✅ 正确: await session.async_send_text("ls\n")    # 输入并执行               ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

### 2. async_send_text("\n") 是换行不是回车！

对于 TUI 应用（如 codex, gemini, claude CLI），`async_send_text("\n")` 会输入换行符而不是执行命令。

**必须用 AppleScript 发送真实回车键：**

```python
enter_script = '''
tell application "iTerm2"
    activate
end tell
delay 0.5
tell application "System Events"
    keystroke return
end tell
'''
subprocess.run(["osascript", "-e", enter_script], capture_output=True, timeout=10)
```

### 3. ⚠️ 发送回车前必须先激活窗口！

```
╔══════════════════════════════════════════════════════════════════════════════╗
║  AppleScript keystroke return 发送到当前活动窗口！                            ║
║  如果 iTerm 窗口不是活动窗口，回车会发送到错误的地方！                          ║
║                                                                              ║
║  ✅ 正确流程：                                                                ║
║  1. await session.async_activate()  # 先激活 session                         ║
║  2. await asyncio.sleep(0.5)        # 等待焦点切换                           ║
║  3. subprocess.run([osascript...keystroke return])  # 再发送回车             ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

### 4. ⚠️ 发送后必须验证执行状态！（三层验证）

```
╔══════════════════════════════════════════════════════════════════════════════╗
║  发送指令后必须进行三层验证，确认指令已执行且响应正确！不能假设成功！            ║
║                                                                              ║
║  ✅ 正确流程（三层验证）：                                                    ║
║  1. 记录发送前的屏幕状态（hash最后10行）                                      ║
║  2. 发送指令（async_send_text + AppleScript回车）                            ║
║  3. 等待响应（await asyncio.sleep(wait_time)）                               ║
║  4. 获取发送后的屏幕状态                                                      ║
║  5. 验证1：屏幕是否有变化（hash比较）                                         ║
║  6. 验证2：是否有Agent响应标记（✦, •, ✓, │, ▸, ╭, ╰）                        ║
║  7. 验证3：响应内容是否包含期望值（expected_in_response）                     ║
║  8. 任何验证失败则重试（最多3次）                                             ║
║                                                                              ║
║  ❌ 错误：发送指令后直接返回，不验证                                           ║
║  ❌ 错误：只检查屏幕变化，不检查响应内容                                       ║
║  ✅ 正确：三层验证全部通过才返回                                               ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

**验证代码模板：**

```python
async def send(session, prompt: str, expected_in_response: str = None, wait: int = 8, max_retries: int = 3) -> str:
    """发送指令并验证执行（三层验证）"""
    async def get_screen():
        contents = await session.async_get_screen_contents()
        lines = [contents.line(i).string for i in range(contents.number_of_lines)
                 if hasattr(contents.line(i), 'string')]
        return lines, "\n".join(lines)

    for attempt in range(max_retries):
        # 记录发送前状态
        pre_lines, pre_screen = await get_screen()
        pre_hash = hash(tuple(pre_lines[-10:]))

        # 发送指令
        await session.async_activate()
        await asyncio.sleep(0.5)
        await session.async_send_text(prompt)
        await asyncio.sleep(0.3)
        subprocess.run(["osascript", "-e", '''
            tell application "iTerm2" to activate
            delay 0.3
            tell application "System Events" to keystroke return
        '''], capture_output=True, timeout=10)
        await asyncio.sleep(wait)

        # 获取发送后状态
        post_lines, post_screen = await get_screen()
        post_hash = hash(tuple(post_lines[-10:]))

        # 验证1：屏幕变化
        if pre_hash == post_hash:
            print(f"  ⚠️ 屏幕无变化，重试 {attempt+1}/{max_retries}")
            subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 53'],
                           capture_output=True, timeout=5)
            await asyncio.sleep(1)
            continue

        # 验证2：Agent响应标记
        has_marker = any(m in post_screen for m in ["✦", "•", "✓", "│", "▸", "╭", "╰"])
        if not has_marker:
            print(f"  ⚠️ 未检测到Agent响应标记，重试 {attempt+1}/{max_retries}")
            subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 53'],
                           capture_output=True, timeout=5)
            await asyncio.sleep(1)
            continue

        # 验证3：响应内容
        if expected_in_response and expected_in_response not in post_screen:
            print(f"  ⚠️ 响应不包含'{expected_in_response}'，重试 {attempt+1}/{max_retries}")
            subprocess.run(["osascript", "-e", 'tell application "System Events" to key code 53'],
                           capture_output=True, timeout=5)
            await asyncio.sleep(1)
            continue

        # 全部验证通过
        print(f"  ✅ 验证通过 (屏幕变化: {len(post_screen) - len(pre_screen)} 字符)")
        return post_screen

    print(f"  ❌ 重试耗尽，验证失败")
    return post_screen
```

---

## 串行处理流程

### 核心原则：一个 Agent 完全成功后再处理下一个

```
for each agent:
    1. 创建窗口
    2. 配置 session（启动 LLM）
    3. 等待 LLM 就绪 ← 关键！
    4. 发送记忆提示文本
    5. 发送回车键
    6. 验证执行成功 ← 关键！
    7. 如果失败，重试（最多5次）
    8. 成功后才处理下一个 Agent
```

### 为什么必须串行？

1. **AppleScript 回车发送到当前活动窗口** - 并行处理会导致回车发送到错误的窗口
2. **需要验证执行结果** - 必须确认上一个 Agent 成功后才能继续
3. **方便调试** - 失败时能立即停止，不会影响后续 Agent

---

## 等待 LLM 就绪

不同 LLM 启动速度不同：
- codex: ~5秒
- gemini: ~10秒（最慢）
- claude: ~5秒

### 就绪检测标志

```python
# 检测就绪标志
if "Ready" in text or "ready" in text.lower() or "Type your message" in text or "›" in text or "❯" in text:
    # LLM 已就绪
```

### 等待逻辑

```python
for wait_attempt in range(30):  # 最多等待30秒
    contents = await session.async_get_screen_contents()
    text = "\n".join([...])
    if is_ready(text):
        break
    await asyncio.sleep(1)
```

---

## 验证执行成功

### 检测成功的标志

```python
if "我已记住" in text:
    # 成功！
```

### 检测待执行状态

```python
# 各种 Agent 的提示符
has_pending = any(
    ("›" in l or "❯" in l or ">" in l) and ("请阅读" in l or "MEMORY" in l)
    for l in last_lines
)
```

---

## 常见问题排查

### 问题：指令"跳空"没有进入输入框

**原因**：LLM 还没完全启动就发送了指令

**解决**：添加等待就绪逻辑，检测到 "Ready" 或输入提示符后再发送

### 问题：回车变成换行

**原因**：`async_send_text("\n")` 是换行符，不是回车键

**解决**：使用 AppleScript `keystroke return`

### 问题：回车发送到错误的窗口

**原因**：并行处理时 AppleScript 发送到当前活动窗口

**解决**：串行处理，一个 Agent 完成后再处理下一个

### 问题：memory_monitor 无法检测到 Agent 输出

**原因**：TUI 应用会覆盖 session name，导致 `name of s contains "xxx"` 匹配失败

**解决**：通过屏幕内容匹配 agent 标识符（如 "Gemini CLI"、"Claude"、"CODEX"）

```python
# ❌ 错误：依赖 session name
if name of s contains "gemini" then return contents of s

# ✅ 正确：遍历所有 session，在 Python 中匹配内容
sessions = all_sessions_script.split("===SESSION_START===")
for session_content in sessions:
    if "Gemini CLI" in session_content or "gemini" in session_content:
        return session_content
```

### 问题：memory_monitor 正则无法提取 DECISION:/TODO:/LEARNED: 内容

**原因**：复杂正则（跨行匹配）会导致截断，`.+?` 非贪婪匹配在换行处停止

**解决**：使用简单正则，只匹配同一行的内容

```python
# ❌ 错误：复杂正则会被截断
r'DECISION:\s*(.+?)(?=\s*(?:LEARNED:|TODO:)|$)'

# ✅ 正确：简单正则，匹配到换行
r'DECISION:\s*([^\n]+)'
```

### 问题：E2E 测试提示词被截断

**原因**：复杂提示词中的时间戳在输出时被换行，导致正则无法匹配完整内容

**解决**：使用简洁提示词，明确要求"不要换行"

```python
# ❌ 错误：复杂提示词可能被换行截断
prompt = f"请设定本周目标为完成{test_goal}，并在你的回复中输出'DECISION: {test_goal}'这一行文字"

# ✅ 正确：简洁提示词
prompt = f"请回复：DECISION:{test_goal}（不要换行）"
```

---

## 文件结构

```
软件工厂/
├── iterm_manager.py          # 主程序
├── agent_solo.py             # Solo Memory API
├── memory_monitor.py         # 记忆监控
├── heartbeat_daemon.py       # 心跳守护进程
├── output_monitor.py         # 输出监控
└── test_solo_3agents.json    # 配置文件
```

## 配置文件格式

```json
[
  {
    "name": "codex",
    "badge": "CODEX",
    "dir": "/path/to/project",
    "llm_cmd": "codex",
    "title_delay": 5,
    "heartbeat": true,
    "heartbeat_interval": 5,
    "memory": true
  }
]
```

## 运行命令

```bash
# 清理旧窗口和进程
osascript -e 'tell application "iTerm2" to close every window'
pkill -f "iterm_manager|heartbeat|memory_monitor|output_monitor"

# 运行
python3 iterm_manager.py test_solo_3agents.json
```

---

## 测试验证

### 单元测试

```bash
python3 test_solo_memory.py
```

### 端到端测试

运行 iTerm Manager 后，验证每个 Agent 能正确回答代号：
- codex = 小蓝
- gemini = 小红
- claude = 小黄
