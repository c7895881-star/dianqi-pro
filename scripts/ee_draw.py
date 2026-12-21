#!/usr/bin/env python3
"""电气原理图绘制（dianqi-pro）—— GB/T 4728 符号画法，不是方块套文字。

单位 px，主回路 A3 横 1600×1100；控制回路按梯级数自动加高。
符号：断路器极（固定触头+斜动触头+脱扣杆+灭弧室）、接触器触点（触头桥）、
热继发热元件（方框+折线）、电机（6 端子）、按钮、线圈、端子、线号、图框、标题栏、图例。
"""
from __future__ import annotations

import datetime as _dt

W, H = 1600, 1100
LW = 1.6
LW_THIN = 1.0
TITLE_H, TITLE_W = 96, 500


def _s(v) -> str:
    return f"{float(v):.1f}".rstrip("0").rstrip(".")


def _join(items) -> str:
    flat = []
    for it in items:
        flat.extend(it) if isinstance(it, (list, tuple)) else flat.append(it)
    return "\n".join(flat)


def line(x1, y1, x2, y2, w=LW, dash=None, color="#000"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{_s(x1)}" y1="{_s(y1)}" x2="{_s(x2)}" y2="{_s(y2)}" '
            f'stroke="{color}" stroke-width="{w}"{d}/>')


def poly(pts, w=LW, close=False, fill="none"):
    p = " ".join(f"{_s(x)},{_s(y)}" for x, y in pts)
    tg = "polygon" if close else "polyline"
    return (f'<{tg} points="{p}" fill="{fill}" stroke="#000" '
            f'stroke-width="{w}" stroke-linejoin="round"/>')


def rect(x, y, w_, h_, sw=LW, fill="none"):
    return (f'<rect x="{_s(x)}" y="{_s(y)}" width="{_s(w_)}" height="{_s(h_)}" '
            f'fill="{fill}" stroke="#000" stroke-width="{sw}"/>')


def circle(cx, cy, r, sw=LW, fill="none"):
    return (f'<circle cx="{_s(cx)}" cy="{_s(cy)}" r="{_s(r)}" fill="{fill}" '
            f'stroke="#000" stroke-width="{sw}"/>')


def dot(x, y, r=2.8):
    return f'<circle cx="{_s(x)}" cy="{_s(y)}" r="{r}" fill="#000"/>'


def txt(x, y, s, size=13, anchor="middle", weight="normal", color="#000"):
    return (f'<text x="{_s(x)}" y="{_s(y)}" font-size="{size}" text-anchor="{anchor}" '
            f'font-family="SimSun, Songti SC, serif" font-weight="{weight}" '
            f'fill="{color}">{s}</text>')


def tag(x, y, s, size=11, anchor="middle", color="#111"):
    """带白底的标注，压线也不糊。"""
    w_ = size * 0.62 * len(s) if s.isascii() else size * 1.02 * len(s)
    bx = x - w_ / 2 if anchor == "middle" else (x - w_ if anchor == "end" else x)
    return (f'<rect x="{_s(bx - 2)}" y="{_s(y - size)}" width="{_s(w_ + 4)}" '
            f'height="{_s(size + 5)}" fill="#fff" stroke="none"/>'
            + txt(x, y, s, size, anchor, color=color))


# ---------------------------------------------------------------- 基础符号

def pole_breaker(x, y, h=62):
    """断路器一极：连续引线 + 断口 + 斜动触头 + 静触头横杆 + 脱扣杆 + 灭弧室弧。"""
    y1 = y + h * 0.30
    y2 = y1 + 17
    out = [line(x, y, x, y1),
           line(x - 5, y2, x + 5, y2, w=1.3),
           line(x, y2, x, y + h),
           line(x, y1, x + 13, y2 - 1),
           line(x + 9, y1 + 10, x + 16, y1 + 4, w=LW_THIN),
           f'<path d="M {_s(x + 4)} {_s(y1 - 4)} a 6 6 0 0 1 10 -3" fill="none" '
           f'stroke="#000" stroke-width="{LW_THIN}"/>']
    return out


