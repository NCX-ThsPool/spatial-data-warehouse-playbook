# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""矢量数据合规检查工具

递归扫描一个目录下的所有 .gdb / .shp，逐个图层检查：
  1) 坐标系：国家2000 / 地方2000 / 无坐标系 / 其他（西安80、北京54、WGS84…），
     并用图层范围校核"坐标系定义"与"实际坐标值"是否自洽；
  2) 字段：乱码、中英文对应（英文物理名 ↔ 中文别名）、语义是否错位、命名是否规范；
  3) 输出可直接翻阅的 Excel 报告 + 4 张 CSV，逐图层给出 通过 / 需关注 / 不通过。

用法：
    图形界面：双击 exe，或 python check_vectors.py
    命令行  ：python check_vectors.py D:\\data -o D:\\out
              python check_vectors.py D:\\data\\a.gdb D:\\data\\b.shp --no-xlsx
"""
import os
import sys
import time
import traceback

import crs as crs_mod
import field_rules
import gdb_reader
import report
import shp_reader

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

APP_NAME = "矢量数据合规检查工具（学习参考版）"
VERSION = "1.0"

KIND_CN = {
    "FeatureClass": "要素类",
    "Table": "属性表",
    "RasterDataset": "栅格数据集",
    "RasterInternal": "栅格内部表",
}

CRS_SOURCE_GDB = "FileGDB 内置定义"
CRS_SOURCE_PRJ = ".prj 文件"
CRS_SOURCE_NONE = "无（.prj 缺失 / gdb 未定义）"


# --------------------------------------------------------------------------
# 输入识别
# --------------------------------------------------------------------------
def is_gdb(path):
    return os.path.isdir(path) and os.path.isfile(os.path.join(path, "a00000001.gdbtable"))


def expand_inputs(paths, log=None):
    """把输入路径展开成 (gdb 列表, shp 列表)，目录递归查找。"""
    gdbs, shps = [], []
    seen = set()

    def add(bucket, p):
        key = os.path.normcase(os.path.abspath(p))
        if key not in seen:
            seen.add(key)
            bucket.append(os.path.abspath(p))

    for raw in paths:
        p = os.path.abspath(raw)
        if is_gdb(p):
            add(gdbs, p)
        elif os.path.isfile(p) and p.lower().endswith(".shp"):
            add(shps, p)
        elif os.path.isdir(p):
            found = False
            for root, dirs, files in os.walk(p):
                keep = []
                for d in dirs:
                    full = os.path.join(root, d)
                    if d.lower().endswith(".gdb"):
                        add(gdbs, full)
                        found = True
                    else:
                        keep.append(d)
                dirs[:] = keep
                for fn in files:
                    if fn.lower().endswith(".shp"):
                        add(shps, os.path.join(root, fn))
                        found = True
            if not found and log:
                log("目录内未找到 .gdb 或 .shp：%s" % p)
        elif log:
            log("跳过（无法识别的路径）：%s" % p)
    return gdbs, shps


# --------------------------------------------------------------------------
# 单图层判定
# --------------------------------------------------------------------------
def _crs_verdict(crs):
    cat = crs["category"]
    if cat == "无坐标系":
        return "无坐标系"
    if cat == "其他":
        label = crs.get("datum_group") or (crs["datum"] or crs["name"] or "未知基准面")
        label = label.replace("D_", "").replace("_", " ")
        return "其他（%s %s）" % (label, crs["kind"])
    return "%s（%s）" % (cat, crs["kind"] if crs["kind"] != "未知" else "未知类型")


def _crs_issue(crs):
    cat = crs["category"]
    if cat == "无坐标系":
        return {"level": field_rules.LEVEL_FATAL, "category": "坐标系",
                "desc": "未定义坐标系：%s" % crs["basis"],
                "advice": "补充坐标系定义；本地成果统一为国家2000（地理）或地方2000（投影）"}
    if cat == "其他":
        return {"level": field_rules.LEVEL_FATAL, "category": "坐标系",
                "desc": "坐标系不符合要求：%s → 判定为「其他」，非国家2000/地方2000" % crs["basis"],
                "advice": "按项目要求转换为国家2000或地方2000，并同步更新 .prj / 空间参考"}
    return None


def check_layer(layer, root, log):
    """返回 (layer_row, field_rows, issue_rows, crs_row, stats_delta)。"""
    issues = []
    fields = layer["fields"]

    crs = crs_mod.describe_crs(layer["wkt"], layer["crs_source"], layer["source_type"])
    for level, desc, advice in crs_mod.check_extent(crs, layer["extent"]):
        issues.append({"level": level, "category": "坐标系", "desc": desc, "advice": advice})
    bad_crs = _crs_issue(crs)
    if bad_crs:
        issues.append(bad_crs)

    # 图层名
    for it in field_rules.check_layer_name(layer["name"]):
        issues.append(it)

    # 空图层
    if layer["record_count"] == 0:
        issues.append({"level": field_rules.LEVEL_WARN, "category": "图层",
                       "desc": "图层无要素（0 条记录）", "advice": "确认是否应入库；空图层建议从成果中剔除"})

    # Shapefile 编码声明
    if layer["source_type"] == "Shapefile":
        if not layer.get("cpg"):
            issues.append({"level": field_rules.LEVEL_WARN, "category": "字段编码",
                           "desc": "缺少 .cpg 编码声明，属性按 GBK 解析，中文字段可能被误读",
                           "advice": "补充 .cpg（建议 UTF-8）后重新登记字段"})
        if layer.get("error"):
            issues.append({"level": field_rules.LEVEL_FATAL, "category": "数据完整性",
                           "desc": "要素读取异常：%s" % layer["error"],
                           "advice": "补全 .shp/.dbf/.shx 同名文件后重新检查"})

    # 重名字段
    dup = field_rules.dedupe_field_names(fields)
    for name, n in dup.items():
        issues.append({"level": field_rules.LEVEL_FATAL, "category": "字段命名",
                       "desc": "字段名重复（忽略大小写）：%s 出现 %d 次" % (name, n),
                       "advice": "重命名重复字段"})

    if not fields:
        issues.append({"level": field_rules.LEVEL_FATAL, "category": "字段",
                       "desc": "图层无属性字段", "advice": "补充必要属性字段后入仓"})

    field_rows = []
    for f in fields:
        f_issues, summary = field_rules.check_field(f, layer["source_type"], layer["name"])
        for it in f_issues:
            it["field"] = f.name
        issues.extend(f_issues)
        advices = []
        for it in f_issues:
            if it["advice"] and it["advice"] not in advices:
                advices.append(it["advice"])
        field_rows.append([
            layer["seq"], layer["source"], layer["name"], f.index + 1, f.name, f.alias,
            f.type_name, "" if f.width is None else f.width,
            "" if f.precision is None else f.precision,
            summary["zh_state"], summary["garble_state"], summary["sem_state"],
            summary["other_state"], summary["level"], "；".join(advices),
        ])

    issues.sort(key=lambda i: 0 if i["level"] == field_rules.LEVEL_FATAL else 1)
    n_fatal = sum(1 for i in issues if i["level"] == field_rules.LEVEL_FATAL)
    n_warn = sum(1 for i in issues if i["level"] == field_rules.LEVEL_WARN)
    verdict = "不通过" if n_fatal else ("需关注" if n_warn else "通过")

    brief = "；".join(i["desc"] for i in issues[:3])
    if len(issues) > 3:
        brief += "；等 %d 项" % len(issues)

    layer_row = [
        layer["seq"], layer["source"], layer["source_type"], layer["relpath"], layer["name"],
        KIND_CN.get(layer["kind"], layer["kind"]), layer["geometry_type"], layer["record_count"],
        _crs_verdict(crs), crs["category"], crs["kind"], crs["name"], crs["datum"],
        crs["central_meridian"], crs_mod.fmt_extent(layer["extent"]), crs["basis"],
        len(fields), n_fatal, n_warn, brief, verdict,
    ]

    crs_row = [
        layer["seq"], layer["source"], layer["name"], crs["category"], crs["kind"], crs["name"],
        crs["datum"], (crs_mod.parse_wkt(layer["wkt"]) or {}).get("spheroid", ""),
        crs["projection"], crs["central_meridian"],
        "" if crs["false_easting"] is None else "%.2f" % crs["false_easting"],
        crs["unit"], layer["crs_source"], layer["wkt"],
    ]

    issue_rows = []
    for it in issues:
        issue_rows.append([
            layer["seq"], it["level"], it["category"], layer["source"], layer["name"],
            it.get("field", ""), it["desc"], it["advice"],
        ])

    stats = {"fatal": n_fatal, "warn": n_warn, "verdict": verdict,
             "crs_cat": crs["category"], "fields": len(fields)}
    return layer_row, field_rows, issue_rows, crs_row, stats


# --------------------------------------------------------------------------
# 主流程
# --------------------------------------------------------------------------
def collect(paths, include_tables=False, log=lambda s: None):
    gdbs, shps = expand_inputs(paths, log)
    roots = [os.path.abspath(p) for p in paths if os.path.isdir(p)]
    root = roots[0] if roots else (os.path.dirname(os.path.abspath(paths[0])) if paths else os.getcwd())

    layer_rows, field_rows, issue_rows, crs_rows = [], [], [], []
    stats = {"gdb": len(gdbs), "shp": len(shps), "layers": 0, "fields": 0,
             "pass": 0, "warn": 0, "fail": 0, "issues": 0, "fatal": 0, "warn_items": 0}
    seq = 0
    src_seqs = {}

    def new_seq(src):
        nonlocal seq
        if src not in src_seqs:
            seq += 1
            src_seqs[src] = seq
        return src_seqs[src]

    numbers = []

    # ---- FileGDB ----
    for gdb in gdbs:
        log("读取 FileGDB：%s" % os.path.basename(gdb))
        try:
            tables, warns = gdb_reader.read_gdb(gdb)
        except Exception as exc:
            log("  [失败] %s" % exc)
            issue_rows.append([0, "严重", "数据源", os.path.basename(gdb), "（整个数据源）", "",
                               "FileGDB 解析失败：%s" % exc, "确认是否为完整 FileGDB（含 a00000001.gdbtable）"])
            stats["fail"] += 1
            continue
        for w in warns:
            log("  [提示] %s" % w)
        skipped = 0
        for t in tables:
            if t.kind == "RasterDataset" or t.kind == "RasterInternal":
                skipped += 1
                continue
            if t.kind == "Table" and not include_tables:
                skipped += 1
                continue
            if t.error:
                log("  [跳过] %s：%s" % (t.name, t.error))
                continue
            numbers.append({
                "seq": new_seq(gdb), "source": os.path.basename(gdb), "source_type": "FileGDB",
                "relpath": os.path.relpath(gdb, root), "name": t.name, "kind": t.kind,
                "geometry_type": t.geometry_type if t.kind == "FeatureClass" else "",
                "record_count": t.record_count, "fields": t.fields, "wkt": t.wkt,
                "extent": t.extent, "crs_source": CRS_SOURCE_GDB if t.wkt else CRS_SOURCE_NONE,
                "error": t.error,
            })
        if skipped:
            log("  跳过 %d 个非要素类表" % skipped)

    # ---- Shapefile ----
    for shp in shps:
        log("读取 Shapefile：%s" % os.path.basename(shp))
        try:
            s = shp_reader.read_shp(shp)
        except Exception as exc:
            log("  [失败] %s" % exc)
            issue_rows.append([0, "严重", "数据源", os.path.basename(shp), "（整个数据源）", "",
                               "Shapefile 解析失败：%s" % exc, "检查文件是否损坏"])
            stats["fail"] += 1
            continue
        if s.kind == "Table" and not include_tables:
            log("  跳过（纯属性表，无几何）")
            continue
        if s.error:
            log("  [提示] %s：%s" % (s.name, s.error))
        numbers.append({
            "seq": new_seq(shp), "source": os.path.basename(shp), "source_type": "Shapefile",
            "relpath": os.path.relpath(shp, root), "name": s.name, "kind": s.kind,
            "geometry_type": s.geometry_type, "record_count": s.record_count,
            "fields": s.fields, "wkt": s.wkt, "extent": s.extent,
            "crs_source": CRS_SOURCE_PRJ if s.prj_path else CRS_SOURCE_NONE,
            "cpg": s.cpg, "error": s.error,
        })

    # ---- 逐图层检查 ----
    crs_dist = {}
    issue_dist = {}
    for layer in numbers:
        layer_row, f_rows, i_rows, c_row, st = check_layer(layer, root, log)
        layer_rows.append(layer_row)
        field_rows.extend(f_rows)
        issue_rows.extend(i_rows)
        crs_rows.append(c_row)

        stats["layers"] += 1
        stats["fields"] += st["fields"]
        stats[{"通过": "pass", "需关注": "warn", "不通过": "fail"}[st["verdict"]]] += 1
        stats["fatal"] += st["fatal"]
        stats["warn_items"] += st["warn"]
        crs_dist[st["crs_cat"]] = crs_dist.get(st["crs_cat"], 0) + 1
        for it in i_rows:
            issue_dist.setdefault(it[2], [0, 0])
            issue_dist[it[2]][0 if it[1] == "严重" else 1] += 1

    stats["issues"] = len(issue_rows)
    for i, row in enumerate(issue_rows, start=1):
        row[0] = i
    order = ["国家2000", "地方2000", "无坐标系", "其他"]
    stats["crs_dist"] = [(k, crs_dist[k]) for k in order if k in crs_dist] + \
                        [(k, v) for k, v in crs_dist.items() if k not in order]
    stats["issue_dist"] = sorted(issue_dist.items(), key=lambda kv: -(kv[1][0] * 10 + kv[1][1]))
    return layer_rows, field_rows, issue_rows, crs_rows, stats, root


def run(paths, out_dir, include_tables=False, make_xlsx=True, log=lambda s: None):
    stamp = time.strftime("%Y%m%d_%H%M%S")
    layer_rows, field_rows, issue_rows, crs_rows, stats, root = collect(
        paths, include_tables=include_tables, log=log)

    if not layer_rows:
        return None, "未发现可检查的矢量图层（.gdb 要素类 / .shp），请确认目录是否正确。"

    run_dir = os.path.join(os.path.abspath(out_dir), "检查结果_%s" % stamp)
    os.makedirs(run_dir, exist_ok=True)
    prefix = "矢量数据合规检查"
    meta = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "root": root,
        "name": prefix,
        "tool": "%s v%s" % (APP_NAME, VERSION),
    }
    outs = []
    if make_xlsx:
        p = os.path.join(run_dir, "%s_%s.xlsx" % (prefix, stamp))
        meta["name"] = os.path.basename(p)
        if report.write_xlsx(p, meta, stats, layer_rows, field_rows, issue_rows, crs_rows):
            outs.append(p)
            log("已生成 Excel 报告：%s" % p)
        else:
            log("未安装 openpyxl，跳过 Excel，改用 CSV 输出")
    outs.extend(report.write_csvs(run_dir, "%s_%s" % (prefix, stamp),
                                  layer_rows, field_rows, issue_rows, crs_rows))
    return {"dir": run_dir, "files": outs, "stats": stats}, None


def format_summary(stats):
    lines = [
        "数据源 %d 个（FileGDB %d / Shapefile %d），图层 %d 个，字段 %d 个"
        % (stats["gdb"] + stats["shp"], stats["gdb"], stats["shp"], stats["layers"], stats["fields"]),
        "结论：通过 %d / 需关注 %d / 不通过 %d，问题条目 %d（严重 %d，提示 %d）"
        % (stats["pass"], stats["warn"], stats["fail"], stats["issues"], stats["fatal"], stats["warn_items"]),
    ]
    if stats.get("crs_dist"):
        lines.append("坐标系：" + "，".join("%s %d" % (k, v) for k, v in stats["crs_dist"]))
    return "\n".join(lines)


# --------------------------------------------------------------------------
# 命令行
# --------------------------------------------------------------------------
def run_cli(argv):
    inputs, out, flags = [], None, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output"):
            if i + 1 < len(argv):
                out = argv[i + 1]
            i += 2
            continue
        if a.startswith("-"):
            flags.append(a)
            i += 1
            continue
        inputs.append(a)
        i += 1

    if not inputs:
        print(__doc__)
        return 2

    out = out or os.path.join(os.path.dirname(os.path.abspath(inputs[0])), "合规检查")
    result, err = run(inputs, out, include_tables="--tables" in flags,
                      make_xlsx="--no-xlsx" not in flags, log=print)
    if err:
        print(err)
        return 1
    print()
    print(format_summary(result["stats"]))
    print("输出目录：%s" % result["dir"])
    for p in result["files"]:
        print("  %s" % p)
    return 0


# --------------------------------------------------------------------------
# 图形界面
# --------------------------------------------------------------------------
def run_gui(initial_paths=None):
    import queue
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("%s v%s" % (APP_NAME, VERSION))
    root.geometry("920x640")
    root.minsize(820, 580)
    try:
        ttk.Style().theme_use("vista")
    except Exception:
        pass

    paths = []
    top = ttk.Frame(root, padding=(10, 10, 10, 0))
    top.pack(fill="x")
    ttk.Label(top, text="待检查的目录（递归查找 .gdb / .shp）", font=("Microsoft YaHei UI", 9, "bold")).pack(anchor="w")

    list_frame = ttk.Frame(root, padding=(10, 4, 10, 0))
    list_frame.pack(fill="both", expand=False)
    lb = tk.Listbox(list_frame, height=6, activestyle="none", font=("Microsoft YaHei UI", 9))
    sb = ttk.Scrollbar(list_frame, orient="vertical", command=lb.yview)
    lb.configure(yscrollcommand=sb.set)
    lb.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    out_var = tk.StringVar()

    def refresh():
        lb.delete(0, "end")
        for p in paths:
            lb.insert("end", p)
        if paths and not out_var.get().strip():
            first = paths[0]
            base = first if os.path.isdir(first) else os.path.dirname(first)
            out_var.set(os.path.join(base, "合规检查"))

    def add_dir():
        p = filedialog.askdirectory(title="选择包含矢量数据的目录（会递归查找 .gdb / .shp）")
        if p:
            paths.append(os.path.abspath(p))
            refresh()

    def add_files():
        ps = filedialog.askopenfilenames(title="选择 Shapefile / 选择 .gdb 内的任意文件以定位目录",
                                         filetypes=[("Shapefile", "*.shp"), ("全部文件", "*.*")])
        for p in ps:
            paths.append(os.path.abspath(p))
        refresh()

    def remove_sel():
        for i in reversed(lb.curselection()):
            del paths[i]
        refresh()

    btn = ttk.Frame(root, padding=(10, 6, 10, 0))
    btn.pack(fill="x")
    ttk.Button(btn, text="添加目录", command=add_dir).pack(side="left")
    ttk.Button(btn, text="添加 SHP 文件", command=add_files).pack(side="left", padx=6)
    ttk.Button(btn, text="移除所选", command=remove_sel).pack(side="left", padx=(18, 6))
    ttk.Button(btn, text="清空", command=lambda: (paths.clear(), refresh())).pack(side="left")

    out_frame = ttk.Frame(root, padding=(10, 8, 10, 0))
    out_frame.pack(fill="x")
    ttk.Label(out_frame, text="输出目录：").pack(side="left")

    def pick_out():
        p = filedialog.askdirectory(title="选择输出目录")
        if p:
            out_var.set(p)

    ttk.Button(out_frame, text="浏览…", command=pick_out).pack(side="right")
    ttk.Entry(out_frame, textvariable=out_var).pack(side="left", fill="x", expand=True, padx=(0, 6))

    opt = ttk.Frame(root, padding=(10, 6, 10, 0))
    opt.pack(fill="x")
    xlsx_var = tk.BooleanVar(value=True)
    tables_var = tk.BooleanVar(value=False)
    ttk.Checkbutton(opt, text="生成 Excel 报告（需 openpyxl，缺失时自动只出 CSV）",
                    variable=xlsx_var).pack(side="left")
    ttk.Checkbutton(opt, text="同时检查属性表", variable=tables_var).pack(side="left", padx=18)

    run_frame = ttk.Frame(root, padding=(10, 8, 10, 0))
    run_frame.pack(fill="x")
    run_btn = ttk.Button(run_frame, text="开始检查")
    run_btn.pack(side="left")
    status_var = tk.StringVar(value="就绪")
    ttk.Label(run_frame, textvariable=status_var, foreground="#666").pack(side="left", padx=10)

    log_frame = ttk.Frame(root, padding=(10, 8, 10, 10))
    log_frame.pack(fill="both", expand=True)
    log_txt = tk.Text(log_frame, height=14, wrap="none", font=("Microsoft YaHei UI", 9),
                      bg="#fbfbfb", fg="#333333", relief="solid", borderwidth=1)
    log_sb = ttk.Scrollbar(log_frame, orient="vertical", command=log_txt.yview)
    log_txt.configure(yscrollcommand=log_sb.set)
    log_txt.pack(side="left", fill="both", expand=True)
    log_sb.pack(side="right", fill="y")
    log_txt.insert("end", "使用步骤：1) 添加目录  →  2) 确认输出目录  →  3) 点「开始检查」\n"
                          "检查内容：坐标系（国家2000/地方2000/无坐标系/其他）、字段乱码、中英文对应。\n")

    msg_q = queue.Queue()

    def log(msg):
        msg_q.put(("log", msg))

    def worker(target, out_dir, include_tables, xlsx):
        try:
            result, err = run(target, out_dir, include_tables=include_tables,
                              make_xlsx=xlsx, log=log)
            msg_q.put(("done", result, err))
        except Exception:
            msg_q.put(("error", traceback.format_exc()))

    def poll():
        try:
            while True:
                item = msg_q.get_nowait()
                if item[0] == "log":
                    log_txt.insert("end", item[1] + "\n")
                    log_txt.see("end")
                    status_var.set(item[1][:60])
                elif item[0] == "done":
                    run_btn.config(state="normal")
                    result, err = item[1], item[2]
                    if err:
                        status_var.set("未生成报告")
                        messagebox.showwarning("提示", err)
                        continue
                    log_txt.insert("end", "\n" + format_summary(result["stats"]) + "\n")
                    log_txt.insert("end", "输出目录：%s\n" % result["dir"])
                    log_txt.see("end")
                    status_var.set("完成")
                    if messagebox.askyesno("完成", format_summary(result["stats"]) + "\n\n是否打开输出目录？"):
                        os.startfile(result["dir"])
                elif item[0] == "error":
                    run_btn.config(state="normal")
                    log_txt.insert("end", item[1] + "\n")
                    log_txt.see("end")
                    status_var.set("出错")
                    messagebox.showerror("出错", item[1].splitlines()[-1][:300])
        except queue.Empty:
            pass
        root.after(120, poll)

    def start():
        if not paths:
            messagebox.showwarning("提示", "请先添加要检查的目录或文件。")
            return
        out_dir = out_var.get().strip()
        if not out_dir:
            out_dir = os.path.join(os.path.dirname(os.path.abspath(paths[0])), "合规检查")
            out_var.set(out_dir)
        run_btn.config(state="disabled")
        status_var.set("正在检查…")
        log_txt.delete("1.0", "end")
        threading.Thread(target=worker,
                         args=(list(paths), out_dir, tables_var.get(), xlsx_var.get()),
                         daemon=True).start()

    run_btn.config(command=start)
    if initial_paths:
        paths.extend([os.path.abspath(p) for p in initial_paths])
        refresh()
    poll()
    root.mainloop()
    return 0


def main():
    argv = sys.argv[1:]
    if argv and not argv[0].startswith("-"):
        if any(a in ("-o", "--output", "--no-xlsx", "--tables") for a in argv):
            return run_cli(argv)
        return run_gui([a for a in argv if not a.startswith("-")])
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
