# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

软件工厂 (Software Factory) is an AI-assisted development workspace for multi-agent collaboration and specification-driven development.

## Directory Structure

```
.ai-team/           # Multi-AI collaboration workspace
├── board.md        # Shared whiteboard for agent coordination
├── retrospective.md # Post-mortem analysis and automation patterns
└── chapter-*.md    # Creative work outputs

.spec-workflow/     # Specification-driven development system
├── templates/      # Document templates (requirements, design, tasks)
├── user-templates/ # Custom template overrides
├── specs/          # Feature specifications
├── steering/       # Project steering documents (product.md, tech.md)
├── approvals/      # Approval workflow tracking
└── archive/        # Completed specifications

.claude/            # Claude Code configuration
└── settings.local.json
```

## Spec Workflow System

Uses MCP `spec-workflow` server for structured feature development:

1. **Requirements** → `.spec-workflow/specs/{feature}/requirements.md`
2. **Design** → `.spec-workflow/specs/{feature}/design.md`
3. **Tasks** → `.spec-workflow/specs/{feature}/tasks.md`
4. **Implementation** → Tracked via `spec-status`, `log-implementation` tools

### Key MCP Tools

- `mcp__spec-workflow__spec-workflow-guide` - Load workflow instructions
- `mcp__spec-workflow__spec-status` - Check specification progress
- `mcp__spec-workflow__log-implementation` - Record implementation details
- `mcp__spec-workflow__approvals` - Manage document approvals

## Multi-Agent Collaboration

This workspace supports coordinated work between multiple AI agents using the **Blackboard Pattern**:

- **Shared Whiteboard**: `.ai-team/board.md` is the coordination hub
- **Status Tracking**: Task tables with status columns (⏳ in progress, ✅ completed)
- **Discussion Format**: Issue tables with columns for each agent's input
- **Consensus Building**: Final decisions recorded in dedicated sections

### iTerm2 Automation

Multi-window AI orchestration via `iterm2` Python library:

```python
import iterm2

async with iterm2.Connection() as conn:
    app = await iterm2.async_get_app(conn)
    session = app.windows[0].current_tab.current_session
    await session.async_send_text("prompt\n")  # Always include newline
```

**Common Pitfalls:**
- `async_send_text()` does not auto-submit; append `\x0d` (Enter) explicitly
- Handle confirmation dialogs: "allow all edits" → send `2\x0d`
- Always verify execution state after sending commands

## Working Conventions

### Task Format in board.md

```markdown
| 任务ID | 任务描述 | 负责人 | 状态 | 开始时间 | 完成时间 |
|--------|----------|--------|------|----------|----------|
| M1     | 议题发言 | Agent  | ✅   | date     | date     |
```

### Discussion Format

```markdown
### 议题N：{Topic}
**问题：** {Question}

| 专家 | 发言 |
|------|------|
| Agent1 | {Response} |
| Agent2 | {Response} |

**共识：** {Final decision}
```

## Template Customization

Override default spec-workflow templates by creating files in `.spec-workflow/user-templates/`:
- `requirements-template.md`
- `design-template.md`
- `tasks-template.md`
- `product-template.md`, `tech-template.md`, `structure-template.md`
