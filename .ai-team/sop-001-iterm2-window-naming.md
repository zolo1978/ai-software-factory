# SOP-001: iTerm2 多窗口创建与命名

> 沉淀日期：2026-03-21
> 更新日期：2026-03-21
> 用途：分布式管理 AgentTeamSOP 基础操作

## 概述

本文档记录如何通过 AppleScript 自动化创建 iTerm2 窗口并正确命名，用于多 AI Agent 并行协作场景。

---

## ⚠️ 硬性规则（不可跳过）

```
┌─────────────────────────────────────────────────────────────┐
│  🚨 每次发送指令前必须强制对齐窗口编号 🚨                    │
│                                                             │
│  不对齐 = 一切都废 = 绝对禁止执行后续步骤                     │
│                                                             │
│  对齐命令：                                                  │
│  osascript -e 'tell application "iTerm2"                    │
│    set i to 1                                               │
│    repeat with aWindow in windows                           │
│      log "Window " & i & ": \"" & name of aWindow & "\""    │
│      set i to i + 1                                         │
│    end repeat                                               │
│  end tell'                                                  │
│                                                             │
│  确认目标窗口编号后才能发送命令                               │
└─────────────────────────────────────────────────────────────┘
```

---

## 重要教训

在开发此 SOP 过程中犯过的错误：

| 错误 | 原因 | 解决方案 |
|------|------|----------|
| 窗口编号混淆 | 批量创建窗口后编号不按预期顺序 | **逐个窗口完成全流程后再创建下一个** |
| 命令发错窗口 | 假设 Window 2 是新创建的窗口 | **发送任何命令前必须先对齐窗口编号** |
| 标题被覆盖 | oh-my-zsh 自动标题功能 | 必须先设置 `DISABLE_AUTO_TITLE=true` |
| 流程混乱 | 切换目录和命名顺序不对 | 先命名，再切换目录，最后启动 LLM |
| 跳过对齐步骤 | 着急执行，跳过验证 | **每步操作前都要先查询确认窗口编号** |

---

## 推荐流程（逐个窗口完成）

**核心原则**：一个窗口完成全部流程后再创建下一个，避免窗口编号混乱。

### 单窗口完整流程

```
1. 创建 1 个窗口
2. 等待 5 秒（让窗口完全初始化）
3. ⚠️ 对齐窗口编号（查询确认新窗口是 Window 几）
4. 改名
5. 切换工作目录
6. 启动 LLM
7. 重复 1-6 创建下一个窗口
```

### ⚠️ 关键步骤：对齐窗口编号

**在发送任何命令之前，必须先执行此步骤确认窗口编号！**

```bash
# 对齐窗口编号 - 查询当前所有窗口
osascript -e 'tell application "iTerm2"
  set i to 1
  repeat with aWindow in windows
    set winName to name of aWindow
    log "Window " & i & ": \"" & winName & "\""
    set i to i + 1
  end repeat
end tell'
```

**输出示例**：
```
Window 1: "⠐ Claude Code"
Window 2: "weifengchen@weifengdeMac-Studio:~"
```

**解读**：
- Window 1 是当前 Claude Code 窗口
- Window 2 是新创建的窗口（目标窗口）
- 后续所有命令都发送到 Window 2

### 实际操作示例

#### 窗口 1: codex

```bash
# 步骤 1: 创建窗口
osascript -e 'tell application "iTerm2"
  create window with default profile
end tell'

# 步骤 2: 等待 5 秒
sleep 5

# 步骤 3: 改名
osascript -e 'tell application "iTerm2"
  tell current session of window 2
    write text "DISABLE_AUTO_TITLE=true; printf \"\\033]0;codex\\a\""
  end tell
end tell'

# 步骤 4: 切换工作目录
osascript -e 'tell application "iTerm2"
  tell current session of window 2
    write text "cd /Users/weifengchen/Library/Mobile\\ Documents/com~apple~CloudDocs/软件工厂"
  end tell
end tell'

# 步骤 5: 启动 LLM
osascript -e 'tell application "iTerm2"
  tell current session of window 2
    write text "codex"
  end tell
end tell'
```

#### 窗口 2: gemini

```bash
# 重复上述流程，改名为 gemini，启动命令为 gemini
```

#### 窗口 3: claude-worker

```bash
# 重复上述流程，改名为 claude-worker，启动命令为 claude
```

---

## 核心技术发现

### 0. Badge 是最可靠的窗口标识（v9 新增）