def pole_contact(x, y, h=56, nc=False, up=False):
    """接触器触点：连续引线 + 断口 + 斜动触头 + 触头桥小方块。"""
    s = -1 if up else 1
    y1 = y + s * h * 0.34
    y2 = y1 + s * 15
    out = [line(x, y, x, y1),
           line(x - 4, y2, x + 4, y2, w=1.3),
           line(x, y2, x, y + s * h),
           line(x, y1, x + 13, y2 - s * 2),
           line(x + 10, y2 - s * 5, x + 19, y2 - s * 5, w=1.4)]
    if nc:
        out.append(line(x + 1, y2, x + 12, y2, w=1.3))
        out.append(line(x + 12, y2 - 4, x + 12, y2 + 4, w=1.1))
    return out


def pole_heater(x, y, h=66):
    bw, bh = 15, 32
    top = y + h * 0.24
    zz = [(x, top + 3)]
    for i in range(6):
        zz.append((x + (5 if i % 2 == 0 else -5), top + 6 + i * 4.2))
    zz.append((x, top + bh - 3))
    return [line(x, y, x, top), rect(x - bw / 2, top, bw, bh, sw=1.2),
            poly(zz, w=1.1), line(x, top + bh, x, y + h)]


def motor(cx, cy, r=38, label="M", sub="3~"):
    return [circle(cx, cy, r), txt(cx, cy - 4, label, 18, weight="bold"),
            txt(cx, cy + 14, sub, 11)]



def coil(x, y, w_=56, h_=30, name="", addr=""):
    out = [rect(x, y, w_, h_, sw=1.4), line(x, y + h_, x + w_, y, w=0.8)]
    if name:
        out.append(txt(x + w_ / 2, y - 8, name, 12))
    if addr:
        out.append(txt(x + w_ / 2, y + h_ + 16, addr, 10, color="#444"))
    return out


def terminal(x, y, label="", side="left"):
    out = [circle(x, y, 3.2, sw=1.2)]
    if label:
        dx = -10 if side == "left" else 10
        out.append(txt(x + dx, y + 4, label, 10,
                       anchor="end" if side == "left" else "start", color="#222"))
    return out


def contact_h(x1: float, y: float, length: float = 64, nc: bool = False) -> list:
    """水平放置的触点（自锁并联支路用）。"""
    x2 = x1 + length * 0.34
    out = [line(x1, y, x2, y),
           line(x2, y, x2 + 16, y - 12),
           line(x2 + 12, y - 16, x2 + 21, y - 16, w=1.3),
           line(x2 + 16, y, x1 + length, y)]
    if nc:
        out.append(line(x2, y, x2 + 16, y, w=1.0))
    return out


def pushbutton(x, y, nc=False, label="", addr=""):
    out = pole_contact(x, y, 56, nc=nc, up=True)
    out += [line(x + 6, y - 24, x + 6, y - 36, w=1.1),
            line(x - 2, y - 36, x + 16, y - 36, w=1.2)]
    if label:
        out.append(txt(x + 26, y - 46, label, 11, anchor="start"))
    if addr:
        out.append(txt(x + 26, y - 32, addr, 10, anchor="start", color="#444"))
    return out


# ---------------------------------------------------------------- 图框

def frame(title, rows, no="01", total=None):
    out = [rect(14, 14, W - 28, H - 28, sw=2.0),
           rect(24, 24, W - 48, H - 48, sw=0.9),
           txt(W / 2, 64, title, 22, weight="bold")]
    x0, y0 = W - 24 - TITLE_W, H - 24 - TITLE_H
    out += [rect(x0, y0, TITLE_W, TITLE_H, sw=1.6),
            line(x0, y0 + 32, x0 + TITLE_W, y0 + 32, w=0.9),
            line(x0, y0 + 64, x0 + TITLE_W, y0 + 64, w=0.9),
            line(x0 + 320, y0, x0 + 320, y0 + TITLE_H, w=0.9),
            txt(x0 + 160, y0 + 22, "电气原理图", 14, weight="bold"),
            txt(x0 + 160, y0 + 54, title.split("—")[-1].strip() or title, 12),
            txt(x0 + 160, y0 + 86, f"图号 {no}", 11),
            txt(x0 + 400, y0 + 22, "设计", 11),
            txt(x0 + 400, y0 + 54, _dt.date.today().isoformat(), 11),
            txt(x0 + 400, y0 + 86, "共 %d 张" % (total or rows + 1), 11)]
    return out


