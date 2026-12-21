#!/usr/bin/env python3
"""按需求生成电气交付包（dianqi-pro）

输入：一份需求 JSON（见 templates/electric-req.json）
输出：一个交付目录，含
    README.md            交付说明（需求→方案→计算→I/O→BOM→程序→审查）
    bom.csv              元件清单
    io.csv               I/O 分配表（S7-200 地址）
    schematic-main.svg   主回路原理图
    schematic-control.svg 控制回路原理图
    program.awl          S7-200 STL 程序（可直接在 Micro/WIN 导入）
    calc.md              计算书

用法：
    python3 gen_project.py req.json -o out_dir
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ee_calc as ee  # noqa: E402
import ee_draw  # noqa: E402

# 标准断路器壳架（C 特性，电机保护取 D 或电机保护型）
QF_RATINGS = [6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250]
FR_RANGE = [  # 热继常用整定范围（A），典型 LRD 系列档位
    (0.4, 0.63), (0.63, 1), (1, 1.6), (1.6, 2.5), (2.5, 4), (4, 6),
    (5.5, 8), (7, 10), (9, 13), (12, 18), (16, 24), (23, 32),
    (30, 40), (37, 50), (48, 65), (55, 70), (63, 80), (80, 93),
]

START_CN = {"dol": "直接启动", "dol-rev": "直接启动 + 正反转",
            "star-delta": "星三角启动", "star-delta-rev": "星三角 + 正反转"}

KM_SET = {
    "dol": [("KM1", "主")],
    "dol-rev": [("KM1F", "正转"), ("KM1R", "反转")],
    "star-delta": [("KM1", "主"), ("KMY", "星"), ("KMD", "角")],
    "star-delta-rev": [("KM1F", "正转主"), ("KM1R", "反转主"), ("KMY", "星"), ("KMD", "角")],
}


def pick_qf(ie: float) -> tuple[float, float, float]:
    """断路器壳架：取落在 1.5～2.5 Ie 区间内的最小标准值（不低于下限）。"""
    lo, hi = ie * 1.5, ie * 2.5
    pick = next((r for r in QF_RATINGS if r >= lo), QF_RATINGS[-1])
    return pick, lo, hi


def pick_fr(ie: float) -> tuple[float, float]:
    """热继档位：优先覆盖 1.0～1.15 Ie；做不到时取上限能覆盖的最小档。"""
    lo, hi = ie * 1.0, ie * 1.15
    for a, b in FR_RANGE:
        if a <= lo and b >= hi:
            return a, b
    for a, b in FR_RANGE:      # 低端略欠覆盖，整定值仍落在档内
        if b >= hi:
            return a, b
    return FR_RANGE[-1]


def design(req: dict) -> dict:
    supply = req.get("supply", {})
    tkva = supply.get("transformer_kva")
    uk = float(supply.get("uk", 0.06))
    v = float(supply.get("voltage", 380))
    vc = float(supply.get("control_voltage", 220))
    motors = req.get("motors", [])
    if not motors:
        raise SystemExit("需求里 motors 为空")

    ii, qq = 1, 0  # I0.0 留给停止/急停
    rows = []
    for idx, m in enumerate(motors, 1):
        start = m.get("start", "dol")
        rev = bool(m.get("reverse", False))
        key = start + ("-rev" if rev and "rev" not in start else "")
        if key not in KM_SET:
            raise SystemExit(f"不支持的启动方式：{start}（rev={rev}）")

        ie = m.get("ie") or ee.motor_current(float(m["kw"]), v,
                                             float(m.get("pf", 0.85)),
                                             float(m.get("eff", 0.88)))["result"]
        km_frame = ee.contactor_pick(ie, bool(m.get("heavy", False)))["result"]
        qf, qf_lo, qf_hi = pick_qf(ie)
        fr_lo, fr_hi = pick_fr(ie)
        wire = ee.wire_pick(ie)["result"]
        cable_m = float(m.get("cable_m", 30))
        vd = ee.voltage_drop(ie, cable_m, wire, v)
        # 压降超 5 % 时按标准截面逐级加大（动力回路限值）
        for mm2, _amp in ee.WIRE_TABLE:
            if mm2 <= wire:
                continue
            if vd["result"] / v * 100 <= 5.0:
                break
            wire = mm2
            vd = ee.voltage_drop(ie, cable_m, wire, v)
        vd_ok = vd["result"] / v * 100 <= 5.0

        # I/O 分配
        io = {"start": f"I{ii // 8}.{ii % 8}"}
        ii += 1
        if rev:
            io["reverse"] = f"I{ii // 8}.{ii % 8}"
            ii += 1
        kms = []
        for tag, role in KM_SET[key]:
            kms.append({"tag": tag, "role": role,
                        "q": f"Q{qq // 8}.{qq % 8}"})
            qq += 1
        if m.get("lamp", False):
            io["lamp"] = f"Q{qq // 8}.{qq % 8}"
            qq += 1

        sd = None
        if tkva:
            sd = ee.startup_drop(float(tkva), float(m["kw"]), uk)
        rows.append({
            "idx": idx, "tag": m.get("tag", f"M{idx}"), "kw": float(m["kw"]),
            "start": start, "reverse": rev, "key": key, "ie": ie,
            "km_frame": km_frame, "qf": qf, "qf_lo": qf_lo, "qf_hi": qf_hi,
            "fr_lo": fr_lo, "fr_hi": fr_hi,
            "wire": wire, "cable_m": cable_m, "vd": vd, "vd_ok": vd_ok,
            "io": io, "kms": kms, "startup_drop": sd, "transformer_kva": tkva,
            "note": m.get("note", ""), "heavy": bool(m.get("heavy", False)),
        })

    stop_addr = "I0.0"  # 停止/急停（常闭）固定占 I0.0，电机从 I0.1 起
    return {"v": v, "vc": vc, "rows": rows, "stop": stop_addr,
            "project": req.get("project", "电气控制"), "req": req}


def awl(d: dict) -> str:
    L = ["ORGANIZATION_BLOCK 主程序:OB1", "TITLE=自动生成：见交付说明", "BEGIN"]
    n = 1
    tno = 37
    for r in d["rows"]:
        L.append(f"Network {n} // {r['tag']} 启动自锁 + 停止")
        n += 1
        L += [f"LD     {r['io']['start']}", f"O      {r['kms'][0]['q']}"]
        if r["reverse"]:
            L.append(f"AN     {r['io']['reverse']}")
        L += [f"AN     {d['stop']}", f"=      {r['kms'][0]['q']}", ""]

        if r["reverse"]:
            L.append(f"Network {n} // {r['tag']} 反转自锁 + 互锁")
            n += 1
            L += [f"LD     {r['io']['reverse']}", f"O      {r['kms'][1]['q']}",
                  f"AN     {r['io']['start']}", f"AN     {d['stop']}",
                  f"=      {r['kms'][1]['q']}", ""]

        if r["start"] == "star-delta":
            main_q = r["kms"][0]["q"]
            y_q = [k["q"] for k in r["kms"] if k["role"] == "星"][0]
            d_q = [k["q"] for k in r["kms"] if k["role"] == "角"][0]
            main_all = main_q if not r["reverse"] else f"{r['kms'][0]['q']}\nO      {r['kms'][1]['q']}"
            L.append(f"Network {n} // {r['tag']} 星形 3 s")
            n += 1
            lines = [f"LD     {r['kms'][0]['q']}"]
            if r["reverse"]:
                lines.append(f"O      {r['kms'][1]['q']}")
            lines += [f"TON    T{tno}, 30", f"AN     T{tno}", f"=      {y_q}", ""]
            L += lines

            L.append(f"Network {n} // {r['tag']} 切换死区 100 ms")
            n += 1
            lines = [f"LD     {r['kms'][0]['q']}"]
            if r["reverse"]:
                lines.append(f"O      {r['kms'][1]['q']}")
            lines += [f"A      T{tno}", f"TON    T{tno + 1}, 1", ""]
            L += lines

            L.append(f"Network {n} // {r['tag']} 三角形")
            n += 1
            lines = [f"LD     {r['kms'][0]['q']}"]
            if r["reverse"]:
                lines.append(f"O      {r['kms'][1]['q']}")
            lines += [f"A      T{tno + 1}", f"AN     {y_q}", f"=      {d_q}", ""]
            L += lines

            tno += 2
        if r["io"].get("lamp"):
            L.append(f"Network {n} // {r['tag']} 运行指示")
            n += 1
            L += [f"LD     {r['kms'][0]['q']}", f"=      {r['io']['lamp']}", ""]

    L.append("END_ORGANIZATION_BLOCK")
    return "\n".join(L) + "\n"


# 画图已移交 ee_draw.py（GB/T 4728 符号、A3 图框、整页星三角大样）
from ee_draw import main_circuit as svg_main, control_circuit as svg_control  # noqa: E402,F401

def scl(d: dict) -> str:
    """生成 S7-1200/1500（TIA Portal）SCL 程序，定时器用 IEC 实例。"""
    L = [f"// {d['project']} —— S7-1200 / 1500 SCL（TIA Portal 新建 SCL 块粘贴即可）",
         "// 变量见 tags.csv；定时器实例在块接口 Static 中声明为 TON_TIME",
         ""]
    tid = 0
    for r in d["rows"]:
        km_main = r["kms"][0]["tag"]
        L.append(f'// {r["tag"]} 主接触器：启动自锁 + 停止（常闭）')
        if r["reverse"]:
            rev = r["kms"][1]["tag"]
            L.append(f'"{km_main}" := ("SB{r["idx"]}1" OR "{km_main}") AND NOT "SB{r["idx"]}2" '
                     f'AND NOT "SB0";')
        else:
            L.append(f'"{km_main}" := ("SB{r["idx"]}1" OR "{km_main}") AND NOT "SB0";')
        L.append("")

        if r["reverse"]:
            L.append(f'// {r["tag"]} 反转：自锁 + 互锁')
            L.append(f'"{rev}" := ("SB{r["idx"]}2" OR "{rev}") AND NOT "SB{r["idx"]}1" '
                     f'AND NOT "SB0";')
            L.append("")

        if r["start"] == "star-delta":
            y_q = [k for k in r["kms"] if k["role"] == "星"][0]["tag"]
            d_q = [k for k in r["kms"] if k["role"] == "角"][0]["tag"]
            main_expr = f'"{km_main}"' + (f' OR "{rev}"' if r["reverse"] else "")
            L.append(f'// {r["tag"]} 星形 3 s')
            L.append(f'"T_Star{r["idx"]}".TON(IN := {main_expr}, PT := T#3s);')
            L.append(f'"{y_q}" := {main_expr} AND NOT "T_Star{r["idx"]}".Q;')
            L.append("")
            L.append(f'// {r["tag"]} 切换死区 100 ms')
            L.append(f'"T_Dead{r["idx"]}".TON(IN := {main_expr} AND "T_Star{r["idx"]}".Q, '
                     f'PT := T#100ms);')
            L.append(f'"{d_q}" := {main_expr} AND "T_Dead{r["idx"]}".Q AND NOT "{y_q}";')
            L.append("")
        tid += 2

    L.append("// 说明：S7-1200 的 Q 输出点由硬件组态决定；本程序用符号名，"
             "变量表地址仅供参考。")
    return "\n".join(L) + "\n"




def tags(d: dict) -> list[list]:
    """PLC 变量表：名称 / 数据类型 / 地址(按 S7-200 映射，1200 可自行改) / 注释。"""
    rows = [["SB0", "Bool", d["stop"], "停止/急停（常闭）"]]
    for r in d["rows"]:
        rows.append([f'SB{r["idx"]}1', "Bool", r["io"]["start"], f'{r["tag"]} 启动'])
        if r["reverse"]:
            rows.append([f'SB{r["idx"]}2', "Bool", r["io"]["reverse"], f'{r["tag"]} 反转'])
        for k in r["kms"]:
            rows.append([k["tag"], "Bool", k["q"], f'{r["tag"]} {k["role"]}'])
        if r["start"] == "star-delta":
            rows.append([f'T_Star{r["idx"]}', "TON_TIME", "-", f'{r["tag"]} 星形 3 s 定时器实例'])
            rows.append([f'T_Dead{r["idx"]}', "TON_TIME", "-", f'{r["tag"]} 死区 100 ms 定时器实例'])
    return rows




def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def bom_rows(d: dict) -> list[list]:
    rows = []
    for r in d["rows"]:
        rows.append([f"QF{r['idx']}", "电动机保护断路器",
                     f"3P D{ r['qf']:.0f}A / Icu≥安装点Ik", 1, "电机保护/短路保护"])
        for k in r["kms"]:
            rows.append([f"{k['tag']}", "交流接触器",
                         f"AC-3 {r['km_frame']:.0f}A / 线圈 {d['vc']:.0f}V / 辅助触点≥2NO+1NC",
                         1, f"{r['tag']} {k['role']}"])
        rows.append([f"FR{r['idx']}", "热继电器",
                     f"整定 {r['fr_lo']:g}~{r['fr_hi']:g}A", 1, "过载保护"])
    rows.append(["SB0", "停止/急停按钮", "常闭 1NC", 1, "全停"])
    for r in d["rows"]:
        rows.append([f"SB{r['idx']}1", "启动按钮", "常开 1NO（绿）", 1, f"{r['tag']} 启动"])
        if r["reverse"]:
            rows.append([f"SB{r['idx']}2", "反转按钮", "常开 1NO（黄）", 1, f"{r['tag']} 反转"])
    rows.append(["HL0", "电源指示灯", f"{d['vc']:.0f}V", 1, "送电指示"])
    return rows


def calc_md(d: dict) -> str:
    L = [f"# {d['project']} 计算书", "",
         f"供电 {d['v']:.0f} V 三相，控制电压 {d['vc']:.0f} V。所有数值由 `ee_calc.py` 计算，可复算。", ""]
    for r in d["rows"]:
        L += [f"## {r['tag']}（{r['kw']} kW，{START_CN[r['key']]}）", "",
              f"- 额定电流 Ie = **{r['ie']:.2f} A**",
              f"- 接触器 AC-3 档位：**{r['km_frame']:.0f} A**"
              f"{'（已按频繁操作 1.15 放大）' if r['heavy'] else ''}",
              f"- 断路器：整定区 {r['qf_lo']:.1f}～{r['qf_hi']:.1f} A → 取 **{r['qf']:.0f} A** 壳架",
              f"- 热继整定：**{r['fr_lo']:.1f}～{r['fr_hi']:.1f} A**",
              f"- 导线：**{r['wire']} mm²** 铜芯（穿管 3 根 30 ℃ 基准）",
              f"- 压降（{r['cable_m']:.0f} m，{r['wire']:g} mm²）：**{r['vd']['result']:.2f} V"
              f" / {r['vd']['result'] / d['v'] * 100:.2f} %**"
              f"{'（合格，动力 ≤5 %）' if r['vd_ok'] else '（超 5 %，须加大截面或缩短线路）'}",
              ""]
    if d["rows"][0].get("transformer_kva"):
        L += ["## 启动压降校验（变压器 %s kVA，uk=%s）" %
              (d["rows"][0]["transformer_kva"], d["req"].get("supply", {}).get("uk", 0.06)), ""]
        for r in d["rows"]:
            sd = r["startup_drop"]
            if sd:
                L.append(f"- {r['tag']}（{r['kw']} kW，直接启动）：Δu = **{sd['result']:.2f} %**"
                         f" → {sd['verdict']}；采用 {START_CN[r['key']]}"
                         + ("，星三角启动容量约为直接启动的 1/3，Δu 同步下降"
                            if r["start"] == "star-delta" else ""))
        L.append("")

    L += ["## 校核项", "",
          "- 断路器 Icu ≥ 安装点预期短路电流（本计算书未给 Ik，须按变压器容量另算）",
          "- 导线须复核短路热稳定（k²S² ≥ I²t）与管内填充率 ≤ 40 %",
          "- 实际载流量按敷设方式查 GB/T 16895.15 或厂家表，本表为初选基准",
          "- 接地与绝缘：送电前 ≥0.5 MΩ，保护接地按 GB 50169 实测合格", ""]
    return "\n".join(L)


def readme_md(d: dict) -> str:
    L = [f"# {d['project']} — 电气控制交付包", "",
         f"按需求生成：{len(d['rows'])} 台电机，供电 {d['v']:.0f} V，"
         f"控制 {d['vc']:.0f} V，PLC 采用 S7-200 地址体系。", "",
         "## 一、方案要点", ""]
    for r in d["rows"]:
        L.append(f"- **{r['tag']}** {r['kw']} kW，{START_CN[r['key']]}，"
                 f"{r['ie']:.1f} A，接触器 {r['km_frame']:.0f} A×{len(r['kms'])} 只，"
                 f"QF{r['idx']} {r['qf']:.0f} A，FR{r['idx']} {r['fr_lo']:.1f}~{r['fr_hi']:.1f} A，"
                 f"{r['wire']} mm² / {r['cable_m']:.0f} m")
    L += ["", "## 二、文件清单", "",
          "| 文件 | 用途 |", "|---|---|",
          "| `bom.csv` | 元件清单（型号规格、数量、用途） |",
          "| `io.csv` | I/O 分配表（S7-200 地址） |",
          "| `schematic-main.png` | 主回路原理图（手机可直接看） |",
          "| `schematic-control.png` | 控制回路原理图（手机可直接看） |",
          "| `schematic-*.svg` | 矢量原图，需要印刷/放大时用 |",
          "| `program.awl` | S7-200 STL 程序，Micro/WIN「文件→导入」 |",
          "| `program.scl` | S7-1200/1500 SCL 程序，TIA Portal 粘贴即用 |",
          "| `tags.csv` | PLC 变量表（符号名 + 地址） |",
          "| `calc.md` | 计算书（电流、选型、压降） |", "",
          "## 三、I/O 分配", "", "| 地址 | 符号 | 功能 |", "|---|---|---|",
          f"| {d['stop']} | SB0 | 停止/急停（常闭） |"]
    for r in d["rows"]:
        L.append(f"| {r['io']['start']} | SB{r['idx']}1 | {r['tag']} 启动 |")
        if r["reverse"]:
            L.append(f"| {r['io']['reverse']} | SB{r['idx']}2 | {r['tag']} 反转 |")
        for k in r["kms"]:
            L.append(f"| {k['q']} | {k['tag']} | {r['tag']} {k['role']} |")
    L += ["", "## 四、程序说明", "",
          "- 每个回路：启动按钮 + 自身常开自锁 + 对方常开做互锁 + 停止常闭",
          "- 星三角：TON T37（100 ms，PT=30）星形 3 s；T38（PT=1）100 ms 死区后接通角",
          "- AWL 已带 `ORGANIZATION_BLOCK 主程序:OB1 … END_ORGANIZATION_BLOCK` 壳，"
          "Micro/WIN「文件→导入」可直接吃", "",
          "## 五、交付前必做（现场）", "",
          "1. 摇绝缘 ≥0.5 MΩ（相间、相对地），记录环境温度",
          "2. 空载点动：方向、停止、急停逐项确认",
          "3. 带载：三相电流不平衡 ≤5 %，温升正常",
          "4. 星三角切换听声音、看电流冲击，有爆响立即停机查死区与相序",
          "5. 热继/断路器保护动作试验（模拟缺相、过载）",
          "6. 修改任何接线后重新核相序，禁止带电作业", ""]
    return "\n".join(L)


def svg_to_png(svg_path: Path, png_path: Path, scale: float = 2.0) -> bool:
    """把原理图转成 PNG，方便手机端直接查看与转发；失败只告警。"""
    try:
        import cairosvg
        cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), scale=scale)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  警告：{svg_path.name} 转 PNG 失败（{e}）")
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="按需求生成电气交付包")
    ap.add_argument("req", help="需求 JSON 路径")
    ap.add_argument("-o", "--out", default="electric-out", help="输出目录")
    a = ap.parse_args(argv)

    req = json.loads(Path(a.req).read_text(encoding="utf-8"))
    d = design(req)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    (out / "program.awl").write_text(awl(d), encoding="gbk", errors="replace")
    (out / "program.scl").write_text(scl(d), encoding="utf-8")
    write_csv(out / "tags.csv", ["名称", "数据类型", "地址(S7-200映射)", "注释"], tags(d))
    (out / "schematic-main.svg").write_text(ee_draw.main_circuit(d), encoding="utf-8")
    (out / "schematic-control.svg").write_text(ee_draw.control_circuit(d), encoding="utf-8")
    yd = [r for r in d["rows"] if r["start"] == "star-delta"]
    for i, r in enumerate(yd):
        (out / f"schematic-{r['tag'].lower()}-yd.svg").write_text(
            ee_draw.star_delta_sheet(d, r, no="%02d" % (2 + i)), encoding="utf-8")
    (out / "calc.md").write_text(calc_md(d), encoding="utf-8")
    (out / "README.md").write_text(readme_md(d), encoding="utf-8")
    names = ["schematic-main", "schematic-control"] + \
            [f"schematic-{r['tag'].lower()}-yd" for r in d["rows"] if r["start"] == "star-delta"]
    for name in names:
        svg_to_png(out / f"{name}.svg", out / f"{name}.png")
    write_csv(out / "bom.csv", ["代号", "名称", "型号规格", "数量", "用途"], bom_rows(d))
    io_rows = [[d["stop"], "SB0", "停止/急停", "常闭", "全停"]]
    for r in d["rows"]:
        io_rows.append([r["io"]["start"], f"SB{r['idx']}1", f"{r['tag']} 启动", "常开", "启动"])
        if r["reverse"]:
            io_rows.append([r["io"]["reverse"], f"SB{r['idx']}2", f"{r['tag']} 反转", "常开", "反转"])
        for k in r["kms"]:
            io_rows.append([k["q"], k["tag"], f"{r['tag']} {k['role']}", "-", "接触器线圈"])
    write_csv(out / "io.csv", ["地址", "符号", "功能", "触点", "备注"], io_rows)

    try:
        import subprocess as _sp
        rep = _sp.run([sys.executable, str(Path(__file__).resolve().parent / "ee_review.py"),
                       str(out)], capture_output=True, text=True)
        (out / "review.md").write_text(
            "# 静态安全审查\n\n由 `ee_review.py` 自动生成，以下为审查输出：\n\n```\n"
            + rep.stdout + "\n```\n", encoding="utf-8")
        print("已生成 review.md（静态安全审查）")
    except Exception as e:  # noqa: BLE001
        print(f"  警告：审查器调用失败（{e}）")

    print(f"已生成 {out}/ ：README.md bom.csv io.csv tags.csv schematic-main.svg "
          f"schematic-control.svg program.awl program.scl calc.md")
    print(f"电机 {len(d['rows'])} 台，总接触器 "
          f"{sum(len(r['kms']) for r in d['rows'])} 只")
    return 0


if __name__ == "__main__":
    sys.exit(main())
