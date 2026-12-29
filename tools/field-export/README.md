# 图层字段清单导出工具（field-export）

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用

把 FileGDB（`.gdb`）和 Shapefile（`.shp`）里**所有图层的所有字段**的名称、别名、类型、长度等信息一次性导出为 CSV，用于编数据字典、字段对照、数据入仓核查。

- **纯 Python 标准库**解析，**运行环境不需要 ArcGIS / GDAL**。
- GB 级 gdb 也可用：只读表头与字段描述段，不加载要素数据。
- Python 3.8+；无第三方依赖。

## 使用

### 图形界面

```bat
python field_export.py
```

1. **添加 GDB 文件夹**：选择 `.gdb` 目录（选到上一级目录时，若其中只有一个 gdb 会自动识别）。
2. **添加 SHP 文件**：可多选。
3. **添加文件夹（递归）**：选中一个目录，自动递归查找所有 `.gdb` 与 `.shp`。
4. 确认输出 CSV 路径，点**开始导出**。

> 需要 `tkinter`（Windows 官方 Python 安装包自带）。要打包成单文件 exe，用 PyInstaller 时注意选择带 tkinter 的解释器。

### 命令行

```bat
python field_export.py D:\data\成果.gdb D:\data\界线.shp -o D:\out\字段清单.csv
```

| 参数 | 说明 |
|---|---|
| `-o / --output` | 输出 CSV 路径；省略则写在第一个数据源所在目录 |
| `--raster` | 同时导出栅格数据集（默认跳过） |
| `--no-summary` | 不生成「图层汇总」表 |

## 输出

默认生成两个 CSV（UTF-8 带 BOM，Excel 双击直接打开不乱码）：

**① 字段明细**（主表，一个字段一行）

| 列 | 说明 |
|---|---|
| 序号 | 数据源序号（同一数据源的图层共用） |
| 数据源 | gdb 目录名或 shp 文件名 |
| 数据源类型 | FileGDB / Shapefile |
| 图层名 | 要素类、属性表名称（gdb 中为图层原名，非文件名） |
| 数据类型 | 要素类 / 属性表 / 栅格数据集 / 栅格内部表 |
| 几何类型 | esriGeometryPolygon、PolygonZ 等；属性表为空 |
| 记录数 | 要素 / 记录总数 |
| 字段序号 | 图层内字段顺序（从 1 开始） |
| 字段名称 | 字段的物理名，如 `BSM` |
| 字段别名 | 别名，如 `标识码`；未设置别名时按 ArcGIS 规则回退为字段名 |
| 字段类型 | String / Double / Integer / SmallInteger / Date / Geometry / OID / Blob … |
| 字段长度 | 文本字段最大字符数；数值字段为字节宽度 |
| 小数位 | 数值字段小数位（gdb 通常无此信息，留空） |
| 可为空 | 是 / 否 |
| 默认值 | 字段默认值（若有） |

**② 图层汇总**（一个图层一行）：图层名、类型、几何类型、记录数、字段数。

## 实现要点

- **FileGDB**：直接解析 `.gdbtable` 二进制。图层清单来自 `GDB_SystemCatalog`，记录位置由 `.gdbtablx` 索引精确定位（行号 + 1 即表 ID，也就是 `a%08x` 文件名编号），因此能自动排除「图层已删除但物理文件残留」的垃圾表。字段名与别名在表定义区以 UTF-16LE 存储，逐一还原。
- **Shapefile**：解析 100 字节主文件头得几何类型，解析 `.dbf` 头与字段描述符得字段。编码按 `.cpg` 判断，缺省按 GBK 处理。Shapefile 本身没有字段别名概念，如存在 `.shp.xml` 元数据则从中补读别名。
- 已在练习用的 4 个 gdb（275 个字段）上与 ArcGIS Pro 的 `arcpy.Describe` 逐字段比对，字段名、别名、类型一致。

## 限制

- 未解析要素数据集（Feature Dataset）分组、子类型（Subtype）与属性域（Domain）的取值列表。
- Shapefile 字段名受 10 字符限制，别名一般等同字段名。
- 个人地理数据库（`.mdb`）与 SQLite 地理数据库（`.gpkg` / `.sqlite`）不在支持范围。

## 文件

| 文件 | 作用 |
|---|---|
| `field_export.py` | 主程序（GUI + 命令行 + CSV 输出） |
| `gdb_reader.py` | FileGDB 解析 |
| `shp_reader.py` | Shapefile 解析 |

## 许可

MIT

---

> 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用 ｜ 转载请注明出处
