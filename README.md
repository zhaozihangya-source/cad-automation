# CAD Automation — 参数化 CAD 生成 + AutoCAD 自动化

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![CadQuery](https://img.shields.io/badge/CadQuery-2.x-1572B6)
![ezdxf](https://img.shields.io/badge/ezdxf-DXF-F7931E)
![AutoCAD](https://img.shields.io/badge/AutoCAD-CLI-E51050)
![License](https://img.shields.io/badge/License-MIT-3DA639)

> **TL;DR** — 用 JSON spec 参数化生成 CAD 模型（CadQuery），一键导出 **STEP / STL / SVG / DXF**，并提供 AutoCAD 命令行 harness 做后处理。把"画图"变成"写参数自动出图"。

Code-driven CAD: describe a part as a small JSON spec, get production CAD files in 4 formats — plus an AutoCAD-oriented CLI to post-process the DXF. Replaces manual drafting with reproducible, parametric generation.

---

## ✨ Highlights / 亮点

- **参数化建模引擎**（`generate.py`）：`box` / `plate` / `l_bracket` 等零件，支持孔位阵列、圆角(fillet)/倒角(chamfer)，带严格的 spec 校验（缺字段、非正数、互斥参数都会报错）。
- **多格式一键导出**：STEP（实体）/ STL（打印）/ SVG（预览）/ DXF（2D 投影，自动取顶面轮廓）。
- **AutoCAD harness**（`autocad_cli.py`）：对生成的 DXF 做 AutoCAD 侧自动化处理。
- **复杂场景示例**（`apartment_120sqm.py`）：脚本化生成 12m×10m **120㎡ 户型**概念图——墙体、门窗、房间地坪、家具、厨卫、阳台 → 2D 平面 DXF。

## Usage / 用法

```bash
pip install -r requirements.txt   # CadQuery + ezdxf

# 1) 参数化生成零件（JSON spec → STEP/STL/SVG/DXF）
python -m cad_automation.generate --spec specs/l_bracket.json --formats step stl svg dxf

# 2) 生成 120㎡ 户型平面 DXF
python -m cad_automation.apartment_120sqm

# 3) AutoCAD 侧后处理
python -m cad_automation.autocad_cli --help
```

JSON spec 示例：

```json
{ "kind": "l_bracket", "width": 60, "depth": 40, "height": 50,
  "base_thickness": 6, "wall_thickness": 6, "fillet_radius": 2,
  "hole_diameter": 5, "base_holes": [[-20, 0], [20, 0]] }
```

## Tech stack

`Python` · `CadQuery` · `ezdxf` · `AutoCAD CLI` · 参数化设计 / 多格式导出 / 校验

## Design notes

- 干净的工程实现：`dataclass`、类型标注、`SpecError` 集中校验、几何参数互斥检查。
- 缓存目录可配置（`XDG_CACHE_HOME`），适配受限运行环境。

## Author

**Zhao Zihang / 赵梓航** — automation · agentic tooling · CV.