def legend(x, y, w_=310, h_=200):
    out = [rect(x, y, w_, h_, sw=1.0), txt(x + w_ / 2, y + 22, "图例", 12)]
    items = [(x + 40, y + 38, pole_breaker(0, 0, 46), "断路器"),
             (x + 165, y + 38, pole_contact(0, 0, 46), "接触器触点"),
             (x + 40, y + 118, pole_heater(0, 0, 46), "热继发热元件"),
             (x + 165, y + 128, motor(0, 0, 18), "电动机")]
    for ox, oy, sym, name in items:
        out.append('<g transform="translate(%s,%s)">' % (_s(ox), _s(oy)) + "".join(sym) + "</g>")
        out.append(txt(ox + 24, oy + 46, name, 10, anchor="start"))
    return out


def table(x, y, w_, rows, heads, col_w=None, rh=26, size=10):
    """简易元件表：表头 + 数据行。"""
    n = len(heads)
    col_w = col_w or [w_ / n] * n
    out = [rect(x, y, w_, rh * (len(rows) + 1), sw=1.2)]
    cx = x
    for i, h in enumerate(heads):
        out.append(txt(cx + col_w[i] / 2, y + 18, h, size + 1, weight="bold"))
        if i:
            out.append(line(cx, y, cx, y + rh * (len(rows) + 1), w=0.9))
        cx += col_w[i]
    out.append(line(x, y + rh, x + w_, y + rh, w=1.2))
    for r, row in enumerate(rows):
        cx = x
        for i, cell in enumerate(row):
            out.append(txt(cx + col_w[i] / 2, y + rh * (r + 1) + 18, str(cell), size))
            cx += col_w[i]
    return out


def notes(lines, x, y):
    return [txt(x, y + i * 19, s, 11, anchor="start") for i, s in enumerate(lines)]


# ---------------------------------------------------------------- 主回路大样

def _ydetail(d, ox, oy):
    """星三角大样：6 端子电机块 + KMY 星点短接 + KMD 三角环。"""
    out = [rect(ox, oy, 470, 430, sw=1.1),
           txt(ox + 235, oy + 26, "星三角（Y-△）主回路大样", 13, weight="bold")]
    lx = [ox + 120, ox + 175, ox + 230]
    lanes = [ox + 330, ox + 358, ox + 386]
    top, bot = oy + 130, oy + 210
    # 进线母排
    out += [line(lx[0] - 12, oy + 92, lx[2] + 12, oy + 92, w=1.8),
            txt(ox + 235, oy + 80, "← 经 QF1 / KM1 / FR1（L1 L2 L3）", 10)]
    for x in lx:
        out += [dot(x, oy + 92), line(x, oy + 92, x, top), terminal(x, top),
                terminal(x, bot), line(x, bot, x, oy + 254)]
        out += pole_contact(x, oy + 254, 44)
    # 电机块
    out += [rect(lx[0], top, lx[2] - lx[0], bot - top, sw=1.3),
            txt(ox + 175, top + 42, "M1", 16, weight="bold"),
            txt(ox + 175, top + 66, "3~11kW", 11),
            txt(lx[0] - 9, top + 4, "U1 V1 W1", 10, anchor="end"),
            txt(lx[0] - 9, bot + 4, "U2 V2 W2", 10, anchor="end")]
    # KMY 星点
    out += [line(lx[0], oy + 298, lx[2], oy + 298, w=1.8),
            dot(lx[0], oy + 298), dot(lx[2], oy + 298),
            tag(ox + 175, oy + 326, "KMY 吸合＝短接 U2V2W2（Q0.1）", 10)]
    # KMD 三角环：U1-W2 / V1-U2 / W1-V2
    pairs = [(lx[0], lx[2]), (lx[1], lx[0]), (lx[2], lx[1])]
    for i, ((xa, xb), ln) in enumerate(zip(pairs, lanes)):
        ry = oy + 214 + i * 12
        out += [line(xa, oy + 92, ln, oy + 92, w=1.1),
                line(ln, oy + 92, ln, oy + 150 + i * 24, w=1.1)]
        out += pole_contact(ln, oy + 150 + i * 24, 40)
        out += [line(ln, oy + 150 + i * 24 + 40, ln, ry, w=1.1),
                line(ln, ry, xb, ry, w=1.1),
                dot(xb, ry)]
    out.append(tag(ox + 358, oy + 134, "KMD（Q0.2）△闭合", 10))
    return out


