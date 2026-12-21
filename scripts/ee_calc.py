#!/usr/bin/env python3
"""电气工程常用计算器（dianqi-pro）

只做电工学基本关系式与工程初判，输出带公式、代入值和单位，便于直接引用。
具体型号参数（脱扣曲线、AC-3 功率、载流量表）必须查厂家样本/规范表。
"""
from __future__ import annotations

import argparse
import math
import sys

RHO_CU_50C = 0.0184  # Ω·mm²/m，铜 50 ℃ 工程取值
RHO_AL_50C = 0.031   # Ω·mm²/m，铝

# 铜芯 PVC 绝缘、穿管 3 根、30 ℃ 的参考载流量（仅初选，须查规范表）
WIRE_TABLE = [
    (1.5, 13), (2.5, 18), (4, 24), (6, 31), (10, 42),
    (16, 56), (25, 73), (35, 89), (50, 108), (70, 136), (95, 164),
]


def sig(x: float, n: int = 3) -> str:
    """3 位有效数字的工程写法。"""
    if x == 0:
        return "0"
    exp = math.floor(math.log10(abs(x)))
    if exp >= 3 or exp <= -3:
        return f"{x:.{max(n - 1, 0)}e}"
    return f"{round(x, max(n - 1 - exp, 0)):g}"


def motor_current(kw: float, v: float = 380.0, pf: float = 0.85,
                  eff: float = 0.88, phase: int = 3) -> dict:
    """电动机额定电流。kw 为铭牌轴功率（输出功率）。"""
    p = kw * 1000.0
    if phase == 3:
        i = p / (math.sqrt(3) * v * pf * eff)
        formula = "Ie = Pn×1000 / (√3 × Un × cosφ × η)"
    else:
        i = p / (v * pf * eff)
        formula = "Ie = Pn×1000 / (Un × cosφ × η)"
    return {
        "title": f"{phase} 相电动机额定电流",
        "formula": formula,
        "sub": f"{sig(p)} / ({'√3×' if phase == 3 else ''}{sig(v)} × {pf} × {eff})",
        "result": i, "unit": "A",
        "note": "Pn 用铭牌轴功率；铭牌缺失时 380 V 三相异步电机可按 1 kW ≈ 2 A 粗估",
    }


def apparent_power(i: float, v: float = 380.0, pf: float = 0.85) -> dict:
    s = math.sqrt(3) * v * i
    p = s * pf
    q = s * math.sqrt(max(1 - pf * pf, 0.0))
    return {
        "title": "视在/有功/无功功率",
        "formula": "S = √3·U·I；P = S·cosφ；Q = S·sinφ",
        "sub": f"√3 × {sig(v)} × {sig(i)}；cosφ = {pf}",
        "result": s / 1000.0, "unit": "kVA",
        "extra": f"P = {sig(p/1000.0)} kW，Q = {sig(q/1000.0)} kvar",
    }


def voltage_drop(i: float, m: float, mm2: float, v: float = 380.0,
                 rho: float = RHO_CU_50C) -> dict:
    du = math.sqrt(3) * i * m * rho / mm2
    pct = du / v * 100.0
    return {
        "title": "三相线路电压降（忽略电抗）",
        "formula": "ΔU = √3·I·L·ρ/S ；ΔU% = ΔU/Un×100",
        "sub": f"√3 × {sig(i)} × {sig(m)} × {rho} / {sig(mm2)}",
        "result": du, "unit": "V",
        "extra": f"ΔU% = {sig(pct)} %（动力 ≤5 %，照明末端 3～5 %）",
        "verdict": "合格" if pct <= 5 else "超限，需放大截面",
    }


def short_circuit(kva: float, v: float = 400.0, uk: float = 0.06) -> dict:
    ik = kva * 1000.0 / (math.sqrt(3) * v * uk)
    return {
        "title": "变压器低压侧三相短路电流（估算）",
        "formula": "Ik3 = Sn×1000 / (√3 × Un × uk)",
        "sub": f"{sig(kva*1000)} / (√3 × {sig(v)} × {uk})",
        "result": ik, "unit": "A",
        "extra": f"≈ {sig(ik/1000.0)} kA；断路器 Icu 应 ≥ 该值",
        "note": "忽略系统与线路阻抗，仅用于初选分断能力；精确值需短路计算",
    }


