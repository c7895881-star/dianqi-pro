# dianqi-pro

面向豆包技能库的工业电气与低压配电专业技能。输入电机、供电和控制需求，可生成选型计算书、BOM、I/O 表、S7-200 AWL、S7-1200/1500 SCL，以及带 GB/T 4728 风格符号的主回路、控制回路和星三角接线图（SVG + PNG）。

## 能力

- 断路器、接触器、热继电器、导线截面等选型与计算
- 直接启动、正反转、星三角及组合控制
- 电压降、短路电流、启动压降、负荷、变压器与无功补偿计算
- 主回路、控制回路、星三角整页大样绘制
- S7-200 AWL 与 S7-1200/1500 SCL 程序生成
- 生成结果静态安全审查与已知答案自检
- 可选：结合 `cad-operations-skill` 输出高压主接线 DXF/SVG/PDF/PNG

## 安装到豆包技能库

将整个目录放至技能库，并确保目录名为 `dianqi-pro`、`SKILL.md` 位于该目录根部。常见位置：

- Linux/macOS：`~/.doubao/agent_mode/workspace/.user_skills/dianqi-pro`
- Windows：`<用户目录>/Doubao/skills/dianqi-pro`

重新打开对话后，可直接提出需求，例如：

> 两台电机：M1 为 11 kW 星三角，M2 为 3 kW 正反转，380 V 供电，生成图纸、计算书、BOM 和 PLC 程序。

## 命令行使用

```bash
python3 scripts/gen_project.py templates/electric-req.json -o output
python3 scripts/ee_review.py output
python3 scripts/ee_selftest.py
```

PNG 转换需要 `cairosvg`。高压主接线为可选功能，另需 `ezdxf` 和同一技能库中的 [`XiaoGuai23/cad-operations-skill`](https://github.com/XiaoGuai23/cad-operations-skill)：

```bash
python3 -m pip install cairosvg ezdxf
python3 scripts/ee_sld.py spec.json -o sld-output --stem main_sld
```

主接线需求格式见 `references/12-main-sld.md`。未安装可选引擎时，低压电机控制图和程序生成不受影响。

## 目录

- `SKILL.md`：技能路由、工作流程与交付规则
- `references/`：元件、控制电路、计算、标准、故障排查等参考资料
- `scripts/`：计算、绘图、项目生成、安全审查与自检脚本
- `templates/`：需求 JSON 模板

## 安全与准确性

本技能用于方案设计、计算辅助和施工交底，不替代持证人员的设计审核、现场实测与验收。具体器件参数以厂家样本和铭牌为准；标准限值须核对现行原文。存在静态审查“必须改”项时不得交付。

## 许可证

MIT，见 [LICENSE](LICENSE)。可选主接线引擎属于独立第三方项目，遵循其自身许可证。
