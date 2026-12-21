#!/usr/bin/env python3
"""电气回路 / PLC 程序静态安全审查器（dianqi-pro）

对导出的 AWL / SCL / I/O 表做静态检查，给出"必须改 / 建议改 / 提醒"三级结论。
不是仿真器，不能替代 PLC 编译和现场调试；只做规则层面的风险发现。

用法：
    python3 ee_review.py 文件或目录
    python3 ee_review.py program.awl
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LEVEL = {"FAIL": "必须改", "WARN": "建议改", "INFO": "提醒"}


class Review:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, str]] = []

    def add(self, level: str, code: str, msg: str) -> None:
        self.items.append((level, code, msg))

    def summary(self) -> int:
        counts = {k: 0 for k in LEVEL}
        for lv, _c, _m in self.items:
            counts[lv] += 1
        for lv, code, msg in self.items:
            print(f"[{LEVEL[lv]}] {code}: {msg}")
        print()
        print(f"共 {len(self.items)} 条：必须改 {counts['FAIL']}，"
              f"建议改 {counts['WARN']}，提醒 {counts['INFO']}")
        return 1 if counts["FAIL"] else 0


def _networks(text: str) -> list[tuple[str, list[str]]]:
    """按 Network 分块，返回 (标题, 指令行列表)。"""
    blocks = re.split(r"(?im)^Network\s+(\d+)", text)
    out = []
    for i in range(1, len(blocks), 2):
        title = f"Network {blocks[i]}"
        lines = [x.strip() for x in blocks[i + 1].splitlines()
                 if x.strip() and not x.strip().startswith("//")]
        out.append((title, lines))
    return out


def review_awl(text: str, r: Review) -> None:
    if "ORGANIZATION_BLOCK" not in text:
        r.add("FAIL", "AWL-001", "缺 ORGANIZATION_BLOCK…END_ORGANIZATION_BLOCK 壳，Micro/WIN 导入会失败")
    nets = _networks(text)
    if not nets:
        r.add("FAIL", "AWL-002", "没有找到 Network 分块，无法审查")
        return

    # 每个网络的输出
    outputs: dict[str, list[str]] = {}
    ton_in_net: dict[str, int] = {}
    star_q = None
    delta_q = None
    for idx, (title, lines) in enumerate(nets):
        ops = [re.split(r"\s+", x) for x in lines]
        eqs = [o[1] for o in ops if o[0] == "=" and len(o) > 1]
        for q in eqs:
            outputs.setdefault(q, []).append(title)
        if any(o[0] == "TON" for o in ops):
            for o in ops:
                if o[0] == "TON":
                    ton_in_net[o[1].rstrip(",")] = idx
        # 星角识别
        if any("星" in x for x in lines) or any(o[0] == "=" and "KMY" in x.upper() for o in ops for x in o):
            pass

    for q, where in outputs.items():
        if len(where) > 1:
            r.add("WARN", "AWL-003", f"输出 {q} 在 {len(where)} 个网络被赋值（{', '.join(where)}），"
                                     f"存在双线圈风险")

    # 停止/急停检查：必须有常闭 I 点串在每个线圈回路
    stop_like = set()
    for title, lines in nets:
        for o in [re.split(r"\s+", x) for x in lines]:
            if o[0] == "AN" and re.match(r"^I\d+\.\d+$", o[1] if len(o) > 1 else ""):
                stop_like.add(o[1])
    if not stop_like:
        r.add("FAIL", "AWL-010", "未发现任何常闭输入（AN I…）串在线圈回路，"
                                 "缺少停止/急停或互锁，属于安全问题")
    else:
        r.add("INFO", "AWL-011", f"检测到常闭输入 {sorted(stop_like)}，请确认其物理触点确为常闭")

    # 星三角死区：识别 TON 数量与串联关系
    tons = [m.group(1) for m in re.finditer(r"(?im)^\s*TON\s+(T\d+)", text)]
    if len(tons) >= 2:
        r.add("INFO", "AWL-020", f"检测到定时器 {tons}，星三角应包含星形定时 + 死区定时（100 ms）")
    elif len(tons) == 1:
        r.add("WARN", "AWL-021", "只有 1 个定时器，星三角可能缺 100 ms 切换死区；"
                                 "若用硬件机械互锁替代请在交付说明里注明")

    # 正反转互锁：同一网络内的 =Qx 应与同网络的 AN Qy 成对出现
    paired = False
    for title, lines in nets:
        ops = [re.split(r"\s+", x) for x in lines]
        eqs = {o[1].upper() for o in ops if o[0] == "=" and len(o) > 1}
        ans = {o[1].upper() for o in ops if o[0] == "AN" and len(o) > 1}
        for q in eqs:
            others = eqs - {q}
            if any(o in ans for o in outputs if o != q and o.upper() in ans):
                paired = True
    # 简化：只要存在 AN Q 引用另一路输出即认为互锁存在
    if not paired:
        an_q = set(re.findall(r"(?im)^\s*AN\s+(Q\d+\.\d+)\b", text))
        if an_q and any(q in an_q for q in outputs):
            paired = True
    if not paired:
        r.add("WARN", "AWL-030", "未检测到 Q 之间的互串常闭，若为正反转回路必须加电气互锁")


def review_scl(text: str, r: Review) -> None:
    if 'NOT "SB0"' not in text and "SB0" not in text:
        r.add("FAIL", "SCL-010", "未发现停止变量（SB0）参与任何线圈赋值，缺少停止/急停")
    if ".TON(" not in text and "star" in text.lower():
        r.add("WARN", "SCL-020", "文本含 star 但未用 .TON( 定时器，星三角实现可能不完整")
    if 'T#100ms' not in text and 'T#0.1s' not in text:
        if ".TON(" in text:
            r.add("WARN", "SCL-021", "未见 T#100ms 死区定时，星三角切换需加 100 ms 死区")
    r.add("INFO", "SCL-099", "SCL 使用符号名；请在 TIA 中确认变量表与硬件组态地址一致")


def review_io(text: str, r: Review) -> None:
    lines = [x for x in text.splitlines() if x.strip()]
    if not lines:
        r.add("FAIL", "IO-001", "I/O 表为空")
        return
    header = lines[0].lower()
    if "地址" not in lines[0] and "address" not in header:
        r.add("WARN", "IO-002", "首行未含'地址'列，建议补齐：地址/符号/功能/触点/备注")
    seen = {}
    for ln in lines[1:]:
        cells = [c.strip() for c in re.split(r"[,，]", ln)]
        if not cells or not re.match(r"^[IQ]\d+\.\d+$", cells[0]):
            continue
        seen.setdefault(cells[0], []).append(ln)
    for addr, rows in seen.items():
        if len(rows) > 1:
            r.add("FAIL", "IO-003", f"地址 {addr} 重复分配 {len(rows)} 次")
    has_stop = any("停止" in ln or "急停" in ln for ln in lines)
    if not has_stop:
        r.add("FAIL", "IO-010", "I/O 表中没有停止/急停点，必须补充")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="电气回路 / PLC 程序静态安全审查")
    ap.add_argument("path", help="AWL / SCL / CSV 文件或包含它们的目录")
    a = ap.parse_args(argv)

    r = Review()
    p = Path(a.path)
    files = [p] if p.is_file() else sorted(p.glob("*"))
    for f in files:
        if f.suffix.lower() not in (".awl", ".scl", ".csv", ".txt"):
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = f.read_text(encoding="gbk", errors="replace")
        print(f"=== 审查 {f.name} ===")
        if f.suffix.lower() == ".awl":
            review_awl(text, r)
        elif f.suffix.lower() == ".scl":
            review_scl(text, r)
        elif f.suffix.lower() == ".csv":
            if f.name == "io.csv":
                review_io(text, r)
            else:
                print("  （非 I/O 表，跳过规则审查）")
        else:
            if "ORGANIZATION_BLOCK" in text:
                review_awl(text, r)
            else:
                review_scl(text, r)
    return r.summary()


if __name__ == "__main__":
    sys.exit(main())