def main_circuit(d):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
           'viewBox="0 0 %d %d">' % (W, H, W, H),
           '<rect width="%d" height="%d" fill="#fff"/>' % (W, H)]
    out += frame('%s — 主回路' % d["project"], len(d["rows"]), "01",
                 len(d["rows"]) + 1 + (1 if any(r["start"] == "star-delta" for r in d["rows"]) else 0) + 1)

    bus_y = [112, 132, 152]
    for i, y in enumerate(bus_y):
        out.append(line(110, y, 1010, y, w=2.2))
        out.append(txt(98, y + 5, "L%d" % (i + 1), 13, anchor="end"))

    col_w, x_start = 380, 250
    for c, r in enumerate(d["rows"]):
        x0 = x_start + c * col_w
        poles = [x0, x0 + 38, x0 + 76]
        cx = x0 + 38

        for x, y in zip(poles, bus_y):
            out += [line(x, y, x, 196), dot(x, y)]

        out.append(tag(x0 - 16, 210, 'QF%d  D%.0fA' % (r["idx"], r["qf"]), 12, anchor="end"))
        for x in poles:
            out += pole_breaker(x, 196, 64)
        out.append(line(poles[0] + 14, 234, poles[2] + 14, 234, w=0.9, dash="5 3"))

        for x in poles:
            out += [line(x, 260, x, 316)] + pole_contact(x, 316, 56)
        name = r["kms"][0]["tag"] + (" + " + r["kms"][1]["tag"] if r["reverse"] else "")
        out.append(tag(x0 - 16, 330, name, 12, anchor="end"))
        out.append(line(poles[0] + 13, 350, poles[2] + 13, 350, w=0.9, dash="5 3"))

        for x in poles:
            out += [line(x, 374, x, 404)] + pole_heater(x, 404, 66)
        out.append(tag(x0 - 16, 428, 'FR%d  %g~%gA' % (r["idx"], r["fr_lo"], r["fr_hi"]), 11, anchor="end"))

        cy = 566
        for x in poles:
            out.append(line(x, 470, x, cy - 26))
        out += [line(poles[0], cy - 26, cx - 17, cy - 22),
                line(poles[2], cy - 26, cx + 17, cy - 22)]
        out += motor(cx, cy, 38, r["tag"], '3~ %gkW' % r["kw"])
        for x in poles:
            out += terminal(x, cy + 32, side="right")
        for i, s in enumerate(['%.1f A' % r["ie"], '%g mm²×%.0f m' % (r["wire"], r["cable_m"])]):
            out.append(txt(cx + 58, cy - 4 + i * 18, s, 11, anchor="start"))
        tip = "U2 V2 W2 → 右侧大样" if r["start"] == "star-delta" else "直接启动"
        out.append(txt(cx, cy + 92, tip, 10, color="#333"))
        if r["reverse"]:
            out.append(txt(cx, cy + 110, '%s 换相，两相调换' % r["kms"][1]["tag"], 10, color="#333"))

    for r in d["rows"]:
        if r["start"] == "star-delta":
            out.append(tag(1180, 640, 'M%d 星三角主回路接线见第 2 张（大样）' % r["idx"], 12))
            out.append(tag(1180, 668, 'KMY 短接 U2V2W2；KMD 接 U1-W2、V1-U2、W1-V2', 11))
            out.append(tag(1180, 696, '△ 切换死区 ≥100 ms，两只接触器严禁同时吸合', 11))

    rows = []
    for r in d["rows"]:
        rows.append([f'QF{r["idx"]}', "断路器", f'D{r["qf"]:.0f}A / 3P', "1"])
        for k in r["kms"]:
            rows.append([k["tag"], "接触器", '%gA  %s' % (r["km_frame"], k["role"]), "1"])
        rows.append([f'FR{r["idx"]}', "热继电器", f'{r["fr_lo"]:g}~{r["fr_hi"]:g}A', "1"])
        rows.append([r["tag"], "电动机", f'{r["kw"]:g}kW {r["ie"]:.1f}A', "1"])
    out += table(766, 214, 300, rows, ["代号", "名称", "规格/整定", "数量"],
                 col_w=[66, 72, 112, 50], rh=24, size=10)
    out.append(txt(916, 200, "主要元件表", 12, weight="bold"))
    out += legend(70, H - 262)
    out += notes([
        '1. 供电 %.0f V 三相五线；控制回路 %.0f V（见控制图）。' % (d["v"], d["vc"]),
        '2. 主回路顺序：L1L2L3 → QF（短路）→ KM（通断）→ FR（过载）→ 电机；PE 全程贯通。',
        '3. 正反转：另一只接触器调换任意两相；两只不得同时吸合（电气＋机械互锁）。',
        '4. 星三角：KMY 短接 U2V2W2；KMD 接 U1-W2、V1-U2、W1-V2；切换死区 ≥100 ms。',
        '5. 符号按 GB/T 4728；本图为原理/交底图，施工图另补端子号、线号与电缆表（GB/T 6988）。',
    ], 392, H - 260)
    out.append("</svg>")
    return _join(out)


