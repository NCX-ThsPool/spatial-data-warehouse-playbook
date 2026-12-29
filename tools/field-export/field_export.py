# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""图层字段清单导出工具

把 FileGDB(.gdb) 与 Shapefile(.shp) 中所有图层的字段名称、别名、类型等
元数据导出为 CSV，便于做数据字典、字段对照、入仓标准核查。

用法：
    图形界面：双击 exe，或 python field_export.py
    命令行  ：python field_export.py D:\\data\\a.gdb D:\\data\\b.shp -o out.csv
"""
import csv
import os
import sys
import time
import traceback

import gdb_reader
import shp_reader

# 打包成无控制台窗口的 exe 时 stdout/stderr 可能为 None
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

APP_NAME = "图层字段清单导出工具（学习参考版）"
VERSION = "1.0"
CSV_ENCODING = "utf-8-sig"          # 带 BOM，Excel 直接打开不乱码

DETAIL_COLUMNS = [
    "序号", "数据源", "数据源类型", "图层名", "数据类型", "几何类型", "记录数",
    "字段序号", "字段名称", "字段别名", "字段类型", "字段长度", "小数位",
    "可为空", "默认值",
]

SUMMARY_COLUMNS = [
    "序号", "数据源", "数据源类型", "图层名", "数据类型", "几何类型", "记录数", "字段数",
]

KIND_CN = {
    "FeatureClass": "要素类",
    "Table": "属性表",
    "RasterDataset": "栅格数据集",
    "RasterInternal": "栅格内部表",
}


# --------------------------------------------------------------------------
# 输入识别
# --------------------------------------------------------------------------
def is_gdb(path):
    return os.path.isdir(path) and os.path.isfile(os.path.join(path, "a00000001.gdbtable"))


def expand_inputs(paths, log=None):
    """把用户给的路径展开成 (gdb 列表, shp 列表)。目录会递归查找。"""
    gdbs, shps = [], []
    seen = set()

    def add_gdb(p):
        key = os.path.normcase(os.path.abspath(p))
        if key not in seen:
            seen.add(key)
            gdbs.append(os.path.abspath(p))

    def add_shp(p):
        key = os.path.normcase(os.path.abspath(p))
        if key not in seen:
            seen.add(key)
            shps.append(os.path.abspath(p))

    for raw in paths:
        p = os.path.abspath(raw)
        if is_gdb(p):
            add_gdb(p)
        elif os.path.isfile(p) and p.lower().endswith(".shp"):
            add_shp(p)
        elif os.path.isdir(p):
            found = False
            for root, dirs, files in os.walk(p):
                # .gdb 是目录，命中后不再往里钻
                keep = []
                for d in dirs:
                    full = os.path.join(root, d)
                    if d.lower().endswith(".gdb"):
                        add_gdb(full)
                        found = True
                    else:
                        keep.append(d)
                dirs[:] = keep
                for fn in files:
                    if fn.lower().endswith(".shp"):
                        add_shp(os.path.join(root, fn))
                        found = True
            if not found and log:
                log("目录内未找到 .gdb 或 .shp：%s" % p)
        else:
            if log:
                log("跳过（无法识别的路径）：%s" % p)
    return gdbs, shps


# --------------------------------------------------------------------------
# 收集
# --------------------------------------------------------------------------
def collect(paths, include_raster=False, log=lambda s: None):
    """返回 (明细行, 汇总行, 统计信息)。"""
    gdbs, shps = expand_inputs(paths, log)
    detail, summary = [], []
    n_layer = 0
    n_field = 0
    seq = 0
    source_total = len(gdbs) + len(shps)

    for gdb in gdbs:
        log("读取 FileGDB：%s" % os.path.basename(gdb))
        try:
            tables, warns = gdb_reader.read_gdb(gdb)
        except Exception as exc:
            log("  [失败] %s" % exc)
            continue
        for w in warns:
            log("  [提示] %s" % w)
        for t in tables:
            if t.kind in ("RasterDataset", "RasterInternal") and not include_raster:
                continue
            if t.error:
                log("  [跳过] %s：%s" % (t.name, t.error))
                continue
            n_layer += 1
            geom = t.geometry_type if t.kind == "FeatureClass" else ""
            seq += 1
            summary.append([seq, os.path.basename(gdb), "FileGDB", t.name,
                            KIND_CN.get(t.kind, t.kind), geom, t.record_count, len(t.fields)])
            for f in t.fields:
                n_field += 1
                detail.append([
                    seq, os.path.basename(gdb), "FileGDB", t.name,
                    KIND_CN.get(t.kind, t.kind), geom, t.record_count,
                    f.index + 1, f.name, f.alias, f.type_name,
                    "" if f.width is None else f.width,
                    "" if f.precision is None else f.precision,
                    "" if f.nullable is None else ("是" if f.nullable else "否"),
                    f.default_value,
                ])

    for shp in shps:
        log("读取 Shapefile：%s" % os.path.basename(shp))
        try:
            layer = shp_reader.read_shp(shp)
        except Exception as exc:
            log("  [失败] %s" % exc)
            continue
        if layer.error:
            log("  [提示] %s：%s" % (layer.name, layer.error))
        if not layer.fields:
            continue
        n_layer += 1
        seq += 1
        summary.append([seq, os.path.basename(shp), "Shapefile", layer.name,
                        KIND_CN.get(layer.kind, layer.kind), layer.geometry_type,
                        layer.record_count, len(layer.fields)])
        for f in layer.fields:
            n_field += 1
            detail.append([
                seq, os.path.basename(shp), "Shapefile", layer.name,
                KIND_CN.get(layer.kind, layer.kind), layer.geometry_type, layer.record_count,
                f.index + 1, f.name, f.alias, f.type_name,
                "" if f.width is None else f.width,
                "" if f.precision is None else f.precision,
                "是" if f.nullable else "否",
                f.default_value,
            ])

    stats = {"sources": source_total, "layers": n_layer, "fields": n_field}
    return detail, summary, stats


# --------------------------------------------------------------------------
# 写出
# --------------------------------------------------------------------------
def write_csv(path, columns, rows):
    folder = os.path.dirname(os.path.abspath(path))
    if folder and not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding=CSV_ENCODING, newline="") as fh:
        w = csv.writer(fh)
        w.writerow(columns)
        w.writerows(rows)


def write_outputs(out_csv, detail, summary, with_summary=True):
    write_csv(out_csv, DETAIL_COLUMNS, detail)
    outs = [out_csv]
    if with_summary:
        base, ext = os.path.splitext(out_csv)
        p = base + "_图层汇总" + ext
        write_csv(p, SUMMARY_COLUMNS, summary)
        outs.append(p)
    return outs


def default_output_name(paths):
    if paths:
        first = os.path.abspath(paths[0])
        if is_gdb(first) or first.lower().endswith(".gdb"):
            base_dir = os.path.dirname(first)      # 不要写进 .gdb 目录内部
        elif os.path.isdir(first):
            base_dir = first
        else:
            base_dir = os.path.dirname(first)
    else:
        base_dir = os.getcwd()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    return os.path.join(base_dir, "图层字段清单_%s.csv" % stamp)


# --------------------------------------------------------------------------
# 命令行
# --------------------------------------------------------------------------
def run_cli(argv):
    inputs = []
    out = None
    flags = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--output"):
            if i + 1 < len(argv):
                out = argv[i + 1]
                i += 2
                continue
            i += 1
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

    include_raster = "--raster" in flags
    with_summary = "--no-summary" not in flags
    out = out or default_output_name(inputs)
    detail, summary, stats = collect(inputs, include_raster=include_raster, log=print)
    if not detail:
        print("未采集到任何字段，请检查输入路径。")
        return 1
    outs = write_outputs(out, detail, summary, with_summary)
    print("完成：%d 个数据源 / %d 个图层 / %d 个字段" %
          (stats["sources"], stats["layers"], stats["fields"]))
    for p in outs:
        print("  输出：%s" % p)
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
    root.geometry("900x620")
    root.minsize(800, 560)

    style = ttk.Style()
    try:
        style.theme_use("vista")
    except Exception:
        pass

    paths = []

    top = ttk.Frame(root, padding=(10, 10, 10, 0))
    top.pack(fill="x")
    ttk.Label(top, text="待处理数据（.gdb 目录 / .shp 文件 / 含数据的文件夹）",
              font=("Microsoft YaHei UI", 9, "bold")).pack(anchor="w")

    list_frame = ttk.Frame(root, padding=(10, 4, 10, 0))
    list_frame.pack(fill="both", expand=False)
    lb = tk.Listbox(list_frame, height=7, activestyle="none",
                    font=("Microsoft YaHei UI", 9))
    sb = ttk.Scrollbar(list_frame, orient="vertical", command=lb.yview)
    lb.configure(yscrollcommand=sb.set)
    lb.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    def refresh():
        lb.delete(0, "end")
        for p in paths:
            lb.insert("end", p)
        if paths and not out_var.get().strip():
            out_var.set(default_output_name(paths))

    def add(mode):
        if mode == "gdb":
            p = filedialog.askdirectory(title="选择 .gdb 文件夹")
            if not p:
                return
            # 允许选中 .gdb 的上级目录时自动下探
            if not is_gdb(p):
                cand = [os.path.join(p, d) for d in os.listdir(p)
                        if d.lower().endswith(".gdb")]
                cand = [c for c in cand if is_gdb(c)]
                if len(cand) == 1:
                    p = cand[0]
                else:
                    messagebox.showwarning("提示", "所选文件夹不是有效的 .gdb（需包含 a00000001.gdbtable）。")
                    return
            paths.append(os.path.abspath(p))
        elif mode == "shp":
            ps = filedialog.askopenfilenames(
                title="选择 Shapefile", filetypes=[("Shapefile", "*.shp"), ("全部文件", "*.*")])
            for p in ps:
                paths.append(os.path.abspath(p))
        else:
            p = filedialog.askdirectory(title="选择包含数据的文件夹（会递归查找 .gdb / .shp）")
            if p:
                paths.append(os.path.abspath(p))
        refresh()

    btn = ttk.Frame(root, padding=(10, 6, 10, 0))
    btn.pack(fill="x")
    ttk.Button(btn, text="添加 GDB 文件夹", command=lambda: add("gdb")).pack(side="left")
    ttk.Button(btn, text="添加 SHP 文件", command=lambda: add("shp")).pack(side="left", padx=6)
    ttk.Button(btn, text="添加文件夹（递归）", command=lambda: add("dir")).pack(side="left")

    def remove_sel():
        for i in reversed(lb.curselection()):
            del paths[i]
        refresh()

    ttk.Button(btn, text="移除所选", command=remove_sel).pack(side="left", padx=(18, 6))
    ttk.Button(btn, text="清空", command=lambda: (paths.clear(), refresh())).pack(side="left")

    out_frame = ttk.Frame(root, padding=(10, 8, 10, 0))
    out_frame.pack(fill="x")
    out_var = tk.StringVar()
    ttk.Label(out_frame, text="输出 CSV：").pack(side="left")

    def pick_out():
        p = filedialog.asksaveasfilename(
            title="保存为", defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            initialfile=os.path.basename(out_var.get() or "图层字段清单.csv"))
        if p:
            out_var.set(p)

    # 按钮先占位，输入框最后填充剩余宽度，避免窄窗口下按钮被挤出
    ttk.Button(out_frame, text="浏览…", command=pick_out).pack(side="right")
    ttk.Entry(out_frame, textvariable=out_var).pack(side="left", fill="x",
                                                      expand=True, padx=(0, 6))

    opt = ttk.Frame(root, padding=(10, 6, 10, 0))
    opt.pack(fill="x")
    raster_var = tk.BooleanVar(value=False)
    summary_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(opt, text="包含栅格数据集（一般不需要）", variable=raster_var).pack(side="left")
    ttk.Checkbutton(opt, text="同时输出「图层汇总」表", variable=summary_var).pack(side="left", padx=18)

    run_frame = ttk.Frame(root, padding=(10, 8, 10, 0))
    run_frame.pack(fill="x")
    run_btn = ttk.Button(run_frame, text="开始导出")
    run_btn.pack(side="left")
    status_var = tk.StringVar(value="就绪")
    ttk.Label(run_frame, textvariable=status_var, foreground="#666").pack(side="left", padx=10)

    log_frame = ttk.Frame(root, padding=(10, 8, 10, 10))
    log_frame.pack(fill="both", expand=True)
    log_txt = tk.Text(log_frame, height=12, wrap="none", font=("Microsoft YaHei UI", 9),
                      bg="#fbfbfb", fg="#333333", relief="solid", borderwidth=1,
                      insertbackground="#333333")
    log_sb = ttk.Scrollbar(log_frame, orient="vertical", command=log_txt.yview)
    log_txt.configure(yscrollcommand=log_sb.set)
    log_txt.pack(side="left", fill="both", expand=True)
    log_sb.pack(side="right", fill="y")

    msg_q = queue.Queue()
    log_txt.insert("end", "使用步骤：1) 添加 .gdb 文件夹或 .shp 文件  →  "
                          "2) 确认输出 CSV 路径  →  3) 点「开始导出」\n"
                          "也可以把 .gdb 目录或 .shp 文件直接拖到本程序图标上。\n")

    def log(msg):
        msg_q.put(("log", msg))

    def worker(target_paths, out_path, include_raster, with_summary_):
        try:
            detail, summary, stats = collect(target_paths, include_raster=include_raster, log=log)
            if not detail:
                msg_q.put(("done", None, stats, "未采集到任何字段，请检查输入数据。"))
                return
            outs = write_outputs(out_path, detail, summary, with_summary_)
            msg_q.put(("done", outs, stats, None))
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
                    outs, stats, err = item[1], item[2], item[3]
                    if err:
                        status_var.set("未导出")
                        messagebox.showwarning("提示", err)
                    else:
                        log_txt.insert("end", "\n完成：%d 个数据源 / %d 个图层 / %d 个字段\n"
                                       % (stats["sources"], stats["layers"], stats["fields"]))
                        for p in outs:
                            log_txt.insert("end", "输出：%s\n" % p)
                        log_txt.see("end")
                        status_var.set("完成，共 %d 个字段" % stats["fields"])
                        if messagebox.askyesno("完成", "已导出 %d 个字段。\n是否打开输出文件夹？"
                                               % stats["fields"]):
                            os.startfile(os.path.dirname(os.path.abspath(outs[0])))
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
            messagebox.showwarning("提示", "请先添加要处理的数据。")
            return
        out = out_var.get().strip()
        if not out:
            out = default_output_name(paths)
            out_var.set(out)
        if not out.lower().endswith(".csv"):
            out += ".csv"
            out_var.set(out)
        run_btn.config(state="disabled")
        status_var.set("正在解析…")
        log_txt.delete("1.0", "end")
        threading.Thread(target=worker,
                         args=(list(paths), out, raster_var.get(), summary_var.get()),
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
        # 有路径参数且带 -o/--output 时走命令行，否则按 GUI 打开
        if any(a in ("-o", "--output") for a in argv):
            return run_cli(argv)
        return run_gui([a for a in argv if not a.startswith("-")])
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
