#!/usr/bin/env python3
"""
深圳时钟 - iTerm 终端版

功能：
1. 显示深圳时间 (UTC+8)
2. 与记忆系统时间同步（使用同一个 shenzhen_time 模块）
3. 常驻运行

启动：
  python3 clock.py

集成到 iTerm Manager：
  在配置中添加一个 clock agent
"""
import time
import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

# 使用统一的深圳时间模块
from shenzhen_time import (
    SHENZHEN_TZ,
    get_shenzhen_now,
    get_shenzhen_date,
    get_shenzhen_time,
    get_shenzhen_week_range,
    get_shenzhen_week_number
)


def clear_screen():
    """清屏"""
    os.system('clear')


def get_weekday_cn():
    """获取中文星期"""
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]
    return weekdays[get_shenzhen_now().weekday()]


def render_bar(percent, width):
    """渲染进度条"""
    filled = int(percent / 100 * width)
    empty = width - filled
    return "█" * filled + "░" * empty


def render_clock():
    """渲染时钟界面"""
    now = get_shenzhen_now()

    # 时间
    hour = now.strftime("%H")
    minute = now.strftime("%M")
    second = now.strftime("%S")

    # 日期
    date_str = now.strftime("%Y年%m月%d日")
    weekday = get_weekday_cn()
    week_start, week_end = get_shenzhen_week_range()
    week_num = get_shenzhen_week_number()

    # 格式化周范围显示
    week_display = f"{week_start[5:]} ~ {week_end[5:]}"  # 只显示月/日

    # 计算进度
    day_seconds = now.hour * 3600 + now.minute * 60 + now.second
    day_progress = day_seconds / 86400 * 100

    week_seconds = now.weekday() * 86400 + day_seconds
    week_progress = week_seconds / (7 * 86400) * 100

    # 清屏并移动光标到顶部
    sys.stdout.write("\033[2J\033[H")

    # 渲染
    print()
    print()
    print("  ╔══════════════════════════════════════════╗")
    print("  ║                                          ║")
    print("  ║       🕐 深圳时间 (UTC+8)                ║")
    print("  ║                                          ║")
    print(f"  ║          {hour} : {minute} : {second}                   ║")
    print("  ║                                          ║")
    print(f"  ║       {date_str} 周{weekday}                  ║")
    print("  ║                                          ║")
    print(f"  ║       第 {week_num:2d} 周 ({week_display})              ║")
    print("  ║                                          ║")
    print("  ╠══════════════════════════════════════════╣")
    print("  ║                                          ║")
    print(f"  ║   今日进度: {render_bar(day_progress, 24)} {day_progress:5.1f}%  ║")
    print("  ║                                          ║")
    print(f"  ║   本周进度: {render_bar(week_progress, 24)} {week_progress:5.1f}%  ║")
    print("  ║                                          ║")
    print("  ╠══════════════════════════════════════════╣")
    print("  ║                                          ║")
    print("  ║   📝 记忆系统同步                         ║")
    print(f"  ║   日期格式: {get_shenzhen_date()}               ║")
    print(f"  ║   时间格式: {get_shenzhen_time()}         ║")
    print("  ║                                          ║")
    print("  ╚══════════════════════════════════════════╝")
    print()
    print("   按 Ctrl+C 退出  |  与 JOURNAL.md 时间同步")
    print()

    sys.stdout.flush()


def main():
    """主循环"""
    # 隐藏光标
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()

    try:
        while True:
            render_clock()
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        # 显示光标
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()
        clear_screen()
        print("时钟已退出")


if __name__ == "__main__":
    main()