**问题**：窗口标题会被 LLM 进程的输出覆盖（如 gemini 的 "◇ Ready"），导致无法通过标题识别窗口。

**解决**：使用 **badge** 作为窗口识别的主要方式。

| 标识方式 | 可靠性 | 说明 |
|----------|--------|------|
| Badge | ⭐⭐⭐⭐⭐ | 最可靠，始终显示在窗口右上角 |
| Profile Name | ⭐⭐⭐⭐ | 通过 API 可靠，但用户不可见 |
| Window Title | ⭐⭐ | 容易被 LLM 进程覆盖 |

**识别窗口的标准方法**：
```python
# 通过 Badge 识别每个窗口是哪个 Agent
import iterm2

async def identify_windows(conn):
    app = await iterm2.async_get_app(conn)

    for i, w in enumerate(app.windows):
        if w.tabs:
            for t in w.tabs:
                for s in t.sessions:
                    profile = await s.async_get_profile()
                    badge = profile.badge_text if profile else ""

                    # 通过 badge 识别 agent
                    if badge in ["codex", "gemini", "claude-worker"]:
                        print(f"Window {i+1}: {badge}")
                    elif badge == "":
                        print(f"Window {i+1}: iTerm2 默认窗口")

iterm2.run_until_complete(identify_windows)
```

**输出示例**：
```
Window 1: iTerm2 默认窗口
Window 2: codex
Window 3: gemini
Window 4: claude-worker
```

**快速查看（一行命令）**：
```bash
python3 -c "
import iterm2
async def show(conn):
    app = await iterm2.async_get_app(conn)
    for i,w in enumerate(app.windows):
        for t in w.tabs:
            for s in t.sessions:
                p = await s.async_get_profile()
                b = p.badge_text if p else ''
                print(f'Window {i+1}: {b if b else \"(默认)\"}')
iterm2.run_until_complete(show)
"
```

---

## 启动后状态检查（必须执行）

**目的**：确保每个 Agent 窗口都已进入工作状态，处理需要确认的对话框。

### 状态检查脚本

```python
import iterm2

async def check_all_agents(conn):
    app = await iterm2.async_get_app(conn)

    for i, w in enumerate(app.windows):
        for t in w.tabs:
            for s in t.sessions:
                profile = await s.async_get_profile()
                badge = profile.badge_text if profile else ""

                if badge in ["codex", "gemini", "claude-worker"]:
                    contents = await s.async_get_screen_contents()
                    text = "\n".join([contents.line(j).string
                                     for j in range(contents.number_of_lines)
                                     if hasattr(contents.line(j), 'string')])

                    # 检测状态
                    if "Yes, I trust this folder" in text:
                        print(f"⚠️ {badge}: 需要确认信任文件夹")
                    elif "Bypass Permissions" in text and "Yes, I accept" in text:
                        print(f"⚠️ {badge}: 需要确认 Bypass Permissions")
                    elif "Ready" in text or "Type your message" in text or "◇" in text:
                        print(f"✅ {badge}: 已就绪")
                    else:
                        print(f"❓ {badge}: 状态未知")

iterm2.run_until_complete(check_all_agents)
```

### 常见确认对话框

| 对话框类型 | 触发条件 | 处理方式 |
|------------|----------|----------|
| 信任文件夹 | 首次在新目录运行 | 按 `1` 然后 `Enter` |
| Bypass Permissions | 使用 `--dangerously-skip-permissions` | 按 `2` 然后 `Enter` |

### 手动确认步骤

1. 在 iTerm2 中切换到对应窗口（通过 Badge 识别）
2. 阅读对话框内容
3. 按数字键选择选项
4. 按 `Enter` 确认
5. 重新运行状态检查脚本验证

### ⚠️ TUI 对话框特殊处理

**关键发现**：Claude Code 的确认对话框是 TUI overlay，**不响应标准输入**。

**必须满足以下条件才能正确发送按键**：
1. iTerm2 窗口必须处于**活动状态**（`activate`）
2. 目标窗口必须位于**最前面**（`set index to 1`）
3. 使用 `System Events` 的 `keystroke` 而不是 `write text`

**正确的 AppleScript 模板**：
```applescript
tell application "iTerm2"
    activate
    set index of window 4 to 1  -- 目标窗口索引
    delay 0.3
end tell

tell application "System Events"
    keystroke "1"  -- 或 "2"
    delay 0.2
    keystroke return
end tell
```

**错误的写法**（按键会发送到背景 shell）：
```applescript
tell current session of window 4
    write text "1"  -- ❌ 这会发送到 shell，不是对话框
end tell
```

