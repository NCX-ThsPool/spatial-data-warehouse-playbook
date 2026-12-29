# Spatial Data Warehouse Study Notes

> **Study notes · geospatial data governance · "One Map" reference & research**

[![Docs](https://img.shields.io/badge/docs-12%20notes-blue.svg)](docs/)
[![Python](https://img.shields.io/badge/python-3.8%2B-yellow.svg)](tools/)
[![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0%20%2F%20MIT-lightgrey.svg)](#-license)
[![Status](https://img.shields.io/badge/status-study%20reference%20only-orange.svg)](#-disclaimer--watermark)

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用

**English** ｜ [中文版](#中文版)

---

## 📖 About

A set of **personal study notes and practice tools** around spatio-temporal data warehouses and geospatial data governance. It is organised as a **stage-by-stage problem chain** rather than a glossary: every note starts from the problem left by the previous stage, explains *why* this step is needed, *what* it produces, and *what new question* it raises next.

The whole process and all data sources described here are **unofficial**: they come from the author's own reading, discussion and simulated exercises, and are shared for study and reference only. Anyone who refers to or reuses this material does so **at their own risk**.

> **This is NOT an official document.** All scenarios, figures, field names and numbers are fictional or simulated examples used to explain methods.

### What's inside

- A **stage-based reading roadmap** (`docs/00`)
- 10 topic notes covering the full data lifecycle: catalog & ledger → submission/database standards → classification & security → warehouse-entry loop → portal layers & SLD → proposal/bid writing, plus background, working methods and a simulated drill
- 3 reusable **templates** (submission form, QA ledger, acceptance checklist)
- 2 zero-dependency Python **practice tools** (layer field exporter; vector compliance checker)
- A verified **reference list** with DOIs / official URLs (`docs/11`)

---

## 🗺️ Learning Roadmap

```
 ┌─────────────────────────┐
 │  Background (docs/09)   │  What is "One Map"? (public-info notes)
 └────────────┬────────────┘
              ▼
 ┌──────────────────────────────────────────────────────────────────────┐
 │ Stage 1 · Know the assets      docs/02  catalog, three-table model   │
 │ Stage 2 · Set the rules        docs/03  submission & database std.   │
 │ Stage 3 · Draw the boundary    docs/04  classification & security    │
 │ Stage 4 · Build the pipeline   docs/05  warehouse-entry loop + tools │
 │ Stage 5 · Serve the user       docs/06  portal layers & SLD          │
 │ Stage 6 · Speak to the public  docs/07  proposals & bid writing      │
 │ Drill   · Hands-on practice    docs/08  simulated entry drill        │
 │ Across  · Working methods      docs/10  communication & discipline   │
 │ Support · Literature           docs/11  references & further reading │
 └──────────────────────────────────────────────────────────────────────┘
```

| Stage | Core question | Notes | Why it matters | Leads to |
|---|---|---|---|---|
| 1 | How many datasets exist? Who owns them? | `02` | Without an asset ledger, standards & security have no object | Stage 2 |
| 2 | What counts as a "qualified" submission? | `03` | Inconsistent formats make ingest and sharing impossible | Stage 3 |
| 3 | Who can see / share / store / keep what? | `04` | Either over-sharing or zero-sharing; compliance risk | Stage 4 |
| 4 | What gates does a batch pass through? | `05`, `08` | Ad-hoc process causes rework and no traceability | Stage 5 |
| 5 | How does it appear on the portal correctly? | `06` | Data in the warehouse but invisible = zero value to users | Stage 6 |
| 6 | How to explain value, win projects & bids? | `07` | Work done ≠ value recognized | Back to Stage 1 |

---

## 📂 Repository Structure

```text
spatial-data-warehouse-study-notes/
├── README.md                              # bilingual overview (EN first)
├── LICENSE                                # CC BY-NC-SA 4.0 (docs) + MIT (tools)
├── docs/
│   ├── 00-学习路线图.md                    # roadmap: the problem chain
│   ├── 01-全景与问题域.md                   # why a data warehouse exists
│   ├── 02-阶段一-数据资源目录与台账治理.md    # catalog, 3-table model, codes
│   ├── 03-阶段二-汇交标准与建库标准.md        # standards & reconciliation
│   ├── 04-阶段三-数据分级分类与安全管控.md    # classification & controls
│   ├── 05-阶段四-入仓闭环与核查工具.md        # 13-step loop & tooling
│   ├── 06-阶段五-门户图层与SLD配置.md         # portal layers & SLD
│   ├── 07-阶段六-技术方案与投标写作.md        # proposals & bids
│   ├── 08-演练手册-入仓操作模拟.md            # simulated drill manual
│   ├── 09-背景资料-一张图公开资料学习笔记.md  # public-info background notes
│   ├── 10-贯穿全程-工作方法.md               # communication & discipline
│   └── 11-参考文献与拓展阅读.md               # references & further reading
├── templates/
│   ├── 汇交单模板.md                       # submission form template
│   ├── 数据校核检查处理台账模板.csv          # QA ledger template
│   └── 入仓验收清单.md                      # acceptance checklist
└── tools/
    ├── LICENSE                            # MIT
    ├── field-export/                      # layer field-list exporter
    │   ├── README.md
    │   ├── field_export.py
    │   ├── gdb_reader.py
    │   └── shp_reader.py
    └── vector-compliance-check/           # vector compliance checker
        ├── README.md
        ├── check_vectors.py
        ├── crs.py                         # ← local CRS config lives here
        ├── field_rules.py
        ├── gdb_reader.py
        ├── shp_reader.py
        └── report.py
```

---

## 📚 Notes Index

| # | Note | What you'll learn |
|---|---|---|
| 00 | [学习路线图](docs/00-学习路线图.md) | Problem chain across stages; three reading paths |
| 01 | [全景与问题域](docs/01-全景与问题域.md) | Four pain points, seven workstreams, calibrated-number discipline, ten transferable lessons |
| 02 | [Stage 1 · Catalog & Ledger](docs/02-阶段一-数据资源目录与台账治理.md) | Three-table model, five-level catalog, 12/15/18-digit codes, five checks, Excel pitfalls |
| 03 | [Stage 2 · Standards](docs/03-阶段二-汇交标准与建库标准.md) | Two-layer standards, 100% standard⇄ledger reconciliation, formatting specs, Word pitfalls |
| 04 | [Stage 3 · Classification & Security](docs/04-阶段三-数据分级分类与安全管控.md) | Data-security vs. secrecy frameworks, four levels, 4×10 control matrix |
| 05 | [Stage 4 · Ingest Loop & Tools](docs/05-阶段四-入仓闭环与核查工具.md) | 13-step loop, three non-conformance paths, field matching, compliance checker |
| 06 | [Stage 5 · Portal & SLD](docs/06-阶段五-门户图层与SLD配置.md) | iframe catalog capture, palette alignment, SLD binding, service inspection |
| 07 | [Stage 6 · Proposals & Bids](docs/07-阶段六-技术方案与投标写作.md) | Three document types, structures, writing principles, common pitfalls |
| 08 | [Drill Manual](docs/08-演练手册-入仓操作模拟.md) | End-to-end simulated warehouse-entry walkthrough |
| 09 | [Background Notes](docs/09-背景资料-一张图公开资料学习笔记.md) | Public-info notes on "One Map": five data categories, portal zones, glossary |
| 10 | [Working Methods](docs/10-贯穿全程-工作方法.md) | Turn yes/no into choices, caliber discipline, traceability, versioned delivery |
| 11 | [References & Further Reading](docs/11-参考文献与拓展阅读.md) | 30 verified references (papers, standards, laws) with DOIs / official links |

---

## 🧰 Tools

Both tools use **Python standard library only** (no ArcGIS / GDAL needed); `--no-xlsx` mode needs no third-party packages at all.

### 1. `field-export` — layer field-list exporter

Export every field (name, alias, type, length, nullable…) of all layers in FileGDB (`.gdb`) and Shapefile (`.shp`) to CSV — for building data dictionaries and field mapping.

```bash
python tools/field-export/field_export.py D:\data\result.gdb D:\data\boundary.shp -o D:\out\fields.csv
```

### 2. `vector-compliance-check` — vector compliance checker

Recursively scans `.gdb` / `.shp`, checks **coordinate reference system** and **field quality** (garbled text, CN/EN alias pairing, naming rules, semantic dictionary), and outputs an Excel report + 4 CSVs with a per-layer verdict (`pass / needs attention / fail`).

```bash
# xlsx report requires openpyxl; add --no-xlsx for CSV-only
python tools/vector-compliance-check/check_vectors.py D:\data -o D:\out
python tools/vector-compliance-check/check_vectors.py D:\data\a.gdb D:\data\b.shp -o D:\out --no-xlsx
```

> ⚠️ **Before use**, open `tools/vector-compliance-check/crs.py` and replace the placeholder local-CRS parameters (`LOCAL_CRS_*`) with your own. The defaults are examples, not real parameters.
>
> Generated reports carry a watermark line (`spatial-data-warehouse-study-notes`, author `NCX-ThsPool`) and write a `水印声明.txt` sidecar into the output folder.

---

## 📚 References & Further Reading

`docs/11` lists **30 real, searchable references** (papers with DOIs, ISO/OGC standards, Chinese national standards, laws), grouped by theme: data governance, data quality & metadata, data warehousing & spatio-temporal data, SDI/GIS standards, and security/compliance. Each entry states *why it is worth reading* and which note it supports.

Quick sample:

- Khatri & Brown (2010), *Designing Data Governance*, CACM — DOI `10.1145/1629175.1629210`
- Wang & Strong (1996), *Beyond Accuracy: What Data Quality Means to Data Consumers*, JMIS — DOI `10.1080/07421222.1996.11518099`
- Batini et al. (2009), *Methodologies for data quality assessment and improvement*, ACM CSUR — DOI `10.1145/1541880.1541883`
- Wilkinson et al. (2016), *The FAIR Guiding Principles…*, Scientific Data — DOI `10.1038/sdata.2016.18`
- ISO 19115-1:2014, ISO 19157-1:2023, ISO 19111:2019; OGC WMS 1.3.0 / WMTS 1.0.0 / SLD 1.1.0
- GB/T 43697-2024, GB/T 24356-2023, GB/T 13923-2022

A self-check method for verifying every reference (DOI resolver, Crossref, ISO/OGC pages, national standard portal) is included at the end of `docs/11`.

---

## 🚀 Quick Start

```bash
git clone https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes.git
cd spatial-data-warehouse-study-notes

# 1) read the roadmap (5 min)
#    docs/00-学习路线图.md
# 2) pick a track
#    beginner : 09 → 01 → 10
#    hands-on : 02 → 03 → 04 → 05 → 08
#    research : 02 → 05 → 11 (+ original papers)
# 3) run a tool (optional)
python tools/vector-compliance-check/check_vectors.py --help || \
python tools/vector-compliance-check/check_vectors.py <your-data-dir> --no-xlsx
```

---

## ⚠️ Disclaimer & Watermark

- **Unofficial**: These are personal study notes and research material, not official documents of any organisation; nothing here represents the view of any organisation or project.
- **Fictional cases**: All scenarios, numbers, field names, dates and unit names are **fictional or simulated** for method illustration. Do not cite them as facts.
- **“One Map” background notes**: `docs/09` is compiled from public policy statements and public industry materials with personal interpretation; where in doubt, official documents prevail.
- **Data sources / process**: the entire process and data sources are unofficial and derived from the author's own study and discussion. **Use at your own risk.** The author accepts no liability for any loss arising from reference to or reliance on this material.
- **Placeholder parameters**: local CRS parameters etc. in the tool code are placeholders. Verify before any real use. Code is provided “as is”, without warranty of any kind.
- **Watermark**: every note begins and ends with a visible watermark line; every source file carries a banner comment with project, author (`NCX-ThsPool`), repository URL and disclaimer; generated reports embed the same watermark. **Please keep them when quoting or reusing.**

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用

---

## 🤝 Contributing

Feedback, corrections and PRs are welcome:

1. Point out factual errors or broken references (with the correct DOI / official link).
2. Suggest clearer stage transitions or diagrams in `docs/`.
3. Improve the two practice tools (issues / PRs).
4. Add reading notes from your own study of the referenced papers.

> By contributing you agree that your contribution is licensed under the same terms as this repository.

---

## 📄 License

- Documents (`docs/`, `templates/`, root docs): **CC BY-NC-SA 4.0** — attribution, non-commercial, share-alike.
- Code under `tools/`: **MIT** (see `tools/LICENSE`).

---

## 🙏 Acknowledgements

- All authors of the referenced papers, standards bodies (ISO/TC 211, OGC, SAC/TC), and the open-source community behind Python, GeoServer, PostGIS, QGIS and GDAL.
- Anyone who discussed these methods with the author during study.

---

<a id="中文版"></a>

# 数据仓学习笔记 · 时空数据治理参考与研究资料

> **学习笔记 · 时空数据治理 · 「一张图」参考与研究**

[![Docs](https://img.shields.io/badge/docs-12%20notes-blue.svg)](docs/)
[![Python](https://img.shields.io/badge/python-3.8%2B-yellow.svg)](tools/)
[![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0%20%2F%20MIT-lightgrey.svg)](#-许可证)

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用

[English](#spatial-data-warehouse-study-notes) ｜ **中文**

---

## 📖 这是什么

这是一份围绕**时空数据仓与地理空间数据治理**的**个人学习笔记与练习工具**。它不是名词手册，而是按**阶段式问题链**组织：每一篇都从上一阶段留下的问题出发，讲清楚**为什么必须做这一步、做完得到什么、又会引出什么新问题**。

整套流程与数据来源均为**非官方**内容：来自作者自己的阅读、讨论与仿真练习，仅供学习参考；**擅自参考、照搬或用于实际项目，后果自负**。

> **这不是任何单位的官方文件。** 文中所有场景、数字、字段名、单位名均为说明方法而构造的虚构 / 仿真示例。

### 包含什么

- 一份**阶段式学习路线图**（`docs/00`）
- 10 篇专题笔记，覆盖数据全生命周期：目录台账 → 汇交/建库标准 → 分级分类与安全 → 入仓闭环 → 门户图层与 SLD → 方案与投标，另含背景资料、工作方法与模拟演练
- 3 个可复用的**模板**（汇交单、校核台账、入仓验收清单）
- 2 个零依赖 Python **练习工具**（图层字段导出、矢量合规检查）
- 一份经过核对的**参考文献清单**（含 DOI / 官方链接，`docs/11`）

---

## 🗺️ 学习路线

```
 ┌─────────────────────────┐
 │  背景资料 (docs/09)      │  什么是「一张图」？（公开资料学习笔记）
 └────────────┬────────────┘
               ▼
 ┌──────────────────────────────────────────────────────────────────────┐
 │ 阶段一 · 摸清家底      docs/02  目录台账、三表模型、三级编码         │
 │ 阶段二 · 立下规矩      docs/03  汇交标准与建库标准、标准⇄台账匹对     │
 │ 阶段三 · 划定边界      docs/04  分级分类与安全管控                   │
 │ 阶段四 · 打通流程      docs/05  入仓闭环、三项不合格路径与核查工具     │
 │ 阶段五 · 面向用户      docs/06  门户图层与 SLD 配置                  │
 │ 阶段六 · 对外表达      docs/07  技术方案与投标写作                   │
 │ 演练     · 动手练习    docs/08  入仓操作模拟演练                     │
 │ 贯穿     · 做事方法    docs/10  沟通、口径、留痕与工具化              │
 │ 支撑     · 文献线索    docs/11  参考文献与拓展阅读                   │
 └──────────────────────────────────────────────────────────────────────┘
```

| 阶段 | 要回答的问题 | 笔记 | 为什么重要 | 引向 |
|---|---|---|---|---|
| 一 | 全局有多少数据？谁的责任？ | `02` | 没有家底台账，标准和分级都失去对象 | 阶段二 |
| 二 | 交上来的数据长什么样才算合格？ | `03` | 各交各的，入库与共享无从比对 | 阶段三 |
| 三 | 谁能看 / 能给谁 / 能存哪 / 能留多久？ | `04` | 要么不敢共享、要么越界开放 | 阶段四 |
| 四 | 一批数据从处室到平台要过哪些关？ | `05`、`08` | 流程靠人盯会返工、无留痕 | 阶段五 |
| 五 | 数据进了库，门户上怎么看得见、看得对？ | `06` | 库里有的门户看不到，等于没做 | 阶段六 |
| 六 | 为什么建、建什么、凭什么给你干？ | `07` | 干了活讲不清价值，拿不到立项与预算 | 回到阶段一 |

---

## 📂 目录结构

```text
spatial-data-warehouse-study-notes/
├── README.md                              # 本文件（英文在前，中文在后）
├── LICENSE                                # 文档 CC BY-NC-SA 4.0 + 代码 MIT
├── docs/
│   ├── 00-学习路线图.md                    # 阶段式问题链
│   ├── 01-全景与问题域.md                   # 数据仓为什么存在
│   ├── 02-阶段一-数据资源目录与台账治理.md    # 三表模型、五级目录、三级编码
│   ├── 03-阶段二-汇交标准与建库标准.md        # 两层标准、100% 匹对、版式规格
│   ├── 04-阶段三-数据分级分类与安全管控.md    # 两套体系、4×10 管控表
│   ├── 05-阶段四-入仓闭环与核查工具.md        # 13 步闭环、三条不合格路径
│   ├── 06-阶段五-门户图层与SLD配置.md         # 目录采集、配色对齐、SLD 挂接
│   ├── 07-阶段六-技术方案与投标写作.md        # 三类文档结构与写法
│   ├── 08-演练手册-入仓操作模拟.md            # 模拟入仓全流程演练
│   ├── 09-背景资料-一张图公开资料学习笔记.md  # 公开资料学习笔记
│   ├── 10-贯穿全程-工作方法.md               # 沟通、口径、留痕与工具化
│   └── 11-参考文献与拓展阅读.md               # 30 篇可检索文献 + 核对方法
├── templates/
│   ├── 汇交单模板.md
│   ├── 数据校核检查处理台账模板.csv
│   └── 入仓验收清单.md
└── tools/
    ├── LICENSE                            # MIT
    ├── field-export/                      # 图层字段清单导出
    │   ├── README.md
    │   ├── field_export.py
    │   ├── gdb_reader.py
    │   └── shp_reader.py
    └── vector-compliance-check/           # 矢量数据合规检查
        ├── README.md
        ├── check_vectors.py
        ├── crs.py                         # ← 地方坐标系配置在文件顶部
        ├── field_rules.py
        ├── gdb_reader.py
        ├── shp_reader.py
        └── report.py
```

---

## 📚 笔记索引

| # | 笔记 | 你会读到什么 |
|---|---|---|
| 00 | [学习路线图](docs/00-学习路线图.md) | 阶段问题链；三条推荐阅读路径 |
| 01 | [全景与问题域](docs/01-全景与问题域.md) | 四个困境、七条战线、口径纪律、十条可迁移经验 |
| 02 | [阶段一 · 目录与台账](docs/02-阶段一-数据资源目录与台账治理.md) | 三表模型、五级目录、12/15/18 位编码、五条校验、Excel 坑 |
| 03 | [阶段二 · 标准编写](docs/03-阶段二-汇交标准与建库标准.md) | 两层标准、标准⇄台账 100% 匹对、版式规格、Word 坑 |
| 04 | [阶段三 · 分级与安全](docs/04-阶段三-数据分级分类与安全管控.md) | 数据安全 vs 保密两套体系、四级别、4×10 管控总表 |
| 05 | [阶段四 · 入仓闭环与工具](docs/05-阶段四-入仓闭环与核查工具.md) | 13 步闭环、三条不合格路径、字段匹配、合规检查工具 |
| 06 | [阶段五 · 门户与 SLD](docs/06-阶段五-门户图层与SLD配置.md) | iframe 目录采集、配色对齐、SLD 批量挂接、服务巡检 |
| 07 | [阶段六 · 方案与投标](docs/07-阶段六-技术方案与投标写作.md) | 三类文档写法、结构模板、通用写作原则、常见坑 |
| 08 | [演练手册](docs/08-演练手册-入仓操作模拟.md) | 从收材料到门户可见的模拟全流程 |
| 09 | [背景资料](docs/09-背景资料-一张图公开资料学习笔记.md) | 「一张图」公开资料笔记：五类数据、通用门户分区、术语 |
| 10 | [工作方法](docs/10-贯穿全程-工作方法.md) | 判断题变选择题、口径纪律、版本化交付、留痕、工具化 |
| 11 | [参考文献](docs/11-参考文献与拓展阅读.md) | 30 篇真实可检索文献（论文 / 标准 / 法规），含 DOI 与官方链接 |

---

## 🧰 配套工具

两个工具都**只用 Python 标准库**（不依赖 ArcGIS / GDAL）；`--no-xlsx` 模式无需任何第三方包。

### 1. `field-export` · 图层字段清单导出

把 FileGDB（`.gdb`）和 Shapefile（`.shp`）里所有图层的字段名称、别名、类型、长度等导出为 CSV，用于编数据字典、字段对照。

```bash
python tools/field-export/field_export.py D:\data\result.gdb D:\data\boundary.shp -o D:\out\fields.csv
```

### 2. `vector-compliance-check` · 矢量数据合规检查

递归扫描 `.gdb` / `.shp`，检查**坐标系**与**字段质量**（乱码、中英文别名、命名规范、语义词典），输出 Excel 报告 + 4 张 CSV，并逐图层给出「通过 / 需关注 / 不通过」结论。

```bash
# 生成 xlsx 需安装 openpyxl；加 --no-xlsx 只出 CSV
python tools/vector-compliance-check/check_vectors.py D:\data -o D:\out
python tools/vector-compliance-check/check_vectors.py D:\data\a.gdb D:\data\b.shp -o D:\out --no-xlsx
```

> ⚠️ **使用前**请打开 `tools/vector-compliance-check/crs.py`，把顶部 `LOCAL_CRS_*` 占位参数改成你自己的地方坐标系参数（默认值仅为示例）。
>
> 生成的结果自带水印标识（`spatial-data-warehouse-study-notes`，作者 `NCX-ThsPool`），并在输出目录写一份 `水印声明.txt`。

---

## 📚 参考文献与拓展阅读

`docs/11` 列出 **30 篇真实、可检索的文献**（含 DOI 的论文、ISO / OGC 标准、国家标准、法律法规），按主题分组：数据治理、数据质量与元数据、数据仓库与时空数据、空间数据基础设施与 GIS 标准、数据安全与合规。每条都注明「为什么值得读 / 对应哪篇笔记」。

示例：

- Khatri & Brown (2010), *Designing Data Governance*, CACM — DOI `10.1145/1629175.1629210`
- Wang & Strong (1996), *Beyond Accuracy...*, JMIS — DOI `10.1080/07421222.1996.11518099`
- Batini et al. (2009), *Methodologies for data quality assessment and improvement*, ACM CSUR — DOI `10.1145/1541880.1541883`
- Wilkinson et al. (2016), *The FAIR Guiding Principles…*, Scientific Data — DOI `10.1038/sdata.2016.18`
- ISO 19115-1:2014、ISO 19157-1:2023、ISO 19111:2019；OGC WMS 1.3.0 / WMTS 1.0.0 / SLD 1.1.0
- GB/T 43697-2024、GB/T 24356-2023、GB/T 13923-2022

文末附有**自查方法**：DOI 解析、Crossref API、ISO/OGC 官网、国家标准全文公开系统、中国人大网。

---

## 🚀 快速开始

```bash
git clone https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes.git
cd spatial-data-warehouse-study-notes

# 1) 先看路线图（约 5 分钟）
#    docs/00-学习路线图.md
# 2) 按目的选一条路径
#    入门了解：09 → 01 → 10
#    准备动手：02 → 03 → 04 → 05 → 08
#    深入/研究：02 → 05 → 11（配合文献读原文）
# 3) 试跑工具（可选）
python tools/vector-compliance-check/check_vectors.py <你的数据目录> --no-xlsx
```

---

## ⚠️ 免责声明与水印

- **非官方**：本仓库是**个人学习笔记与研究资料**，不是任何单位的官方材料，不代表任何单位或项目立场；
- **虚构示例**：文中场景、数字、字段名、日期、单位称谓全部是**虚构或仿真示例**，用于说明方法，请勿当作真实信息引用；
- **背景资料**：`docs/09` 内容摘录、归纳自公开政策表述与公开行业资料，加入个人理解；如有偏差以正式文件为准；
- **流程与数据来源**：整套流程与数据来源均为非官方内容，来自个人学习、讨论与仿真推演。**擅自参考、照搬或用于实际项目，后果自负**；作者不对因参考或依赖本材料而产生的任何损失负责；
- **占位参数**：工具代码中的地方坐标系参数等均为占位示例，正式使用前请自行核实；代码按「现状」提供，不构成任何明示或暗示担保；
- **水印**：每篇笔记开头与结尾都有可见水印行；所有源码文件头部带项目、作者（`NCX-ThsPool`）、仓库地址与声明横幅；工具生成的结果文件内嵌水印标识。**引用或再分发时请保留。**

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用

---

## 🤝 如何贡献

欢迎交流与指正：

1. 指出事实错误或失效链接（请附正确 DOI / 官方链接）；
2. 建议把 `docs/` 的阶段过渡、示意图画得更清楚；
3. 改进 `tools/` 下两个练习工具（Issue / PR）；
4. 补充你读参考文献的读书笔记。

> 提交贡献即视为同意以本仓库相同许可发布。

---

## 📄 许可证

- 文档（`docs/`、`templates/`、根目录文档）：**CC BY-NC-SA 4.0**（署名 — 非商业性使用 — 相同方式共享）
- `tools/` 下代码：**MIT**（见 `tools/LICENSE`）

---

## 🙏 致谢

- 感谢 `docs/11` 中所列论文的作者、标准组织（ISO/TC 211、OGC 及国内标准化技术委员会）以及 Python、GeoServer、PostGIS、QGIS、GDAL 等开源社区；
- 感谢在学习过程中与作者讨论过这些方法的人。

---

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用 ｜ 转载请注明出处