def transformer(kw: float, pf: float = 0.9, beta: float = 0.8) -> dict:
    s = kw / (pf * beta)
    return {
        "title": "变压器容量需求",
        "formula": "S = P / (cosφ × β)",
        "sub": f"{sig(kw)} / ({pf} × {beta})",
        "result": s, "unit": "kVA",
        "extra": "选型取不小于该值的标准容量",
    }


def compensation(kw: float, pf1: float, pf2: float) -> dict:
    t1 = math.tan(math.acos(pf1))
    t2 = math.tan(math.acos(pf2))
    qc = kw * (t1 - t2)
    return {
        "title": "无功补偿容量",
        "formula": "Qc = P·(tanφ1 − tanφ2)",
        "sub": f"{sig(kw)} × ({sig(t1)} − {sig(t2)})",
        "result": qc, "unit": "kvar",
        "extra": f"tanφ1={sig(t1)}，tanφ2={sig(t2)}",
    }


def speed(f: float = 50.0, poles: int = 4, slip: float = 0.03) -> dict:
    p = poles / 2.0
    n0 = 60.0 * f / p
    n = n0 * (1 - slip)
    return {
        "title": "异步电机转速",
        "formula": "n = 60f/p × (1 − s)，p 为极对数",
        "sub": f"60 × {sig(f)} / {p:g} × (1 − {slip})",
        "result": n, "unit": "r/min",
        "extra": f"同步转速 n0 = {sig(n0)} r/min",
    }


def star_delta(ist: float, ie: float | None = None) -> dict:
    iy = ist / 3.0
    extra = f"星形启动电流 ≈ {sig(iy)} A（直接启动的 1/3），启动转矩同为 1/3"
    if ie:
        extra += f"；相对额定电流 {sig(iy/ie)} × Ie"
    return {
        "title": "星三角降压启动效果",
        "formula": "IstY = Ist△ / 3 ；TstY = Tst△ / 3",
        "sub": f"{sig(ist)} / 3",
        "result": iy, "unit": "A",
        "extra": extra,
        "note": "转矩降到 1/3，重载可能启动失败",
    }


def thermal_range(ie: float, lo: float = 1.0, hi: float = 1.15) -> dict:
    return {
        "title": "热继电器整定范围",
        "formula": "Ir = (1.0～1.15) × Ie",
        "sub": f"{sig(ie)} × ({lo}～{hi})",
        "result": ie * lo, "unit": "A",
        "extra": f"整定区间 {sig(ie*lo)} ～ {sig(ie*hi)} A；轻载取 1.0～1.05，重载取 1.1～1.15",
        "note": "热继接在三角形内部时按 Ie/√3 整定",
    }


def breaker_range(ie: float) -> dict:
    return {
        "title": "电动机保护断路器额定电流初选",
        "formula": "In ≈ (1.5～2.5) × Ie",
        "sub": f"{sig(ie)} × (1.5～2.5)",
        "result": ie * 1.5, "unit": "A",
        "extra": f"区间 {sig(ie*1.5)} ～ {sig(ie*2.5)} A；须按样本曲线校验启动不误跳，Icu ≥ 安装点 Ik",
    }


# 常用交流接触器 AC-3 额定电流档（9/12/…/95 A），只作壳架初选
KM_FRAMES = [9, 12, 18, 25, 32, 40, 50, 65, 80, 95, 115, 150, 185, 225]