### 1. oh-my-zsh 自动标题机制

**问题**：oh-my-zsh 会在每次 shell 提示符时自动覆盖窗口标题。

**解决**：必须先禁用自动标题再发送 OSC 序列。

```bash
DISABLE_AUTO_TITLE=true; printf "\033]0;名称\a"
```

### 2. OSC 转义序列

| 序列 | 含义 | 示例 |
|------|------|------|
| `\033]0;` | 设置窗口和图标标题 | `printf "\033]0;title\a"` |
| `\033]2;` | 仅设置窗口标题 | `printf "\033]2;window\a"` |
| `\a` 或 `\007` | BEL 字符，序列终止符 | - |

### 3. iTerm 应用名称

⚠️ **重要**：确认实际安装的应用名称

```bash
# 检查 iTerm 应用位置
ls /Applications/ | grep -i term

# 可能的名称：
# - iTerm.app  → 使用 tell application "iTerm"
# - iTerm2.app → 使用 tell application "iTerm2"
```

本系统安装的是 `iTerm.app`，AppleScript 中使用 `tell application "iTerm"`

### 4. iTerm 窗口编号规则

- Window 1 通常是当前运行的窗口
- 新创建的窗口编号**不是固定顺序**
- **必须先查询确认编号再操作**

```bash
# 查询当前窗口状态
osascript -e 'tell application "iTerm2"
  set i to 1
  repeat with aWindow in windows
    set winName to name of aWindow
    log "Window " & i & ": \"" & winName & "\""
    set i to i + 1
  end repeat
end tell'
```

---

## 完整 SOP 模板

### 启动多个 LLM Agent 的标准流程

```bash
#!/bin/bash
# start-agents.sh - 启动多个 LLM Agent

WORK_DIR="/Users/weifengchen/Library/Mobile Documents/com~apple~CloudDocs/软件工厂"

# 定义 Agent 配置
# 格式: "窗口名称:启动命令"
AGENTS=(
  "codex:codex"
  "gemini:gemini"
  "claude-worker:claude"
)

# 函数：创建并配置单个窗口
create_agent_window() {
  local name=$1
  local cmd=$2

  echo "创建窗口: $name"

  # 1. 创建窗口
  osascript -e 'tell application "iTerm2"
    create window with default profile
  end tell'

  # 2. 等待初始化
  sleep 5

  # 3. 获取新窗口编号（假设是最后一个）
  # 注意：实际使用时需要确认窗口编号

  # 4. 改名（需要确认正确的窗口编号）
  osascript -e "tell application \"iTerm2\"
    tell current session of window 2
      write text \"DISABLE_AUTO_TITLE=true; printf \\\"\\\\033]0;$name\\\\a\\\"\"
    end tell
  end tell"

  sleep 1

  # 5. 切换目录
  osascript -e 'tell application "iTerm2"
    tell current session of window 2
      write text "cd /Users/weifengchen/Library/Mobile\\ Documents/com~apple~CloudDocs/软件工厂"
    end tell
  end tell'

  sleep 1

  # 6. 启动 LLM
  osascript -e "tell application \"iTerm2\"
    tell current session of window 2
      write text \"$cmd\"
    end tell
  end tell"

  echo "窗口 $name 创建完成"
  sleep 2
}

# 逐个创建窗口
for agent in "${AGENTS[@]}"; do
  IFS=':' read -r name cmd <<< "$agent"
  create_agent_window "$name" "$cmd"
done

echo "所有 Agent 窗口创建完成"
```

---

## 已知限制

| 限制 | 说明 | 变通方案 |
|------|------|----------|
| 窗口编号不固定 | 新窗口编号顺序不可预测 | 逐个创建，每次确认编号 |
| 禁用标题仅当前 shell 有效 | 新 shell 会恢复自动标题 | 每次操作前设置 DISABLE_AUTO_TITLE |
| AppleScript 无法直接设置 window name | iTerm2 限制 | 使用 OSC 序列 |

---

## 验证命令

```bash
# 检查所有窗口状态
osascript -e 'tell application "iTerm2"
  set i to 1
  repeat with aWindow in windows
    set winName to name of aWindow
    set sessName to name of current session of aWindow
    log "Window " & i & ": \"" & winName & "\" / session: \"" & sessName & "\""
    set i to i + 1
  end repeat
end tell'
```

---

---

## 自动化脚本

### 脚本位置

```
软件工厂/iterm_manager.py
```

