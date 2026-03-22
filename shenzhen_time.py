#!/usr/bin/env python3
"""
深圳时间工具模块

所有 Agent 记忆系统使用统一时区：深圳时间 (UTC+8)
"""
from datetime import datetime, timezone, timedelta

# 深圳时区
SHENZHEN_TZ = timezone(timedelta(hours=8))


def get_shenzhen_now() -> datetime:
    """获取深圳当前时间"""
    return datetime.now(SHENZHEN_TZ)


def get_shenzhen_date() -> str:
    """获取深圳当前日期 (YYYY-MM-DD)"""
    return get_shenzhen_now().strftime("%Y-%m-%d")


def get_shenzhen_time() -> str:
    """获取深圳当前时间 (YYYY-MM-DD HH:MM:SS)"""
    return get_shenzhen_now().strftime("%Y-%m-%d %H:%M:%S")


def get_shenzhen_timestamp() -> str:
    """获取深圳时间戳 (HHMMSS)"""
    return get_shenzhen_now().strftime("%H%M%S")


def get_shenzhen_week_range() -> tuple[str, str]:
    """获取本周日期范围（周一到周日）

    Returns:
        (周一日期, 周日日期) 格式 "YYYY-MM-DD"
    """
    now = get_shenzhen_now()
    # weekday(): 周一=0, 周日=6
    monday = now - timedelta(days=now.weekday())
    sunday = monday + timedelta(days=6)
    return (
        monday.strftime("%Y-%m-%d"),
        sunday.strftime("%Y-%m-%d")
    )


def get_shenzhen_week_number() -> int:
    """获取当前是第几周（ISO周数）"""
    return get_shenzhen_now().isocalendar()[1]


def format_date_for_journal() -> str:
    """格式化日期用于日记"""
    return get_shenzhen_date()


def format_week_for_journal() -> str:
    """格式化周范围用于日记"""
    start, end = get_shenzhen_week_range()
    # 只显示月-日
    return f"{start[5:]} ~ {end[5:]}"


def get_shenzhen_week_number() -> int:
    """获取当前是第几周（ISO周数）"""
    return get_shenzhen_now().isocalendar()[1]


def format_week_range(start: str, end: str) -> str:
    """格式化周范围显示

    Args:
        start: 开始日期 "YYYY-MM-DD"
        end: 结束日期 "YYYY-MM-DD"

    Returns:
        "YYYY-MM-DD ~ MM-DD" 格式
    """
    if not start or not end:
        return ""
    # 如果同年，结束日期只显示月-日
    if start[:4] == end[:4]:
        return f"{start} ~ {end[5:]}"
    return f"{start} ~ {end}"


# CLI 测试
if __name__ == "__main__":
    print("=" * 40)
    print("  深圳时间工具")
    print("=" * 40)
    print(f"  当前时间: {get_shenzhen_time()}")
    print(f"  当前日期: {get_shenzhen_date()}")
    print(f"  时间戳:   {get_shenzhen_timestamp()}")
    week_start, week_end = get_shenzhen_week_range()
    print(f"  本周范围: {format_week_range(week_start, week_end)}")
    print(f"  第几周:   {get_shenzhen_week_number()}")
    print("=" * 40)
