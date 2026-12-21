---
name: dianqi-pro
description: >
  电气工程专业知识库与计算器，面向工业电气控制与低压配电。覆盖电气图形/文字符号（GB/T 4728、GB/T 5094）、
  常用元件选型（断路器、接触器、热继电器、熔断器、按钮、变频器）、典型电机控制电路（点动、自锁、正反转、
  星三角、顺序启动、多地控制）、配电计算（额定电流、导线截面、电压降、短路电流、变压器容量、无功补偿）、
  标准限值与故障排查。用户问电气符号、元器件作用、接触器/热继/断路器怎么选、电机电流/线径/压降怎么算、
  控制回路怎么画、为什么跳闸/不吸合/热继误动、GB 或 IEC 标准限值时使用。
metadata:
  version: "1.6.0"
  license: "MIT"
  scope: "工业电气控制 + 低压配电 + 电气制图 + 高压主接线"
  knowledge_updated: "2026-12-21"
---

# 电气工程专业知识库（dianqi-pro）

目标是**可直接用于设计与施工交底的专业结论**，不是科普。所有数值必须可追溯、可复算。

## 使用流程

1. **判断问题类型**，读对应参考文件（不要凭记忆答）：

   | 用户问什么 | 读哪个文件 |
   |---|---|
   | 图形符号、文字符号、元件代号、符号怎么画 | `references/01-symbols.md` |
   | 断路器/接触器/热继/熔断器/按钮/变频器 选型与型号 | `references/02-components.md` |
   | 点动、自锁、正反转、星三角、顺序、多地控制怎么接 | `references/03-control-circuits.md` |
   | 电流、线径、压降、短路电流、变压器、补偿怎么算 | `references/04-calculations.md` |
   | GB/IEC 标准号、限值（接地、绝缘、压降、IP、能效） | `references/05-standards.md` |
   | 跳闸、不吸合、热继误动、电机异常、变频器报警 | `references/06-troubleshooting.md` |
   | S7-200 / Micro-WIN 写 STL、AWL 导入、定时器时基、星三角程序 | `references/08-s7-200-stl.md` |
   | 直接启动/星三角/自耦/软启/变频怎么选、能不能直接启动、启动压降 | `references/09-starting-methods.md` |
   | 车间/产线计算负荷、需要系数、变压器容量、补偿容量 | `references/10-load-calc.md` |
   | 过载保护配合、Icu/Ics/Icw、上下级选择性、灵敏度 | `references/11-protection.md` |
   | 变电站主接线、一次接线图、单线图、高压母线接线方式 | `references/12-main-sld.md` |

2. **凡涉及数值计算，必须调用计算器**，不要口算：

   ```bash
   python3 "${SKILL_DIR}/scripts/ee_calc.py" <子命令> [参数]
   ```

   可用子命令：`motor-current`、`contactor`、`thermal`、`breaker`、`wire`、`vdrop`、
   `short-circuit`、`sc-cable`（计入电缆的 Ik）、`startup-drop`（启动压降/能否直接启动）、
   `cable-thermal`（热稳定 k²S²≥I²t）、`overload-check`（IB≤In≤IZ 配合）、
   `load-calc`（需要系数法）、`transformer`、`compensation`、`speed`、
   `star-delta`、`list`。
   每个结果都带公式、代入值和单位，可直接抄进报告。

3. **凡涉及标准限值或厂商参数**，按第 4 节复核，标注标准号 + 版本 + 是否需要查原文。

4. 交付时给出：结论 → 依据（公式/标准/样本）→ 现场必须核对的项。

## 按需求出成品（核心能力）

用户给一句需求（"两台电机，7.5 kW 星三角、2.2 kW 正反转，要个电气方案"）时，**不要只讲原理，直接出交付包**：

1. 把需求写成 JSON（模板 `templates/electric-req.json`）：

   ```json
   {"project": "皮带线控制",
    "supply": {"voltage": 380, "control_voltage": 220},
    "motors": [{"tag": "M1", "kw": 7.5, "start": "star-delta", "reverse": false, "cable_m": 60},
               {"tag": "M2", "kw": 2.2, "start": "dol-rev", "reverse": true, "cable_m": 25}]}
   ```

   `start` 取值：`dol`（直接启动）、`dol-rev`（正反转）、`star-delta`（星三角）、`star-delta-rev`（星三角+正反转）。

   供电侧可加 `transformer_kva` 与 `uk`（如 `{"transformer_kva": 200, "uk": 0.06}`），
   会自动把**启动压降校验**写进 `calc.md` 并给出"能否直接启动"的结论。

2. 一条命令出全套：

   ```bash
   python3 "${SKILL_DIR}/scripts/gen_project.py" req.json -o 交付目录
   ```

   产出：`README.md`（方案+I/O+调试项）、`bom.csv`（元件清单）、`io.csv`（S7-200 I/O 表）、
   `tags.csv`（PLC 变量表）、`schematic-main.svg/.png`（主回路）、`schematic-control.svg/.png`（控制回路）、
   `program.awl`（S7-200 STL，Micro/WIN 导入）、`program.scl`（S7-1200/1500 SCL，TIA 粘贴）、
   `calc.md`（计算书）、`review.md`（静态安全审查）。

   **两个平台都出**：200 用 AWL（已验证导入编译），1200/1500 用 SCL（符号名 + IEC 定时器），
   用户要哪个都能直接拿去用。

3. **手机端交付规矩**（用户在手机上时尤其重要）：
   - 原理图**直接用 PNG**（`RichMediaCard` 展示），不要只给 SVG 或让用户自己打开文件；
   - 元件清单 / I/O 表可直接贴表格文字，同时给 CSV；
   - 多文件时打成一个 zip 一并交付，别让用户逐个下载；
   - 需要写进文档的，用 `word` / `sheet` 技能转成在线文档，不让用户在本机装软件；
   - **不需要本机任何专业软件**（不依赖 AutoCAD、Micro/WIN、博途）——这是与"桌面 GUI 生成"路线的区别，
     手机端同样可用。