def contactor_pick(ie: float, heavy: bool = False) -> dict:
    """按电机额定电流初选接触器 AC-3 额定电流：Ie(AC-3) ≥ (1.0~1.15)×Ie。"""
    k = 1.15 if heavy else 1.0
    need = ie * k
    pick = next((f for f in KM_FRAMES if f >= need), None)
    if pick is None:
        return {
            "title": "交流接触器初选（AC-3）",
            "formula": "Ie(AC-3) ≥ (1.0～1.15) × Ie",
            "sub": f"{sig(ie)} × {k} = {sig(need)} A",
            "result": float("nan"), "unit": "A",
            "extra": "超出常用档位，须按厂家 AC-3 功率表选型或并接",
        }
    return {
        "title": "交流接触器初选（AC-3，阻性负载禁用此判据）",
        "formula": "Ie(AC-3) ≥ (1.0～1.15) × Ie",
        "sub": f"{sig(ie)} × {k} = {sig(need)} A → 取 {pick} A 档",
        "result": float(pick), "unit": "A",
        "extra": ("频繁操作/重载已按 1.15 放大；" if heavy else "")
                 + "还须核对：线圈电压、辅助触点数量（自锁/互锁要几对）、"
                   "AC-3 功率是否覆盖电机 kW、星三角须选同容量 3 只",
        "note": "AC-3 是笼型电机正常启停类别；点动/反接制动频繁时应按 AC-4 降容 30 %～50 %",
    }


def sc_with_cable(kva: float, m: float, mm2: float, v: float = 400.0,
                  uk: float = 0.06, al: bool = False, xl: float = 0.0) -> dict:
    """变压器低压侧短路电流，计入电缆阻抗。xl 为电缆电抗 Ω/km，截面对应值见 GB/T 16895.6。"""
    zt = uk * v * v / (kva * 1000.0)          # 变压器每相阻抗 Ω
    rho = RHO_AL_50C if al else RHO_CU_50C
    rc = rho * m / mm2                         # 电缆电阻 Ω
    xc = xl * m / 1000.0                       # 电缆电抗 Ω
    z = math.sqrt((zt + rc) ** 2 + xc * xc) if xl else math.sqrt(zt * zt + rc * rc)
    ik = v / (math.sqrt(3) * z)
    ik_t = v / (math.sqrt(3) * zt)
    return {
        "title": "计入电缆后的三相短路电流",
        "formula": "Ik3 = Un / (√3 × √(Zt² + Rc²))",
        "sub": f"Zt={sig(zt)}Ω, Rc={sig(rc)}Ω, Z={sig(z)}Ω",
        "result": ik, "unit": "A",
        "extra": f"不计电缆时为 {sig(ik_t)} A（{sig(ik_t/1000)} kA）；"
                 f"电缆使 Ik 下降 {sig((1-ik/ik_t)*100)} %，断路器灵敏度须按此值校核",
        "note": "适用于变压器出口至柜内/设备的短路校核；上级系统阻抗未计，结果偏大（偏安全）",
    }


def startup_drop(kva: float, kw: float, uk: float = 0.06, ist_k: float = 6.0,
                 q_load: float = 0.0, v: float = 400.0) -> dict:
    """电机启动时母线电压相对值（判断能否直接启动）。"""
    s_sc = kva / uk                          # 变压器短路容量 kVA = Sn / uk
    s_st = kw * ist_k / (0.85 * 0.88)        # 启动容量 kVA（按 Ist 倍数与额定效率折算）
    u = (s_sc + q_load) / (s_sc + q_load + s_st) * 100.0
    drop = 100.0 - u
    verdict = "允许直接启动" if drop <= 10 else ("临界，建议降压启动" if drop <= 15 else "不允许直接启动")
    return {
        "title": "电机启动时母线电压降",
        "formula": "Δu% = S_st / (S_sc + Q_load + S_st) × 100",
        "sub": f"S_sc={sig(s_sc)}kVA, S_st={sig(s_st)}kVA, Q_load={sig(q_load)}kvar",
        "result": drop, "unit": "%",
        "extra": f"启动时母线电压 {sig(u)} %；判据 一般 ≤10 %，频繁启动 ≤10 %，"
                 f"不频繁且机械允许可放宽到 15 %",
        "verdict": verdict,
        "note": "S_st 按 Ist=6Ie、cosφ0.85、η0.88 估算；实际按电机样本启动电流核算",
    }