# ---------------------------------------------------------------- 控制回路

def control_circuit(d):
    rungs = [{"elems": [{"k": "pb", "nc": True, "label": "SB0 停止/急停", "addr": d["stop"]}],
              "note": "总停止：常闭串于全部回路之前，断线即停机"}]
    for r in d["rows"]:
        m = r["kms"][0]
        rungs.append({"elems": [
            {"k": "pb", "label": 'SB%d1 正转' % r["idx"], "addr": r["io"]["start"],
             "par": {"label": m["tag"], "addr": m["q"]}},
            {"k": "nc", "label": '%s 互锁' % r["kms"][1]["tag"] if r["reverse"] else "",
             "addr": r["kms"][1]["q"] if r["reverse"] else ""},
            {"k": "nc", "label": 'FR%d 95-96' % r["idx"], "addr": ""},
            {"k": "coil", "label": m["tag"], "addr": m["q"]}],
            "note": '%s 正转：自锁＋互锁＋过载' % r["tag"]})
        if r["reverse"]:
            bk = r["kms"][1]
            rungs.append({"elems": [
                {"k": "pb", "label": 'SB%d2 反转' % r["idx"], "addr": r["io"]["reverse"],
                 "par": {"label": bk["tag"], "addr": bk["q"]}},
                {"k": "nc", "label": '%s 互锁' % m["tag"], "addr": m["q"]},
                {"k": "nc", "label": 'FR%d 95-96' % r["idx"], "addr": ""},
                {"k": "coil", "label": bk["tag"], "addr": bk["q"]}],
                "note": '%s 反转：自锁＋互锁＋过载' % r["tag"]})
        if r["start"] == "star-delta":
            y_q = [k for k in r["kms"] if k["role"] == "星"][0]
            d_q = [k for k in r["kms"] if k["role"] == "角"][0]
            rungs.append({"elems": [
                {"k": "no", "label": m["tag"], "addr": m["q"]},
                {"k": "nc", "label": "T37 3 s", "addr": ""},
                {"k": "coil", "label": y_q["tag"], "addr": y_q["q"]}],
                "note": '%s 星接：主接触器吸合即星接，3 s 后断开' % r["tag"]})
            rungs.append({"elems": [
                {"k": "no", "label": m["tag"], "addr": m["q"]},
                {"k": "no", "label": "T37", "addr": ""},
                {"k": "no", "label": "T38 0.1 s", "addr": ""},
                {"k": "coil", "label": d_q["tag"], "addr": d_q["q"]}],
                "note": '%s 角接：星接断开 100 ms 后吸合（T38 死区）' % r["tag"]})

    pitch = 180
    Wc = 1500
    Hc = 180 + len(rungs) * pitch + 110
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
           % (Wc, Hc, Wc, Hc),
           '<rect width="100%" height="100%" fill="#fff"/>',
           rect(14, 14, Wc - 28, Hc - 28, sw=2.0),
           rect(24, 24, Wc - 48, Hc - 48, sw=0.9),
           txt(Wc / 2, 64, '%s — 控制回路（%.0f V）' % (d["project"], d["vc"]), 22, weight="bold")]

    rail_l, rail_r = 110, Wc - 120
    out += [line(rail_l, 96, rail_l, Hc - 96, w=2.2),
            line(rail_r, 96, rail_r, Hc - 96, w=2.2),
            txt(rail_l, 88, "L1", 13), txt(rail_r, 88, "N", 13)]

    y = 210
    for idx, rg in enumerate(rungs, 1):
        out += [line(rail_l, y, rail_r, y, w=1.4), dot(rail_l, y, 3.2),
                txt(rail_l + 12, y - 8, str(idx), 10, anchor="start", color="#666")]
        x = rail_l + 150
        for el in rg["elems"]:
            if el["k"] == "coil":
                x += 16
                out += coil(x, y - 30, 56, 30, el["label"], el["addr"])
                out.append(line(x + 56, y, rail_r, y))
                x = rail_r
                continue
            if el["k"] == "pb":
                out += pushbutton(x, y, nc=el.get("nc", False))
            else:
                out += pole_contact(x, y, 56, nc=(el["k"] == "nc"), up=True)
            if el["label"]:
                out.append(txt(x - 18, y - 40, el["label"], 11, anchor="end"))
            if el.get("addr"):
                out.append(txt(x - 18, y - 26, el["addr"], 10, anchor="end", color="#444"))
            par = el.get("par")
            if par:
                py = y - 96
                out += [line(x - 4, y, x - 4, py, w=1.1),
                        line(x + 58, y, x + 58, py, w=1.1),
                        dot(x - 4, y, 2.6), dot(x + 58, y, 2.6)]
                out += contact_h(x - 4, py, 62)
                out.append(txt(x + 78, py - 4, '%s 自锁' % par["label"], 10, anchor="start"))
                if par.get("addr"):
                    out.append(txt(x + 78, py + 12, par["addr"], 9, anchor="start", color="#444"))
            x += 186
        out.append(txt(rail_r - 16, y + 40, rg["note"], 10, anchor="end", color="#555"))
        y += pitch

    out += notes([
        '1. 控制电源：L1 相 + N，经 2 A 微断；线圈电压与电源一致（220 V）。',
        '2. 停止/急停常闭串入总回路；热继 95-96 常闭串入每个线圈回路。',
        '3. 正反转互串对方常闭实现电气互锁，接触器另加机械互锁。',
        '4. 星三角 KMY/KMD 互串常闭，切换死区 100 ms（T38）；严禁同时吸合。',
    ], 150, Hc - 100)
    out.append("</svg>")
    return _join(out)


