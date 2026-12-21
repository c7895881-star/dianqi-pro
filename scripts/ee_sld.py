#!/usr/bin/env python3
"""电气主接线图（SLD）薄封装 —— 调用同技能库 cad-operations-skill 的引擎。

用法：
  python3 scripts/ee_sld.py 需求.json -o 输出目录 [--stem 名] [--png]
需求格式见 references/12-main-sld.md；最小：
{"title":"电气主接线图","voltage_levels":[
  {"name":"110kV","bus":"单母线","feeders":["进线1"],"transformers":["1#主变"]}]}

支持母线：单母线 / 单母分段 / 双母线 / 内桥 / 外桥 / 3/2断路器。
输出 DXF + SVG + PDF + journal，另转 PNG（手机端直接看）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def find_engine() -> Path:
    """定位 cad-operations-skill 的 runtime src。"""
    here = Path(__file__).resolve()
    roots = [
        here.parents[2] / "cad-operations-skill",            # 同技能库
        Path.home() / ".doubao/agent_mode/workspace/.skills/cad-operations-skill",
        Path.home() / "Doubao/skills/cad-operations-skill",  # Windows 本机技能库
    ]
    for r in roots:
        src = r / "runtime/cad-2d-skill/src"
        if (src / "cad_skill_core/electrical/diagram_engine.py").is_file():
            return src
    raise SystemExit(
        "未找到 cad-operations-skill 引擎。请先把 XiaoGuai23/cad-operations-skill "
        "装入同一技能库（含 runtime/cad-2d-skill/src）。")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="电气主接线图生成（DXF/SVG/PDF/PNG）")
    ap.add_argument("spec", help="需求 JSON")
    ap.add_argument("-o", "--outdir", default="sld-out")
    ap.add_argument("--stem", default="main_sld")
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--no-png", action="store_true")
    a = ap.parse_args(argv)

    src = find_engine()
    os.environ["PYTHONPATH"] = str(src) + os.pathsep + os.environ.get("PYTHONPATH", "")
    sys.path.insert(0, str(src))

    try:
        import ezdxf  # noqa: F401
    except ImportError:
        raise SystemExit("缺少依赖：pip install ezdxf")

    engine = src.parent.parent.parent / "scripts/make_main_sld.py"
    if not engine.is_file():
        engine = src.parents[2] / "scripts/make_main_sld.py"

    import subprocess
    cmd = [sys.executable, str(engine), str(Path(a.spec).resolve()),
           "--outdir", str(Path(a.outdir).resolve()), "--stem", a.stem]
    if a.no_pdf:
        cmd.append("--no-pdf")
    env = dict(os.environ)
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        return r.returncode
    print(r.stdout[-600:] if len(r.stdout) > 600 else r.stdout)

    outdir = Path(a.outdir)
    if not a.no_png:
        svg = outdir / f"{a.stem}.svg"
        try:
            import cairosvg
            cairosvg.svg2png(url=str(svg), write_to=str(outdir / f"{a.stem}.png"),
                             scale=2.0, background_color="white")
            print(f"PNG: {outdir / (a.stem + '.png')}")
        except ImportError:
            print("提示：pip install cairosvg 可自动转 PNG")
    return 0


if __name__ == "__main__":
    sys.exit(main())