def cable_thermal(ik: float, mm2: float, t: float = 0.1, k: float = 115.0) -> dict:
    """电缆短路热稳定校验：k²S² ≥ I²t。k=115（PVC 铜）、143（XLPE 铜）。"""
    lhs = (k * mm2) ** 2
    rhs = ik ** 2 * t
    ok = lhs >= rhs
    need = math.sqrt(rhs) / k if rhs > 0 else 0
    return {
        "title": "电缆短路热稳定校验",
        "formula": "k²S² ≥ I²t",
        "sub": f"({k}×{sig(mm2)})² = {sig(lhs)} vs I²t = {sig(rhs)}",
        "result": mm2, "unit": "mm²",
        "extra": f"该 Ik、t 下最小截面 {sig(need)} mm²；"
                 f"{'合格' if ok else '不合格，须加大截面或缩短保护动作时间'}",
        "verdict": "合格" if ok else "不合格",
        "note": "t 取保护动作时间（断路器瞬动约 0.02～0.1 s）；k 值见 GB/T 16895.5",
    }


def overload_check(ib: float, qn: float, iz: float, i2: float | None = None) -> dict:
    """过载保护配合：IB ≤ In ≤ IZ；I2 ≤ 1.45 IZ（GB 50054 / GB/T 16895.5）。"""
    i2 = i2 or qn * 1.3
    ok1 = ib <= qn + 1e-9
    ok2 = qn <= iz + 1e-9
    ok3 = i2 <= 1.45 * iz + 1e-9
    all_ok = ok1 and ok2 and ok3
    return {
        "title": "过载保护配合校验",
        "formula": "IB ≤ In ≤ IZ；I2 ≤ 1.45 IZ",
        "sub": f"IB={sig(ib)}, In={sig(qn)}, IZ={sig(iz)}, I2={sig(i2)} A",
        "result": qn, "unit": "A",
        "extra": f"IB≤In {'通过' if ok1 else '不通过'}；"
                 f"In≤IZ {'通过' if ok2 else '不通过'}；"
                 f"I2≤1.45IZ（{sig(1.45*iz)} A）{'通过' if ok3 else '不通过'}",
        "verdict": "合格" if all_ok else "不合格",
        "note": "电机回路的过载保护由热继承担，断路器只负责短路，热继整定另按 1.0～1.15 Ie",
    }


def load_calc(p: float, kx: float = 0.65, pf: float = 0.8,
              ks: float = 0.9, v: float = 380.0) -> dict:
    """需要系数法计算负荷：Pjs=Kx·Pe，乘同时系数后得 S、I。"""
    pjs = p * kx * ks
    sjs = pjs / pf
    ijs = sjs * 1000 / (math.sqrt(3) * v)
    return {
        "title": "需要系数法计算负荷",
        "formula": "Pjs=Kx·Pe·KΣ，S=Pjs/cosφ，I=S×1000/(√3·Un)",
        "sub": f"{sig(p)}×{kx}×{ks} = {sig(pjs)} kW",
        "result": ijs, "unit": "A",
        "extra": f"Pjs={sig(pjs)} kW，Sjs={sig(sjs)} kVA；"
                 f"变压器容量按 S/β（β=0.75～0.85）选",
        "note": "需要系数与同时系数见 references/10-load-calc.md，按设备组取值",
    }


def wire_pick(i: float, count_conduits: int = 1) -> dict:
    pick = None
    for mm2, amp in WIRE_TABLE:
        if amp * count_conduits >= i:
            pick = (mm2, amp)
            break
    if pick is None:
        return {
            "title": "导线截面初选",
            "formula": "按参考载流量表向上取",
            "sub": f"I = {sig(i)} A",
            "result": float("nan"), "unit": "mm²",
            "extra": "超出参考表范围，须按规范表并考虑并联/母线",
        }
    return {
        "title": "导线截面初选（铜芯 PVC 穿管 3 根 30 ℃）",
        "formula": "载流量 ≥ 计算电流，向上取标准截面",
        "sub": f"I = {sig(i)} A ≤ {pick[1]} A",
        "result": pick[0], "unit": "mm²",
        "extra": "还须校核电压降与短路热稳定；不同敷设方式载流量差异大，务必查 GB/T 16895.15 或厂家表",
    }


