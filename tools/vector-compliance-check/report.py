# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""检查结果输出：Excel 报告（openpyxl，可选）+ 一组 CSV（零依赖兜底）。"""
import csv
import os

TOOL_ID = "spatial-data-warehouse-study-notes / vector-compliance-check"
TOOL_AUTHOR = "NCX-ThsPool"
TOOL_URL = "https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes"
WATERMARK = "水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用 ｜ " + TOOL_URL

LAYER_COLUMNS = [
    "数据源序号", "数据源", "数据源类型", "相对路径", "图层名", "数据类型", "几何类型", "记录数",
    "坐标系判定", "坐标系类别", "坐标系类型", "坐标系名称", "基准面", "中央经线", "坐标范围",
    "判定依据", "字段数", "严重问题数", "提示数", "问题摘要", "结论",
]

FIELD_COLUMNS = [
    "数据源序号", "数据源", "图层名", "字段序号", "字段名称", "字段别名", "字段类型", "长度", "小数位",
    "中英文对应", "乱码检查", "语义核对", "其他问题", "结论", "建议",
]

ISSUE_COLUMNS = [
    "序号", "级别", "问题类别", "数据源", "图层名", "字段名称", "问题描述", "处理建议",
]

CRS_COLUMNS = [
    "数据源序号", "数据源", "图层名", "坐标系类别", "坐标系类型", "坐标系名称", "基准面", "椭球",
    "投影方式", "中央经线", "东偏(m)", "单位", "坐标系来源", "WKT",
]

SHEET_NAMES = {
    "layer": "图层汇总",
    "field": "字段对应情况",
    "issue": "问题清单",
    "crs": "坐标系详情",
    "stat": "检查概览",
}

_COLOR = {
    "header": "1F4E79",
    "title": "1F4E79",
    "pass": "E2EFDA",
    "warn": "FFF2CC",
    "fail": "FBE2E2",
    "fatal_font": "C00000",
    "warn_font": "BF8F00",
}


def _ensure_dir(path):
    if path and not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)


# --------------------------------------------------------------------------
# CSV
# --------------------------------------------------------------------------
def write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(columns)
        w.writerows(rows)


def write_csvs(out_dir, prefix, layer_rows, field_rows, issue_rows, crs_rows):
    _ensure_dir(out_dir)
    items = [
        ("图层汇总", LAYER_COLUMNS, layer_rows),
        ("字段对应情况", FIELD_COLUMNS, field_rows),
        ("问题清单", ISSUE_COLUMNS, issue_rows),
        ("坐标系详情", CRS_COLUMNS, crs_rows),
    ]
    paths = []
    for title, cols, rows in items:
        p = os.path.join(out_dir, "%s_%s.csv" % (prefix, title))
        write_csv(p, cols, rows)
        paths.append(p)
    # 输出目录附带水印说明（不写入 CSV 数据区，避免影响解析）
    wm_path = os.path.join(out_dir, "水印声明.txt")
    with open(wm_path, "w", encoding="utf-8") as fh:
        fh.write("本目录结果文件由 %s 生成\n作者：%s\n%s\n" % (TOOL_ID, TOOL_AUTHOR, WATERMARK))
    paths.append(wm_path)
    return paths


# --------------------------------------------------------------------------
# Excel
# --------------------------------------------------------------------------
def _disp_width(text):
    s = "" if text is None else str(text)
    width = 0
    for ch in s:
        width += 2 if ord(ch) > 0x2E80 else 1
    return width