# ---------------------------------------------------------------- 星三角大样页

def star_delta_sheet(d, r, no="02"):
    """整页星三角主回路：QF→KM1→FR1→六端子电机 + KMY 星点 + KMD 三角环。"""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
           % (W, H, W, H), '<rect width="%d" height="%d" fill="#fff"/>' % (W, H)]
    total = len(d["rows"]) + 1 + sum(1 for x in d["rows"] if x["start"] == "star-delta")
    out += frame('%s — %s 星三角（Y-△）主回路大样' % (d["project"], r["tag"]),
                 total - 1, no, total)

    bus_y = [150, 170, 190]
    for i, y in enumerate(bus_y):
        out.append(line(150, y, 640, y, w=2.2))
        out.append(txt(138, y + 5, "L%d" % (i + 1), 13, anchor="end"))

    poles = [250, 300, 350]
    cx = 300
    for x, y in zip(poles, bus_y):
        out += [line(x, y, x, 240), dot(x, y)]

    out.append(tag(215, 232, 'QF%d  D%.0fA' % (r["idx"], r["qf"]), 12, anchor="end"))
    for x in poles:
        out += pole_breaker(x, 240, 64)
    out.append(line(poles[0] + 14, 278, poles[2] + 14, 278, w=0.9, dash="5 3"))

    out.append(tag(215, 372, r["kms"][0]["tag"], 12, anchor="end"))
    for x in poles:
        out += [line(x, 304, x, 360)] + pole_contact(x, 360, 56)
    out.append(line(poles[0] + 13, 394, poles[2] + 13, 394, w=0.9, dash="5 3"))

    out.append(tag(215, 466, 'FR%d  %g~%gA' % (r["idx"], r["fr_lo"], r["fr_hi"]), 11, anchor="end"))
    for x in poles:
        out += [line(x, 418, x, 448)] + pole_heater(x, 448, 66)

    top, bot = 590, 700
    for x in poles:
        out += [line(x, 514, x, top), terminal(x, top), terminal(x, bot)]
    out += [rect(poles[0], top, poles[2] - poles[0], bot - top, sw=1.3),
            txt(cx, top + 46, r["tag"], 18, weight="bold"),
            txt(cx, top + 72, '3~ %gkW  %.1fA' % (r["kw"], r["ie"]), 12),
            txt(poles[0] - 10, top + 4, "U1 V1 W1", 11, anchor="end"),
            txt(poles[0] - 10, bot + 4, "U2 V2 W2", 11, anchor="end")]

    for x in poles:
        out += [line(x, bot, x, 760)] + pole_contact(x, 760, 48)
    out += [line(poles[0], 820, poles[2], 820, w=2.0),
            dot(poles[0], 820), dot(poles[2], 820),
            tag(cx, 852, 'KMY（%s）吸合：U2V2W2 短接成星点' % r["kms"][1]["q"], 12)]

    lanes = [700, 745, 790]
    taps = [545, 562, 579]
    pairs = [(poles[0], poles[2]), (poles[1], poles[0]), (poles[2], poles[1])]
    labels = ["U1→W2", "V1→U2", "W1→V2"]
    for i, ((xa, xb), ln) in enumerate(zip(pairs, lanes)):
        yt, yc = taps[i], 604 + i * 22
        ry = 714 + i * 14
        out += [line(xa, yt, ln, yt, w=1.3), line(ln, yt, ln, yc, w=1.3)]
        out += pole_contact(ln, yc, 40)
        out += [line(ln, yc + 40, ln, ry, w=1.3),
                line(ln, ry, xb, ry, w=1.3),
                dot(xb, ry), dot(xa, yt),
                txt(ln + 8, yt - 4, labels[i], 10, anchor="start")]
    out.append(tag(745, 528, 'KMD（%s）' % r["kms"][2]["q"], 12))

    out += legend(1120, 200)
    out += notes([
        '1. 启动：KMY + KM1 吸合 → 绕组星接，启动电流降为直接启动的 1/3。',
        '2. 切换：T37 到 3 s 断 KMY，T38 再延时 100 ms 才吸 KMD，防止相间短路。',
        '3. 运行：KMD + KM1 吸合 → 绕组三角接，全压运行。',
        '4. 硬条件：电机 6 端子可拆、额定 380 V 且为 △ 接法、负载轻载或空载启动。',
        '5. KMY 与 KMD 必须电气互锁 + 机械互锁，严禁同时吸合。',
        '6. 本页为大样/接线图，符号按 GB/T 4728；施工另补端子号与线号。',
    ], 110, 900)
    out.append("</svg>")
    return _join(out)