### 使用方法

**方式一：通过 JSON 字符串**
```bash
python iterm_manager.py --config '[{"name":"codex","llm":"codex","dir":"/path/to/project"}]'
```

**方式二：通过配置文件**
```bash
# 创建配置文件 config.json
echo '[
  {"name": "codex", "llm": "codex", "dir": "/Users/weifengchen/projects/repo1"},
  {"name": "gemini", "llm": "gemini", "dir": "/Users/weifengchen/projects/repo2"},
  {"name": "claude", "llm": "claude", "dir": "/Users/weifengchen/projects/repo3"}
]' > config.json

# 运行脚本
python iterm_manager.py --config config.json
# 或
python iterm_manager.py config.json
```

### 配置字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| `name` | 是 | 窗口名称 |
| `llm` | 否 | LLM 命令（如 `codex`, `gemini`, `claude`） |
| `llm_cmd` | 否 | 完整启动命令（优先于 llm） |
| `dir` | 否 | 工作目录（默认 `~`） |

### 日志位置

```
软件工厂/logs/iterm_manager.log
```

---

## 验证脚本

### 语法检查
```bash
python3 -m py_compile iterm_manager.py && echo "✅ 语法检查通过"
```

### 帮助信息
```bash
python3 iterm_manager.py --help
```

### 测试运行（dry-run）
```bash
# 创建测试配置
echo '[{"name": "test-window", "dir": "~"}]' > test_config.json

# 执行（会创建真实 iTerm2 窗口）
python3 iterm_manager.py --config test_config.json

# 查看日志
cat logs/iterm_manager.log
```

### 验证窗口创建
```bash
# 执行后检查窗口列表
osascript -e 'tell application "iTerm2"
  set i to 1
  repeat with aWindow in windows
    log "Window " & i & ": \"" & name of aWindow & "\""
    set i to i + 1
  end repeat
end tell'
```

---

## 故障排查

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| `osascript: command not found` | macOS 环境变量问题 | 使用完整路径 `/usr/bin/osascript` |
| `找不到文件"iTerm2"` | 应用名称不匹配 | 检查 `/Applications/` 确认是 `iTerm.app` 还是 `iTerm2.app` |
| 窗口编号错误 | 窗口创建顺序不确定 | 脚本自动获取最新窗口，无需手动对齐 |
| 标题未改变 | oh-my-zsh 覆盖 | 脚本已设置 `DISABLE_AUTO_TITLE=true` |
| 目录切换失败 | 路径含空格 | 脚本自动处理引号转义 |
| LLM 启动失败 | 命令不存在 | 检查 `llm` 或 `llm_cmd` 配置 |

---

## 变更历史

| 日期 | 变更内容 |
|------|----------|
| 2026-03-21 | 初版：创建、切换目录、命名三步流程 |
| 2026-03-21 | v2：改为逐个窗口完成全流程，避免编号混乱 |
| 2026-03-21 | v3：**新增"对齐窗口编号"步骤，发送任何命令前必须先查询确认窗口编号** |
| 2026-03-21 | v4：**新增 Python 自动化脚本 iterm_manager.py**，支持 CLI 和配置文件两种方式 |
| 2026-03-21 | v5：**修复应用名称问题**（`iTerm2` → `iTerm`），改用 `open -a iTerm` 创建窗口（更可靠） |
| 2026-03-21 | v6：**优化 iCloud 路径等待时间**：窗口创建后 2s → shell 就绪 1s → cd 后 2s → LLM 启动 5s |
| 2026-03-21 | v7：**发现 iTerm2 API 核心问题** - `Window.async_create()` 返回的 session 可能被分配到错误的窗口；session_id 差值法也无法解决 |
| 2026-03-21 | v8：**✅ 两阶段法成功**：先创建所有窗口收集 session_id → 再配置 profile.name 和 badge，解决了 session 错乱问题 |
| 2026-03-21 | v9：**✅ 验证通过**：两阶段法成功创建 codex/gemini/claude-worker 三个窗口，profile 和 badge 设置正确。窗口标题可能被 LLM 覆盖（如 "Ready"），但 badge 始终正确显示，可用于识别窗口 |
| 2026-03-21 | v10：**新增启动后状态检查流程**：添加窗口状态检测脚本、常见确认对话框处理方式、手动确认步骤 |
| 2026-03-21 | v11：**TUI 对话框处理方法**：发现 Claude Code 对话框是 TUI overlay，必须激活窗口后用 System Events keystroke 发送按键，不能用 write text |