def write_xlsx(path, meta, stats, layer_rows, field_rows, issue_rows, crs_rows):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return None

    _ensure_dir(os.path.dirname(os.path.abspath(path)))
    wb = Workbook()

    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    header_fill = PatternFill("solid", fgColor=_COLOR["header"])
    header_font = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="Microsoft YaHei", size=10)
    wrap = Alignment(wrap_text=True, vertical="top")

    def fill_sheet(ws, columns, rows, widths=None, verdict_col=None, level_col=None,
                   max_width=60):
        ws.append(columns)
        for c in range(1, len(columns) + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        ws.row_dimensions[1].height = 30

        for r in rows:
            ws.append(list(r))

        n_row = len(rows) + 1
        for r in range(2, n_row + 1):
            for c in range(1, len(columns) + 1):
                cell = ws.cell(row=r, column=c)
                cell.font = body_font
                cell.alignment = wrap
                cell.border = border

        # 结论/级别配色
        if verdict_col:
            for r in range(2, n_row + 1):
                cell = ws.cell(row=r, column=verdict_col)
                v = str(cell.value or "")
                if v == "通过":
                    cell.fill = PatternFill("solid", fgColor=_COLOR["pass"])
                elif v == "需关注":
                    cell.fill = PatternFill("solid", fgColor=_COLOR["warn"])
                elif v == "不通过":
                    cell.fill = PatternFill("solid", fgColor=_COLOR["fail"])
                    cell.font = Font(name="Microsoft YaHei", size=10, bold=True, color=_COLOR["fatal_font"])
        if level_col:
            for r in range(2, n_row + 1):
                cell = ws.cell(row=r, column=level_col)
                v = str(cell.value or "")
                if v == "严重":
                    cell.font = Font(name="Microsoft YaHei", size=10, bold=True, color=_COLOR["fatal_font"])
                elif v == "提示":
                    cell.font = Font(name="Microsoft YaHei", size=10, color=_COLOR["warn_font"])

        # 列宽
        for i, col in enumerate(columns, start=1):
            if widths and col in widths:
                w = widths[col]
            else:
                sample = [col] + ["" if row[i - 1] is None else str(row[i - 1]) for row in rows[:300]]
                w = min(max(_disp_width(s) for s in sample) + 2, max_width)
            ws.column_dimensions[get_column_letter(i)].width = max(8, w)

        ws.freeze_panes = "A2"
        if rows:
            ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(columns)), n_row)

        # 打印设置：横向、按宽度缩放到一页、表头重复
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = 9          # A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_title_rows = "1:1"

    # ---------------- 检查概览 ----------------
    ws = wb.active
    ws.title = SHEET_NAMES["stat"]
    ws.sheet_view.showGridLines = False
    ws["A1"] = "矢量数据合规检查报告"
    ws["A1"].font = Font(name="Microsoft YaHei", size=16, bold=True, color=_COLOR["title"])
    ws.merge_cells("A1:D1")
    ws.row_dimensions[1].height = 28

    info_rows = [
        ("检查时间", meta.get("time", "")),
        ("检查目录", meta.get("root", "")),
        ("报告文件", meta.get("name", "")),
        ("工具", meta.get("tool", "")),
        ("工具标识", "%s（作者：%s）" % (TOOL_ID, TOOL_AUTHOR)),
        ("项目主页", TOOL_URL),
        ("判定口径", "坐标系：国家2000 / 地方2000 / 无坐标系 / 其他；字段：乱码、中英文对应、命名与语义"),
        ("水印声明", WATERMARK),
    ]
    r = 3
    for k, v in info_rows:
        ws.cell(row=r, column=1, value=k).font = Font(name="Microsoft YaHei", size=10, bold=True)
        c = ws.cell(row=r, column=2, value=v)
        c.font = body_font
        c.alignment = Alignment(vertical="top", wrap_text=True)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
        r += 1

    r += 1
    ws.cell(row=r, column=1, value="总体统计").font = Font(name="Microsoft YaHei", size=11, bold=True,
                                                       color=_COLOR["title"])
    r += 1
    head = ["指标", "数量", "说明"]
    for i, h in enumerate(head, start=1):
        cell = ws.cell(row=r, column=i, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    r += 1
    stat_rows = [
        ("FileGDB 数据源", stats.get("gdb", 0), "按 .gdb 目录计"),
        ("Shapefile 数据源", stats.get("shp", 0), "按 .shp 文件计"),
        ("矢量图层数", stats.get("layers", 0), "已按数据类型过滤（含要素类）"),
        ("字段总数", stats.get("fields", 0), "所有图层字段合计"),
        ("结论：通过", stats.get("pass", 0), "坐标系正常、字段无问题"),
        ("结论：需关注", stats.get("warn", 0), "仅存在提示级问题"),
        ("结论：不通过", stats.get("fail", 0), "存在严重问题（坐标系/乱码等）"),
        ("问题条目", stats.get("issues", 0), "明细见「问题清单」"),
    ]
    for row in stat_rows:
        for i, v in enumerate(row, start=1):
            cell = ws.cell(row=r, column=i, value=v)
            cell.font = body_font
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        r += 1

    r += 1
    ws.cell(row=r, column=1, value="坐标系分布").font = Font(name="Microsoft YaHei", size=11, bold=True,
                                                        color=_COLOR["title"])
    r += 1
    for i, h in enumerate(["坐标系类别", "图层数", "占比"], start=1):
        cell = ws.cell(row=r, column=i, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    r += 1
    total = max(1, stats.get("layers", 0))
    for cat, n in stats.get("crs_dist", []):
        ws.cell(row=r, column=1, value=cat).font = body_font
        ws.cell(row=r, column=2, value=n).font = body_font
        ws.cell(row=r, column=3, value="%.1f%%" % (n * 100.0 / total)).font = body_font
        for i in range(1, 4):
            ws.cell(row=r, column=i).border = border
        r += 1

    r += 1
    ws.cell(row=r, column=1, value="问题类别分布").font = Font(name="Microsoft YaHei", size=11, bold=True,
                                                        color=_COLOR["title"])
    r += 1
    for i, h in enumerate(["问题类别", "严重", "提示"], start=1):
        cell = ws.cell(row=r, column=i, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    r += 1
    for cat, counts in stats.get("issue_dist", []):
        fatal, warn = counts
        ws.cell(row=r, column=1, value=cat).font = body_font
        ws.cell(row=r, column=2, value=fatal).font = body_font
        ws.cell(row=r, column=3, value=warn).font = body_font
        for i in range(1, 4):
            ws.cell(row=r, column=i).border = border
        r += 1

    r += 1
    ws.cell(row=r, column=1, value="判定规则").font = Font(name="Microsoft YaHei", size=11, bold=True,
                                                      color=_COLOR["title"])
    r += 1
    rules = [
        "1. 坐标系：读 Shapefile 的 .prj、FileGDB 几何字段内置 WKT；基准面为 CGCS2000 且为地理坐标系判为国家2000，"
        "基准面 CGCS2000 + 名称/基准面命中地方关键字，或中央经线等于配置的地方参数（crs.py 顶部可改）判为地方2000；无 prj 或 ESRI 未知坐标系标记判为无坐标系；"
        "西安80、北京54、WGS84 等判为其他。",
        "2. 坐标系自洽性：用图层范围与坐标系类型交叉校核（经纬度定义却存 50 万级东坐标等）。"
        "Shapefile 取 .shp 头范围，FileGDB 取几何字段内置范围——FileGDB 的多边形/折线常不写范围（NaN），"
        "此类图层只做坐标系判定，不参与自洽性校核。",
        "3. 乱码：替换字符、典型乱码串、控制字符、私用区字符，以及“反解”验证（latin-1 反编码后按 GB18030/UTF-8 能否还原中文）。",
        "4. 中英文对应：英文物理名是否配中文别名、是否别名=字段名、中英文位置是否颠倒；已收录的常见缩写再核对别名语义。",
        "5. 其他：字段名含空格/全角/特殊符号、超长、以数字开头、与系统保留字冲突、别名超长等。",
        "6. 结论：存在严重问题 → 不通过；仅有提示 → 需关注；无问题 → 通过。",
    ]
    for line in rules:
        cell = ws.cell(row=r, column=1, value=line)
        cell.font = body_font
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
        ws.row_dimensions[r].height = 46
        r += 1

    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 58
    ws.column_dimensions["C"].width = 34
    ws.column_dimensions["D"].width = 20

    # ---------------- 数据表 ----------------
    widths_layer = {"数据源序号": 8, "数据源": 20, "数据源类型": 11, "相对路径": 30, "图层名": 20,
                    "数据类型": 9, "几何类型": 20, "记录数": 8, "坐标系判定": 34,
                    "坐标系类别": 11, "坐标系类型": 8, "坐标系名称": 30, "基准面": 18,
                    "中央经线": 22, "坐标范围": 30, "判定依据": 46, "字段数": 7,
                    "严重问题数": 9, "提示数": 7, "问题摘要": 40, "结论": 9}
    ws = wb.create_sheet(SHEET_NAMES["layer"])
    fill_sheet(ws, LAYER_COLUMNS, layer_rows, widths=widths_layer, verdict_col=21)

    widths_field = {"数据源序号": 8, "数据源": 20, "图层名": 18, "字段序号": 7, "字段名称": 18,
                    "字段别名": 18, "字段类型": 11, "长度": 6, "小数位": 6,
                    "中英文对应": 24, "乱码检查": 14, "语义核对": 22, "其他问题": 26,
                    "结论": 8, "建议": 40}
    ws = wb.create_sheet(SHEET_NAMES["field"])
    fill_sheet(ws, FIELD_COLUMNS, field_rows, widths=widths_field, verdict_col=14)

    widths_issue = {"序号": 6, "级别": 7, "问题类别": 14, "数据源": 20, "图层名": 20,
                    "字段名称": 16, "问题描述": 60, "处理建议": 44}
    ws = wb.create_sheet(SHEET_NAMES["issue"])
    fill_sheet(ws, ISSUE_COLUMNS, issue_rows, widths=widths_issue, level_col=2, max_width=70)

    widths_crs = {"数据源序号": 8, "数据源": 20, "图层名": 20, "坐标系类别": 11, "坐标系类型": 8,
                  "坐标系名称": 28, "基准面": 18, "椭球": 16, "投影方式": 22,
                  "中央经线": 22, "东偏(m)": 10, "单位": 8, "坐标系来源": 18, "WKT": 70}
    ws = wb.create_sheet(SHEET_NAMES["crs"])
    fill_sheet(ws, CRS_COLUMNS, crs_rows, widths=widths_crs)

    wb.save(path)
    return path