def print_result(r: dict) -> None:
    print(f"【{r['title']}】")
    print(f"  公式：{r['formula']}")
    print(f"  代入：{r['sub']}")
    unit = r.get("unit", "")
    print(f"  结果：{sig(r['result'])} {unit}")
    for key in ("extra", "verdict", "note"):
        if r.get(key):
            print(f"  {key}：{r[key]}")
    print()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="电气工程计算器（dianqi-pro）")
    sp = p.add_subparsers(dest="cmd", required=True)

    m = sp.add_parser("motor-current", help="电动机额定电流")
    m.add_argument("--kw", type=float, required=True)
    m.add_argument("--v", type=float, default=380.0)
    m.add_argument("--pf", type=float, default=0.85)
    m.add_argument("--eff", type=float, default=0.88)
    m.add_argument("--phase", type=int, choices=[1, 3], default=3)

    s = sp.add_parser("power", help="视在/有功/无功")
    s.add_argument("--a", type=float, required=True)
    s.add_argument("--v", type=float, default=380.0)
    s.add_argument("--pf", type=float, default=0.85)

    v = sp.add_parser("vdrop", help="三相电压降")
    v.add_argument("--a", type=float, required=True)
    v.add_argument("--m", type=float, required=True)
    v.add_argument("--mm2", type=float, required=True)
    v.add_argument("--v", type=float, default=380.0)
    v.add_argument("--al", action="store_true", help="铝导体")

    sc = sp.add_parser("short-circuit", help="变压器低压侧短路电流估算")
    sc.add_argument("--kva", type=float, required=True)
    sc.add_argument("--v", type=float, default=400.0)
    sc.add_argument("--uk", type=float, default=0.06)

    t = sp.add_parser("transformer", help="变压器容量")
    t.add_argument("--kw", type=float, required=True)
    t.add_argument("--pf", type=float, default=0.9)
    t.add_argument("--beta", type=float, default=0.8)

    c = sp.add_parser("compensation", help="无功补偿容量")
    c.add_argument("--kw", type=float, required=True)
    c.add_argument("--pf1", type=float, required=True)
    c.add_argument("--pf2", type=float, required=True)

    n = sp.add_parser("speed", help="异步电机转速")
    n.add_argument("--f", type=float, default=50.0)
    n.add_argument("--poles", type=int, default=4)
    n.add_argument("--slip", type=float, default=0.03)

    sd = sp.add_parser("star-delta", help="星三角启动效果")
    sd.add_argument("--ist", type=float, required=True, help="直接启动电流 A")
    sd.add_argument("--ie", type=float, default=None)

    th = sp.add_parser("thermal", help="热继整定范围")
    th.add_argument("--ie", type=float, required=True)
    th.add_argument("--lo", type=float, default=1.0)
    th.add_argument("--hi", type=float, default=1.15)

    br = sp.add_parser("breaker", help="电机保护断路器初选")
    br.add_argument("--ie", type=float, required=True)

    km = sp.add_parser("contactor", help="交流接触器初选（AC-3）")
    km.add_argument("--ie", type=float, required=True, help="电机额定电流 A")
    km.add_argument("--heavy", action="store_true", help="频繁操作/重载，按 1.15 放大")

    op = sp.add_parser("overload-check", help="过载保护配合（IB≤In≤IZ、I2≤1.45IZ）")
    op.add_argument("--ib", type=float, required=True, help="计算电流 A")
    op.add_argument("--qn", type=float, required=True, help="断路器额定/整定电流 A")
    op.add_argument("--iz", type=float, required=True, help="导线允许载流量 A")
    op.add_argument("--i2", type=float, default=None, help="约定脱扣电流 I2 A，默认按 1.3In 估")

    sc2 = sp.add_parser("sc-cable", help="计入电缆的短路电流")
    sc2.add_argument("--kva", type=float, required=True)
    sc2.add_argument("--m", type=float, required=True)
    sc2.add_argument("--mm2", type=float, required=True)
    sc2.add_argument("--uk", type=float, default=0.06)
    sc2.add_argument("--al", action="store_true")
    sc2.add_argument("--xl", type=float, default=0.0, help="电缆电抗 Ω/km（0=忽略）")

    sd = sp.add_parser("startup-drop", help="电机启动时母线电压降")
    sd.add_argument("--kva", type=float, required=True, help="变压器容量 kVA")
    sd.add_argument("--kw", type=float, required=True, help="电机功率 kW")
    sd.add_argument("--uk", type=float, default=0.06)
    sd.add_argument("--ist-k", type=float, default=6.0, help="启动电流倍数")
    sd.add_argument("--q-load", type=float, default=0.0, help="已带负荷 kvar")

    ct = sp.add_parser("cable-thermal", help="电缆短路热稳定校验")
    ct.add_argument("--ik", type=float, required=True, help="三相对称短路电流 A")
    ct.add_argument("--mm2", type=float, required=True)
    ct.add_argument("--t", type=float, default=0.1, help="保护动作时间 s")
    ct.add_argument("--k", type=float, default=115.0, help="115=PVC铜 143=XLPE铜")

    ld = sp.add_parser("load-calc", help="需要系数法计算负荷")
    ld.add_argument("--p", type=float, required=True, help="设备总功率 kW")
    ld.add_argument("--kx", type=float, default=0.65, help="需要系数")
    ld.add_argument("--pf", type=float, default=0.8, help="自然功率因数")
    ld.add_argument("--ks", type=float, default=0.9, help="同时系数")
    ld.add_argument("--v", type=float, default=380.0)

    w = sp.add_parser("wire", help="导线截面初选")
    w.add_argument("--a", type=float, required=True)

    sp.add_parser("list", help="列出所有子命令")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "list":
        print("motor-current power vdrop short-circuit transformer "
              "compensation speed star-delta thermal breaker contactor wire load-calc "
              "sc-cable startup-drop cable-thermal overload-check")
        return 0

    table = {
        "motor-current": lambda: motor_current(args.kw, args.v, args.pf, args.eff, args.phase),
        "power": lambda: apparent_power(args.a, args.v, args.pf),
        "vdrop": lambda: voltage_drop(args.a, args.m, args.mm2, args.v,
                                      RHO_AL_50C if args.al else RHO_CU_50C),
        "short-circuit": lambda: short_circuit(args.kva, args.v, args.uk),
        "transformer": lambda: transformer(args.kw, args.pf, args.beta),
        "compensation": lambda: compensation(args.kw, args.pf1, args.pf2),
        "speed": lambda: speed(args.f, args.poles, args.slip),
        "star-delta": lambda: star_delta(args.ist, args.ie),
        "thermal": lambda: thermal_range(args.ie, args.lo, args.hi),
        "breaker": lambda: breaker_range(args.ie),
        "contactor": lambda: contactor_pick(args.ie, args.heavy),
        "sc-cable": lambda: sc_with_cable(args.kva, args.m, args.mm2, 400.0,
                                          args.uk, args.al, args.xl),
        "overload-check": lambda: overload_check(args.ib, args.qn, args.iz, args.i2),
        "load-calc": lambda: load_calc(args.p, args.kx, args.pf, args.ks, args.v),
        "startup-drop": lambda: startup_drop(args.kva, args.kw, args.uk,
                                             args.ist_k, args.q_load),
        "cable-thermal": lambda: cable_thermal(args.ik, args.mm2, args.t, args.k),
        "wire": lambda: wire_pick(args.a),
    }
    print_result(table[args.cmd]())
    return 0


if __name__ == "__main__":
    sys.exit(main())
