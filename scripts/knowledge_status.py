#!/usr/bin/env python3
"""检查 dianqi-pro 参考知识的时效性。

标准与限值会换版，超期的知识文件在用于合规判定前必须重新核对。
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REF_DIR = SKILL_DIR / "references"

WARN_DAYS = 180
STALE_DAYS = 365


def read_updated(path: Path) -> dt.date | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^updated:\s*(\d{4}-\d{2}-\d{2})\s*$", text, re.MULTILINE)
    if not m:
        return None
    try:
        return dt.date.fromisoformat(m.group(1))
    except ValueError:
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="检查知识文件时效")
    ap.add_argument("--gate", action="store_true", help="存在超期/缺失日期时返回非 0")
    ap.add_argument("--today", default=None, help="覆盖今天日期（YYYY-MM-DD），便于测试")
    args = ap.parse_args(argv)

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    files = sorted(REF_DIR.glob("*.md"))
    if not files:
        print(f"未找到参考文件：{REF_DIR}")
        return 1

    stale, warn, missing = [], [], []
    print(f"{'状态':<6}{'文件':<28}{'更新日期':<12}{'天数':>6}")
    print("-" * 56)
    for f in files:
        d = read_updated(f)
        if d is None:
            print(f"{'缺失':<6}{f.name:<28}{'-':<12}{'-':>6}")
            missing.append(f.name)
            continue
        age = (today - d).days
        if age > STALE_DAYS:
            tag = "超期"
            stale.append(f.name)
        elif age > WARN_DAYS:
            tag = "预警"
            warn.append(f.name)
        else:
            tag = "正常"
        print(f"{tag:<6}{f.name:<28}{d.isoformat():<12}{age:>6}")

    print()
    if stale:
        print(f"超期（>{STALE_DAYS} 天），用于合规判定前必须联网核对现行标准：{', '.join(stale)}")
    if warn:
        print(f"预警（>{WARN_DAYS} 天），建议复核：{', '.join(warn)}")
    if missing:
        print(f"缺少 updated 日期，视为不可信：{', '.join(missing)}")
    if not (stale or warn or missing):
        print("全部在有效期内。")

    if args.gate and (stale or missing):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
