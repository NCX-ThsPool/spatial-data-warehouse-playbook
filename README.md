# 数据仓学习笔记 · 时空数据治理参考与研究资料

> **水印 · 仅供学习参考** ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
> 本文档为个人学习与研究笔记，所有场景、数据、字段与数字均为虚构或仿真示例，不对应任何真实项目、单位或数据。

**中文** ｜ [English](#english-version)

---

## 这是什么

这是我在学习**时空数据仓 / 国土空间「一张图」数据治理**方向时，自己查资料、画流程图、做仿真练习，一点点整理出来的学习笔记和练习产出。不是官方文档，也不是什么科班教材，就是一份**个人研究型参考材料**：

- 想弄明白「一个城市的数据家底怎么数清楚」——于是有了三表模型、五级目录、三级编码的笔记（`02`）；
- 想弄清「汇交标准和建库标准到底怎么编、怎么对账」——整理了匹对工序和版式规格（`03`）；
- 对数据分级分类和安全管控感兴趣——把两套体系、4×10 管控表做成速查表（`04`）；
- 想走通「数据从交上来、到入仓、到门户可见」的全流程——推演了 13 步闭环、画了演练手册（`05`、`08`）；
- 对门户图层配置和 SLD 样式好奇——把踩坑和思路写成笔记（`06`）；
- 想练技术方案写作——拆了三类文档的结构（`07`）；
- 把公开资料里关于「一张图」的内容做了摘录和归纳（`09`）；
- 顺手写了两个小工具练手：字段清单导出、矢量合规检查（`tools/`）。
- 最后把做这些事时总结的通用工作习惯写成了 `10`。

一句话：**把分散的方法学着串起来，写成自己看得懂、别人也能参考的笔记。** 欢迎交流、指正；如有不对之处，以你手头的正式文件和规范为准。

## 目录

| 路径 | 内容 |
|---|---|
| `docs/01-总览与十条经验.md` | 学习路线总览、口径纪律、十条可迁移的经验 |
| `docs/02-数据资源目录与台账治理.md` | 三表模型、五级目录、三级编码、台账字段、五条校验、Excel 坑 |
| `docs/03-汇交标准与建库标准编写.md` | 标准两层结构、标准⇄台账 100% 匹对工序、版式规格、Word 坑 |
| `docs/04-数据分级分类与安全管控.md` | 数据安全 vs 保密两套体系、四级别、4×10 管控总表、方案写法 |
| `docs/05-入仓流程与核查工具.md` | 13 步入仓闭环、三条不合格路径、源头盘点、字段匹配、合规检查 |
| `docs/06-门户图层与SLD配置.md` | iframe 目录采集、部标配色对齐、SLD 批量生成挂接、目录调整、服务巡检 |
| `docs/07-技术方案与投标写作.md` | 方案 / 专项方案 / 投标文件三类写法、结构模板、写作原则 |
| `docs/08-入仓操作演练手册.md` | 模拟演练：两个库、汇交单、核查、入库、同步、三表、门户、发布 |
| `docs/09-“一张图”公开资料学习笔记.md` | 公开政策背景、五类数据、通用门户功能分区、术语 |
| `docs/10-通用工作方法与沟通心法.md` | 判断题变选择题、口径纪律、版本化交付、留痕、工具化取舍 |
| `templates/` | 汇交单模板、校核检查处理台账模板、入仓验收清单 |
| `tools/field-export/` | 图层字段清单导出工具（FileGDB / Shapefile → CSV） |
| `tools/vector-compliance-check/` | 矢量数据合规检查工具（坐标系 + 字段合规，输出 Excel / CSV 报告） |

## 适合谁看

- 想入门 **时空数据仓 / 数据治理 / 数据资源目录** 的同学；
- 在学 **数据规范、建库标准、分级分类方案** 怎么写的人；
- 做 **GIS 数据整理、质量核查、门户图层配置** 的练习者；
- 对 **技术方案、投标文件** 写作感兴趣的人；
- 跟我一样，喜欢先把一件事的方法弄明白再动手的人。

## 怎么用

1. 先看 `docs/01` 有个全景印象，再挑感兴趣的专题跳读；
2. `02`—`07` 是同类方法的整理，可直接按你的项目情况改造；
3. `08`、`09` 是仿真演练与公开资料笔记，仅帮助理解流程；
4. 工具使用前先看各自 `README.md` 的「配置」一节，把占位参数改掉。

## 说明与免责声明（请先读）

- 本仓库是**个人学习笔记与研究资料**，不是任何单位的官方材料，不代表任何单位或项目立场；
- 文中的场景、数据、单位称谓、人员、时间、数量全部是**虚构或仿真示例**，用于说明方法，请勿当作真实信息引用；
- `docs/09` 内容来自公开政策文件与公开行业资料的摘录、归纳与个人理解，如有偏差以原文件为准；
- 工具代码里的地方坐标系参数等均为**占位示例**，使用前请按代码注释改成你自己的实际参数；代码按「现状」提供，不保证适用于生产环境；
- 本仓库不包含、也不应被理解为披露了任何非公开数据或内部资料；
- 欢迎交流学习心得、提 Issue 或 PR；引用请保留水印与出处，**仅供学习参考，请勿用于商业用途**。

## 水印约定

本仓库文档正文开头与结尾均带有水印行：

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用

工具代码文件头部同样带 `# 水印：仅供学习参考` 注释。转载或引用时请保留。

## 许可

- `docs/`、`templates/`、根目录文档：**CC BY-NC-SA 4.0**（署名 - 非商业性使用 - 相同方式共享）
- `tools/` 下代码：**MIT**

---

<a id="english-version"></a>

# Spatial Data Warehouse Study Notes — Reference & Research Material

> **WATERMARK · FOR STUDY REFERENCE ONLY** | Personal research notes · Fictional/simulated cases · Non-commercial use only
> This is a personal learning and research notebook. All scenarios, figures, field names and numbers are fictional or simulated examples, and do not correspond to any real project, organization or dataset.

---

## What this is

These are my personal study notes, diagrams and exercise outputs while **learning about spatio-temporal data warehouses and "One Map" (一张图) geospatial data governance** on my own. They are not official documentation or a formal textbook — just a personal, research-style reference:

- Curious about "how to count a city's data assets clearly" → notes on the three-table model, five-level catalog and three-level coding (`02`);
- Wondering "how submission standards and database-building standards are written and reconciled" → a matching procedure and formatting specs (`03`);
- Interested in data classification and security controls → a cheat sheet of the two frameworks and a 4×10 control matrix (`04`);
- Wanting to trace the full path "from data submission to warehouse entry to portal visibility" → a 13-step loop and a simulated drill manual (`05`, `08`);
- Curious about portal layer configuration and SLD styling → notes on pitfalls and approaches (`06`);
- Practicing technical proposal writing → structures of three document types (`07`);
- Summarizing public materials about the "One Map" initiative (`09`);
- Writing two small practice tools: a field-list exporter and a vector compliance checker (`tools/`).
- And a note on general working habits distilled from all of the above (`10`).

In one sentence: **connecting scattered methods into notes I can understand — and others may find useful.** Feedback and corrections are welcome; where anything conflicts with your official documents and standards, those prevail.

## Contents

| Path | What's inside |
|---|---|
| `docs/01` | Study roadmap, "caliber" discipline, ten transferable lessons |
| `docs/02` | Three-table model, five-level catalog, three-level codes, ledger fields, five checks, Excel pitfalls |
| `docs/03` | Two layers of standards, standard⇄ledger 100% reconciliation, formatting specs, Word pitfalls |
| `docs/04` | Data-security vs. secrecy frameworks, four levels, 4×10 control matrix, how to draft the scheme |
| `docs/05` | 13-step warehouse-entry loop, three non-conformance paths, source inventory, field matching, compliance checks |
| `docs/06` | iframe catalog capture, palette alignment, SLD generation & binding, catalog restructuring, service inspection |
| `docs/07` | Three kinds of documents (proposal / special proposal / bid), structures, writing principles |
| `docs/08` | Simulated drill manual: two repositories, submission form, checks, loading, sync, three tables, portal, publishing |
| `docs/09` | Public-information study notes: policy background, five data categories, common portal zones, glossary |
| `docs/10` | Working methods & communication: turn yes/no into choices, versioned delivery, traceability, tooling trade-offs |
| `templates/` | Submission form, QA ledger template, warehouse-entry acceptance checklist |
| `tools/field-export/` | Layer field-list exporter (FileGDB / Shapefile → CSV) |
| `tools/vector-compliance-check/` | Vector compliance checker (CRS + field checks, Excel / CSV reports) |

## Who it's for

- Anyone starting out with **spatio-temporal data warehouses / data governance / data catalogs**;
- People learning how to write **data standards, database standards, classification & control schemes**;
- Learners doing **GIS data preparation, quality checks, portal layer configuration**;
- Anyone interested in **technical proposals and bid documents**;
- People like me who prefer to understand the method before getting hands-on.

## How to use

1. Skim `docs/01` for the big picture, then jump to topics of interest;
2. `02`–`07` are organized methods — adapt them to your own context;
3. `08` and `09` are a simulated drill and public-information notes, meant to aid understanding only;
4. Before using the tools, read the "Configuration" section in each `README.md` and replace placeholder parameters.

## Notes & Disclaimer (please read first)

- This repository is **personal study notes and research material** — not official documentation of any organization, and it does not represent the views of any organization or project;
- All scenarios, data, unit names, people, dates and numbers are **fictional or simulated examples** for illustrating methods; do not cite them as facts;
- `docs/09` is excerpted and summarized from public policy documents and public industry materials, with personal interpretation; where in doubt, the original documents prevail;
- Local coordinate-system parameters and similar values in the tool code are **placeholder examples** — change them to your own settings before use. Code is provided "as is", with no guarantee of production fitness;
- This repository contains — and should not be read as disclosing — any non-public data or internal materials;
- Feel free to open Issues or PRs to discuss and improve. When quoting, please keep the watermark and attribution. **For study reference only; no commercial use.**

## Watermark convention

Every document starts and ends with a watermark line:

> WATERMARK · FOR STUDY REFERENCE ONLY | Personal research notes · Fictional cases · Non-commercial use only

Source files of the tools also carry a `# 水印：仅供学习参考` header comment. Please keep them when reusing.

## License

- Documents under `docs/`, `templates/` and the root: **CC BY-NC-SA 4.0**
- Code under `tools/`: **MIT**
