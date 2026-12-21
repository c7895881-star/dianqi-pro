---
updated: 2026-12-21
---

# 12 · 电气主接线图（SLD / 一次接线图 / 单线图）

能力来源：`cad-operations-skill`（GitHub XiaoGuai23/cad-operations-skill，MIT，
已装入同一技能库），经 `scripts/ee_sld.py` 薄封装调用。
**与本技能自带的 `ee_draw.py` 分工**：

| 图种 | 用哪个 |
|---|---|
| 电机主回路 / 控制回路 / 星三角大样（低压 380 V 控制柜） | `gen_project.py` → `ee_draw.py`（本技能自带） |
| 变电站主接线、一次系统图、单线图、高压配电（6 kV 及以上，含多电压等级） | `ee_sld.py` → cad-operations 引擎（DXF/SVG/PDF/PNG） |

## 调用

```bash
python3 scripts/ee_sld.py 需求.json -o 输出目录 --stem main_sld
# 产出：main_sld.dxf / .svg / .pdf / .png / .journal.json
```

依赖：`ezdxf`（PNG 转换另需 `cairosvg`）。缺依赖时明确提示安装，不要静默跳过。

## 需求 JSON

```json
{
  "title": "电气主接线图",
  "sheet": {"width_mm": 440, "height_mm": 317},
  "title_block": {"专业": "电气", "比例": "示意", "日期": "2026-12-21", "图号": "SLD-01"},
  "voltage_levels": [
    {"name": "110kV", "bus": "单母线",
     "feeders": ["110kV进线1", "110kV进线2"],
     "transformers": ["1#主变", "2#主变"], "pt": 2},
    {"name": "35kV", "bus": "单母分段",
     "feeders": ["出线1", "出线2", "出线3", "出线4"],
     "pt": 2, "reactors": 2, "capacitors": 2}
  ]
}
```

- 每页最多 3 个电压等级，高压在上、主变居中过渡、低压在下。
- `feeders` 进出线名称数组；`transformers` 主变；`pt`/`reactors`/`capacitors` 台数。
- 图签字段（专业/比例/日期/图号等）按用户要求填，未给的留空并说明。

## 支持的母线接线方式（6 种，写错会报错而不是偷偷换成单母线）

| 写法 | 说明 |
|---|---|
| `单母线` / `single` | 一条母线，简单馈线间隔 |
| `单母分段` / `单母线分段` / `sectionalized` | 两段母线＋分段/母联间隔，PT/无功设备分段配置 |
| `双母线` / `double` | I/II 母＋母联，每间隔双隔离开关选择；110 kV 及以上运行灵活性要求高时用 |
| `内桥` / `inner_bridge` | 桥断路器在主变侧；2 线＋2 变＝3 台高压断路器；线路投切频繁、主变不常投切 |
| `外桥` / `outer_bridge` | 桥断路器在进线侧；2 线＋2 变＝3 台高压断路器；主变投切频繁、线路较短 |
| `3/2断路器` / `一台半断路器` / `one_and_half` | 两回共用 3 断路器串；500 kV 及重要 220 kV 枢纽常用 |

不支持：`环形接线`、`双母线带旁路` —— 引擎会指名报错，**不要**自行改画成别的接线方式。

## 出图规范（引擎已按此画，审查时对照）

- 符号：GB/T 4728 / IEC 60617；文件编制：GB/T 6988.1；图框图签：GB/T 14689、GB/T 10609.1。
- 母线横置加粗；断路器 × 形、隔离开关开口刀闸、接地开关带接地符、主变双/三圈、PT 挂母线、电抗器圈组、电容器板组。
- 不同电压等级只经主变连接，不得直接相连；每个 T 接点有连接点圆点，跨越不相连处不得有圆点。

## 交付前审查清单

1. 间隔数量与需求一一对应（进线、出线、主变、母联/分段、PT、电抗、电容）。
2. 抽头落在正确母线段上，不在分段断口内、不出母线端部。
3. 中文标注无乱码、无叠字；⌀/Ø 类符号字体一致。
4. DXF 能被 `ezdxf.readfile` 打开；PDF 页幅与图幅一致；PNG 预览无大面积重叠。
5. 假设项（电压等级、接线方式、导体规格、图签字段）逐条写明。
6. 需要严格验收时跑 `cad-skill audit-sld 图.dxf --json`（cad-operations-skill 自带），
   重点看 `OPEN_CONTOUR_GAP`（断口间隙）与 `TEXT_WIRE_OVERLAP`（文字压线）。

## 注意

- 引擎为第三方 MIT 代码，出图结果属原理/交底级；施工图仍需人工复核端子、编号、选型。
- 高压短路电流与动热稳定校验可用引擎的 `short_circuit_and_secondary.py`
  （IEC 60909），本技能的 `ee_calc.py short-circuit` 是低压简化法，两者不要混用场合。