4. 生成后必须自查：PNG 打开看一眼（线条、标注是否压字）、`calc.md` 数字与 `ee_calc.py` 一致、
   `program.awl` 首行有 `ORGANIZATION_BLOCK` 壳。


### 出图规格（v1.5 起，`scripts/ee_draw.py`）

图纸是**画出来的**，不是方块套文字：

- **图框**：A3 横向 1600×1100，双线图框 + 右下标题栏（图名/图号/日期/张数）。
- **符号（GB/T 4728）**：断路器极＝固定触头＋斜动触头＋脱扣杆＋灭弧室弧；接触器触点＝触头桥（主动触头）；热继＝方框内发热元件折线；电机＝圆＋M 3~；按钮＝触点＋操作杆；线圈＝方框＋对角。三相极用虚线机械联结。
- **主回路**：L1L2L3 母线→QF→KM（正反转两只并记）→FR→电机，带额定电流、电缆规格、长度。
- **星三角整页大样**（`schematic-m*-yd.svg`）：六端子电机块 U1V1W1 / U2V2W2，KMY 星点短接，KMD 三角环 U1-W2、V1-U2、W1-V2，四张图按张号编页。
- **控制回路**：L1/N 双母线 + 梯级，常开/常闭/自锁并联/线圈 + 地址（Q0.x、I0.x），每梯级一句注释。
- **图例 + 施工说明**：符号对照表、主回路顺序、互锁与死区要求。

## 主接线图（SLD，v1.6 融入 cad-operations-skill）

用户要**变电站主接线 / 一次接线图 / 单线图 / 高压配电系统图**时，用 `ee_sld.py`
（调用同技能库 `cad-operations-skill` 的引擎，MIT，支持 6 种母线接线方式）：

```bash
python3 "${SKILL_DIR}/scripts/ee_sld.py" 需求.json -o 输出目录 --stem main_sld
# 产出 DXF + SVG + PDF + PNG + journal；需求格式与审查清单见 references/12-main-sld.md
```

**分工**：低压电机控制柜的主回路/控制回路用本技能 `gen_project.py`；
6 kV 及以上、多电压等级、含母线/主变/PT/电抗/电容的一次系统图用 `ee_sld.py`。
`cad-operations-skill` 未装时明确提示先安装，不要改画成别的接线方式。

## 交付前必须跑静态安全审查

```bash
python3 "${SKILL_DIR}/scripts/ee_review.py" <交付目录或 .awl/.scl/.csv>
```

规则（编号即依据，三级结论：必须改 / 建议改 / 提醒）：
- AWL-001 缺 OB 壳、AWL-002 无 Network、AWL-003 双线圈、AWL-010 无常闭停止/急停
- AWL-020/021 星三角定时器与死区、AWL-030 正反转互锁
- SCL-010 停止变量、SCL-020/021 星三角与死区
- IO-003 地址重复、IO-010 缺停止/急停点

`gen_project.py` 会在生成后自动调用它并写入 `review.md`。**存在"必须改"项时不得交付。**

## 精度与真实性铁律

1. **单位绝不省略**：A / kW / kVA / mm² / V / Ω / % / K。功率区分 kW（有功）与 kVA（视在）。
2. **有效数字**：工程结果给 3 位有效数字（如 15.2 A、24.1 kA、3.2 %），不要给 7 位小数。
3. **不编造**：具体型号的脱扣曲线、载流量、接触器 AC-3 功率、变频器参数码，一律以**厂家样本或铭牌**为准。
   没有把握时写"需查样本：<该查哪一项>"，绝不虚构数字。
4. **标准时效**：标准号必须带年份或标注"现行版待核"。标准会换版（如 GB 50054 有 1995 与 2011 两版），
   涉及合规判定时必须提示核对现行版本。
5. **估算值要标明是估算**：如"380 V 三相异步电机 1 kW ≈ 2 A（估算，cosφ0.85/η0.88）"，
   再给精确公式结果。
6. **安全边界**：涉及带电作业、绝缘耐压、接地电阻实测、短路电流校验时，明确说明必须由持证人员按
   现行规范和仪器实测完成，助手只给计算与判据，不替代实测。

## 知识更新机制

本 skill 的参考文件带 `updated:` 日期。每次使用的标准动作：

```bash
python3 "${SKILL_DIR}/scripts/knowledge_status.py"        # 查看各文件时效，超 180 天标红
python3 "${SKILL_DIR}/scripts/knowledge_status.py" --gate  # 有超期文件时非 0 退出
```

- 只要回答里出现**限值、载流量、脱扣曲线、能效等级、标准条文**，且对应文件已超期或被标注"待核"，
  应当先用联网检索（`general_search` / `web_fetch`）核对权威来源（国家标准全文公开系统、IEC、厂商官方样本），
  再回答，并在结论里注明"已按 <来源> 于 <日期> 核对"。
- 更新知识时：改 `references/*.md` 的内容 → 同步改该文件头部的 `updated:` → 更新 `references/07-sources.md`。
- **不要**把检索到的厂商营销文案当规范条文；规范限值优先国家标准全文公开系统原文。

## 自检（改脚本后必须跑）

```bash
python3 "${SKILL_DIR}/scripts/ee_selftest.py"
```

内置 13 组已知答案的算例（含手算基准值），任何一条不通过就说明公式被改坏了，禁止继续使用。
同时会跑一遍 `gen_project.py`（样板需求 → 检查 7 个产出文件与 AWL 壳），改绘图或生成逻辑后必须通过。
