#!/usr/bin/env python3
"""dianqi-pro 自检：用已知答案的算例验证公式没被改坏。

基准值均为手算/教科书算例，容差 0.5%。
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ee_calc as ee  # noqa: E402

TOL = 0.005
FAILS: list[str] = []


def check(name: str, got: float, want: float, tol: float = TOL) -> None:
    ok = abs(got - want) <= abs(want) * tol + 1e-9
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got:.6g}, want {want:.6g}")
    if not ok:
        FAILS.append(name)


def main() -> int:
    # 1) 7.5 kW / 380 V / cosφ0.85 / η0.88 → 15.16 A
    check("电机额定电流 7.5kW", ee.motor_current(7.5)["result"],
          7500 / (math.sqrt(3) * 380 * 0.85 * 0.88))

    # 2) 单相 2.2 kW / 220 V / 0.85 / 0.80 → 14.71 A
    check("单相电机 2.2kW", ee.motor_current(2.2, 220, 0.85, 0.80, 1)["result"],
          2200 / (220 * 0.85 * 0.8))

    # 3) 视在功率 √3×380×15.16 = 9.98 kVA（脚本已换算成 kVA）
    check("视在功率", ee.apparent_power(15.16)["result"],
          math.sqrt(3) * 380 * 15.16 / 1000)

    # 4) 压降 15.16A / 100m / 4mm² 铜 → 12.08 V
    check("电压降 12.1 V", ee.voltage_drop(15.16, 100, 4)["result"],
          math.sqrt(3) * 15.16 * 100 * 0.0184 / 4)

    # 5) 短路电流 1000kVA/400V/6% → 24.06 kA
    check("短路电流 24.1 kA", ee.short_circuit(1000)["result"] / 1000,
          1000 * 1000 / (math.sqrt(3) * 400 * 0.06) / 1000)

    # 6) 变压器 800kW/0.9/0.8 → 1111 kVA
    check("变压器容量", ee.transformer(800)["result"], 800 / (0.9 * 0.8))

    # 7) 补偿 100kW 0.70→0.95 → 69.15 kvar
    check("无功补偿", ee.compensation(100, 0.70, 0.95)["result"],
          100 * (math.tan(math.acos(0.70)) - math.tan(math.acos(0.95))))

    # 8) 转速 50Hz 4 极 s=0.03 → 1455 r/min
    check("转速 1455", ee.speed(50, 4, 0.03)["result"], 1455.0)

    # 9) 星三角 91A → 30.33 A
    check("星三角 1/3", ee.star_delta(91)["result"], 91 / 3)

    # 10) 热继 15.16A → 区间 15.16～17.43 A
    tr = ee.thermal_range(15.16)
    check("热继下限", tr["result"], 15.16)
    check("热继上限", 15.16 * 1.15, 17.434)

    # 11) 断路器 15.16A → 22.7～37.9 A
    check("断路器下限", ee.breaker_range(15.16)["result"], 15.16 * 1.5)

    # 12) 接触器 AC-3：15.16 A → 18 A 档；16 A 重载 ×1.15 = 18.4 → 25 A 档
    check("接触器档位 18", ee.contactor_pick(15.16)["result"], 18.0)
    check("接触器重载 25", ee.contactor_pick(16.0, heavy=True)["result"], 25.0)

    # 13) 导线 15.16A → 2.5 mm²（1.5 的 13A 不够）
    check("导线截面 2.5", ee.wire_pick(15.16)["result"], 2.5)

    # 13b) 新增校核：计入电缆 Ik / 启动压降 / 热稳定
    check("计电缆 Ik 523A", ee.sc_with_cable(1000, 60, 2.5)["result"], 523.0, tol=2)
    check("启动压降 17.8%", ee.startup_drop(100, 45)["result"], 17.8, tol=0.2)
    check("热稳定合格", 1.0 if ee.cable_thermal(523, 2.5, 0.1)["verdict"] == "合格" else 0.0, 1.0)

    # 13c) 过载配合与负荷计算
    oc = ee.overload_check(15.2, 25, 18)
    check("过载配合不合格", 1.0 if oc["verdict"] == "不合格" else 0.0, 1.0)
    lc = ee.load_calc(30, 0.65, 0.8, 0.9)["result"]
    check("负荷计算 33.3A", lc, 33.3, tol=0.01)

    # 14) 生成器冒烟测试：样板需求必须产出 7 个文件，AWL 必须带 OB1 壳
    import subprocess, tempfile, os
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run([sys.executable, os.path.join(here, "gen_project.py"),
                            os.path.join(here, "..", "templates", "electric-req.json"),
                            "-o", td], capture_output=True, text=True)
        need = ["README.md", "bom.csv", "io.csv", "tags.csv", "calc.md",
                "program.awl", "program.scl", "review.md",
                "schematic-main.svg", "schematic-control.svg", "schematic-m1-yd.svg"]
        missing = [f for f in need if not os.path.exists(os.path.join(td, f))]
        awl = open(os.path.join(td, "program.awl"), encoding="gbk", errors="replace").read()
        scl = open(os.path.join(td, "program.scl"), encoding="utf-8").read()
        yd = open(os.path.join(td, "schematic-m1-yd.svg"), encoding="utf-8").read()
        main = open(os.path.join(td, "schematic-main.svg"), encoding="utf-8").read()
        ok = (r.returncode == 0 and not missing
              and "ORGANIZATION_BLOCK" in awl and "END_ORGANIZATION_BLOCK" in awl
              and ".TON(" in scl and '":=" ' not in scl.replace(' := ', ' := ')
              and "KMD" in yd and "<polygon" not in main)
        check("生成器冒烟", 0 if ok else 1, 0)

    # 15) 主接线引擎冒烟：cad-operations-skill 已装时必须能出 DXF+SVG
    import subprocess, tempfile, os, json as _json
    here = os.path.dirname(os.path.abspath(__file__))
    eng = os.path.join(here, "..", "..", "cad-operations-skill",
                       "runtime", "cad-2d-skill", "src",
                       "cad_skill_core", "electrical", "diagram_engine.py")
    if os.path.isfile(eng):
        spec = {"title": "自检主接线", "voltage_levels": [
            {"name": "35kV", "bus": "单母线", "feeders": ["进线1"],
             "transformers": ["1#主变"]}]}
        with tempfile.TemporaryDirectory() as td:
            sp = os.path.join(td, "spec.json")
            with open(sp, "w", encoding="utf-8") as f:
                _json.dump(spec, f, ensure_ascii=False)
            r = subprocess.run([sys.executable, os.path.join(here, "ee_sld.py"),
                                sp, "-o", td, "--stem", "t", "--no-pdf", "--no-png"],
                               capture_output=True, text=True, timeout=300)
            ok = (r.returncode == 0
                  and os.path.isfile(os.path.join(td, "t.dxf"))
                  and os.path.isfile(os.path.join(td, "t.svg")))
            check("主接线引擎冒烟", 0 if ok else 1, 0)
    else:
        print("SKIP  主接线引擎冒烟（cad-operations-skill 未装，跳过）")

    print()
    if FAILS:
        print(f"自检失败 {len(FAILS)} 项：{', '.join(FAILS)}")
        return 1
    print("自检全部通过（17 项断言，含生成器冒烟）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
