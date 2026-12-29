# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""FileGDB (.gdb) 要素类元数据解析 —— 纯标准库实现，无需 arcpy / GDAL。

在字段清单之外，额外解析两样做合规检查必需的信息：
  * 空间参考 WKT：几何字段定义中紧跟标志位的一段 UTF-16LE 文本，
    无坐标系时存的是 ESRI 的未知坐标系 GUID（{B286C06B-...}），据此判定"无坐标系"。
  * 图层范围 XMin/YMin/XMax/YMax：用于校核「坐标系定义」与「实际坐标值」是否匹配
    （定义成经纬度却存了 50 万级东坐标，或反之）。

原理参照 GDAL OpenFileGDB 驱动对 .gdbtable / .gdbtablx 的解析：
  * 文件头 40 字节，偏移 32 处为「字段描述段」起始偏移(uint64)；
    该段可能在文件末尾（表被反复修改后），因此一律按偏移 seek 读取。
  * 字段描述段以 14 字节二级头开始：段长度(u32)、版本(u32)、几何类型(u8)、
    标志(u8, bit0=字符串UTF8)、保留(u8)、几何Z/M标志(u8)、字段数(u16)
  * 每个字段：名称字数(u8)+名称(UTF-16LE) → 别名字数(u8)+别名(UTF-16LE)
    → 类型(u8) → 按类型推进定长段
  * 图层清单取自 GDB_SystemCatalog(a00000001)，用 .gdbtablx 索引精确定位记录，
    行号(0-based)+1 即表 ID，也即物理文件名 a%08x 的编号。
"""
import os
import struct

# ---- 字段类型（FileGDB 内部枚举，与 GDAL FileGDBFieldType 取值一致） ----
FIELD_TYPES = {
    0: ("SmallInteger", "短整型"),
    1: ("Integer", "长整型"),
    2: ("Single", "单精度浮点"),
    3: ("Double", "双精度浮点"),
    4: ("String", "文本"),
    5: ("Date", "日期"),
    6: ("OID", "对象标识"),
    7: ("Geometry", "几何"),
    8: ("Blob", "二进制"),
    9: ("Raster", "栅格"),
    10: ("GUID", "GUID"),
    11: ("GlobalID", "全局标识"),
    12: ("XML", "XML"),
    13: ("BigInteger", "64位整型"),
    14: ("DateOnly", "仅日期"),
    15: ("TimeOnly", "仅时间"),
    16: ("TimestampOffset", "带时区时间"),
}

GEOM_TYPES = {
    0: "esriGeometryNull",
    1: "esriGeometryPoint",
    2: "esriGeometryMultipoint",
    3: "esriGeometryPolyline",
    4: "esriGeometryPolygon",
    5: "esriGeometryEnvelope",
    9: "esriGeometryMultipatch",
}

_T_STRING = 4
_T_GEOMETRY = 7
_T_RASTER = 9
_T_NO_WIDTH = (6, 8, 10, 11, 12)   # OID / Blob / GUID / GlobalID / XML


class GdbError(Exception):
    pass


def _u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def _u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def _u64(b, o):
    return struct.unpack_from("<Q", b, o)[0]


def _varuint(b, p):
    """LEB128 变长无符号整数。"""
    val = 0
    shift = 0
    while p < len(b):
        byte = b[p]
        p += 1
        val |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return val, p
        shift += 7
        if shift > 63:
            break
    return val, p


def _read_utf16(b, p, nchars):
    return b[p:p + 2 * nchars].decode("utf-16-le", "replace")


class GdbField(object):
    __slots__ = ("index", "name", "alias", "alias_empty", "type_code", "type_name",
                 "type_cn", "width", "precision", "nullable", "required",
                 "default_value", "domain", "is_geometry")

    def __init__(self):
        self.index = 0
        self.name = ""
        self.alias = ""
        self.alias_empty = True
        self.type_code = 0
        self.type_name = ""
        self.type_cn = ""
        self.width = None
        self.precision = None
        self.nullable = None
        self.required = None
        self.default_value = ""
        self.domain = ""
        self.is_geometry = False

    def __repr__(self):
        return "<GdbField %s/%s %s>" % (self.name, self.alias, self.type_name)


class GdbTable(object):
    def __init__(self):
        self.name = ""
        self.file_id = 0
        self.path = ""
        self.fields = []
        self.geometry_type = ""
        self.has_z = False
        self.has_m = False
        self.record_count = 0
        self.is_feature_class = False
        self.kind = "Table"
        self.error = ""
        self.wkt = ""              # 空间参考 WKT（无坐标系时为空或 GUID）
        self.extent = None         # (xmin, ymin, xmax, ymax)
        self.extent_source = ""    # "gdb" / ""


def _load_table_header(path, cap=4 * 1024 * 1024):
    """读取 40 字节文件头 + 字段描述段（按偏移 seek），返回 (header, region)。"""
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        head = fh.read(40)
        if len(head) < 40:
            raise GdbError("文件过短，不是有效的 .gdbtable")
        off = _u64(head, 32)
        if off < 40 or off + 14 > size:
            raise GdbError("字段描述段偏移越界")
        fh.seek(off)
        sec = fh.read(14)
        if len(sec) < 14:
            raise GdbError("字段描述段不完整")
        desc_len = _u32(sec, 0)
        need = 14 + max(0, desc_len - 10)      # GDAL 口径：段实际占用 desc_len+4
        fh.seek(off)
        region = fh.read(min(need, size - off, cap))
    if len(region) < 14:
        raise GdbError("字段描述段读取失败")
    return head, region


def _parse_fields(region):
    """解析字段描述段（region 以 14 字节二级头开始）。

    返回 (fields, 几何类型名, has_z, has_m, wkt, extent)。
    """
    if len(region) < 14:
        raise GdbError("字段描述段过短")
    geom_type_code = region[8]
    geom_flags = region[11]
    n_fields = _u16(region, 12)
    has_z = (geom_flags & (1 << 7)) != 0
    has_m = (geom_flags & (1 << 6)) != 0

    p = 14
    fields = []
    wkt = ""
    extent = None
    try:
        for i in range(n_fields):
            f = GdbField()
            f.index = i
            nl = region[p]
            p += 1
            f.name = _read_utf16(region, p, nl)
            p += 2 * nl
            al = region[p]
            p += 1
            f.alias = _read_utf16(region, p, al)
            p += 2 * al
            t = region[p]
            p += 1
            f.type_code = t
            f.type_name, f.type_cn = FIELD_TYPES.get(t, ("Type%d" % t, "未知类型%d" % t))
            f.alias_empty = (al == 0)

            if t == _T_STRING:
                f.width = _u32(region, p)
                flags = region[p + 4]
                p += 5
                deflen, p = _varuint(region, p)
                f.nullable = (flags & 0x01) != 0
                f.required = (flags & 0x02) != 0
                if deflen:
                    raw = region[p:p + deflen]
                    try:
                        f.default_value = raw.decode("utf-8", "replace")
                    except Exception:
                        f.default_value = ""
                    p += deflen
            elif t in _T_NO_WIDTH:
                flags = region[p + 1]
                f.nullable = (flags & 0x01) != 0
                f.required = (flags & 0x02) != 0
                p += 2
            elif t in (_T_GEOMETRY, _T_RASTER):
                f.is_geometry = (t == _T_GEOMETRY)
                flags = region[p + 1]
                f.nullable = (flags & 0x01) != 0
                f.required = (flags & 0x02) != 0
                p += 2
                if t == _T_RASTER:
                    n = region[p]
                    p += 1 + 2 * n
                wkt_len = _u16(region, p)
                if wkt_len:
                    wkt = region[p + 2:p + 2 + wkt_len].decode("utf-16-le", "replace")
                p += 2 + wkt_len
                gflags = region[p]
                p += 1
                gz = (gflags & 4) != 0
                gm = (gflags & 2) != 0
                p += 8 * 3                    # XOrigin / YOrigin / XYScale
                if gm:
                    p += 8 * 2
                if gz:
                    p += 8 * 2
                p += 8                        # XYTolerance
                if gm:
                    p += 8
                if gz:
                    p += 8
                if t == _T_RASTER:
                    p += 1
                else:
                    vals = struct.unpack_from("<4d", region, p)
                    extent = tuple(vals)
                    p += 8 * 4                # XMin / YMin / XMax / YMax
                    if has_z:
                        p += 8 * 2
                    if has_m:
                        p += 8 * 2
                    p += 1
                    ngrid = _u32(region, p)
                    p += 4 + 8 * ngrid
            else:
                flags = region[p + 1]
                deflen = region[p + 2]
                f.nullable = (flags & 0x01) != 0
                f.required = (flags & 0x02) != 0
                p += 3
                if deflen:
                    f.default_value = _decode_scalar_default(t, region[p:p + deflen])
                    p += deflen

            if f.width is None:
                if t == 0:
                    f.width = 2
                elif t in (1, 2):
                    f.width = 4
                elif t in (3, 13, 14, 15, 16):
                    f.width = 8

            if not f.alias:               # 与 ArcGIS 一致：无别名时取字段名
                f.alias = f.name
            fields.append(f)
    except (IndexError, struct.error) as exc:
        raise GdbError("字段定义解析异常（第 %d 个字段）：%s" % (len(fields) + 1, exc))

    return (fields, GEOM_TYPES.get(geom_type_code, "unknown(%d)" % geom_type_code),
            has_z, has_m, wkt, extent)


def _decode_scalar_default(t, raw):
    try:
        if t == 0 and len(raw) >= 2:
            return str(struct.unpack_from("<h", raw, 0)[0])
        if t == 1 and len(raw) >= 4:
            return str(struct.unpack_from("<i", raw, 0)[0])
        if t == 2 and len(raw) >= 4:
            return str(round(struct.unpack_from("<f", raw, 0)[0], 8))
        if t == 3 and len(raw) >= 8:
            return str(round(struct.unpack_from("<d", raw, 0)[0], 12))
        if t == 13 and len(raw) >= 8:
            return str(struct.unpack_from("<q", raw, 0)[0])
    except Exception:
        return ""
    return ""


def _read_tablx_offsets(gdb_dir, file_id):
    """读取 a%08x.gdbtablx，返回 {行号(0-based): 记录在 .gdbtable 中的偏移}。

    头部 16 字节：版本(u32)、1024块数(u32)、有效记录数(i32)、条目字节数(u32,4~6)。
    条目自偏移 16 起，每块 1024 条；若 trailer 带 block map，则只存非空块条目。
    """
    path = os.path.join(gdb_dir, "a%08x.gdbtablx" % file_id)
    if not os.path.isfile(path):
        return {}
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 16:
        return {}
    ver = _u32(data, 0)
    n_blocks = _u32(data, 4) if ver == 3 else _u64(data, 4)
    off_size = _u32(data, 12)
    if off_size < 4 or off_size > 6 or n_blocks <= 0 or n_blocks > 100000:
        return {}

    entries_end = 16 + off_size * 1024 * n_blocks
    block_map = None
    if entries_end + 8 <= len(data):
        n_bits = _u32(data, entries_end + 4)
        need = entries_end + 8 + (n_bits + 7) // 8
        if 0 < n_bits <= n_blocks and need <= len(data):
            block_map = data[entries_end + 8:need]

    def present(b):
        if block_map is None:
            return True
        idx = b // 8
        return idx < len(block_map) and (block_map[idx] >> (b % 8)) & 1

    before = {}
    cnt = 0
    for b in range(n_blocks):
        before[b] = cnt
        if present(b):
            cnt += 1

    offsets = {}
    for b in range(n_blocks):
        if not present(b):
            continue
        base = before[b] * 1024
        for i in range(1024):
            pos = 16 + off_size * (base + i)
            if pos + off_size > len(data):
                break
            off = int.from_bytes(data[pos:pos + off_size], "little")
            if off:
                offsets[b * 1024 + i] = off
    return offsets


def _read_system_catalog(gdb_dir):
    """解析 GDB_SystemCatalog，返回 {表ID: 表名}。"""
    path = os.path.join(gdb_dir, "a00000001.gdbtable")
    if not os.path.isfile(path):
        return {}
    offsets = _read_tablx_offsets(gdb_dir, 1)
    if not offsets:
        return {}

    mapping = {}
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        for row, off in sorted(offsets.items()):
            if off + 5 > size:
                continue
            fh.seek(off)
            buf = fh.read(4)
            if len(buf) < 4:
                break
            raw = struct.unpack_from("<i", buf, 0)[0]
            if raw < 0:                    # 长度为负 = 已删除记录
                continue
            if raw < 5 or off + raw > size:
                continue
            body = fh.read(raw - 4)
            if not body:
                continue
            ln = body[0]
            if ln == 0 or 1 + ln > len(body):
                continue
            try:
                name = body[1:1 + ln].decode("utf-8")
            except UnicodeDecodeError:
                continue
            if name:
                mapping[row + 1] = name
    return mapping


def read_gdb(gdb_path):
    """解析一个 FileGDB 目录，返回 (tables, warnings)。"""
    tables = []
    warnings = []
    if not os.path.isdir(gdb_path):
        raise GdbError("不是有效的 .gdb 目录：%s" % gdb_path)
    if not os.path.isfile(os.path.join(gdb_path, "a00000001.gdbtable")):
        raise GdbError("目录内缺少 a00000001.gdbtable，可能不是 FileGDB")

    name_map = _read_system_catalog(gdb_path)
    if not name_map:
        warnings.append("未能解析系统表 GDB_SystemCatalog，图层名将以文件号显示")

    files = []
    for fn in sorted(os.listdir(gdb_path)):
        low = fn.lower()
        if low.startswith("a") and low.endswith(".gdbtable"):
            try:
                fid = int(fn[1:9], 16)
            except ValueError:
                continue
            files.append((fid, fn))

    for fid, fn in sorted(files):
        if name_map and fid not in name_map:
            continue                     # 已删除对象遗留的物理文件
        name = name_map.get(fid, "a%08x" % fid)
        if name.startswith("GDB_"):
            continue
        t = GdbTable()
        t.name = name
        t.file_id = fid
        t.path = os.path.join(gdb_path, fn)
        try:
            head, region = _load_table_header(t.path)
            (t.fields, t.geometry_type, t.has_z, t.has_m,
             t.wkt, t.extent) = _parse_fields(region)
            if t.extent is not None and t.wkt:
                t.extent_source = "gdb"
            ver = _u32(head, 0)
            if ver == 3:
                t.record_count = _u32(head, 4)
            else:
                with open(t.path, "rb") as fh:
                    fh.seek(16)
                    t.record_count = struct.unpack_from("<q", fh.read(8), 0)[0]
            t.is_feature_class = any(f.is_geometry for f in t.fields)

            if any(f.type_code == _T_RASTER for f in t.fields):
                t.kind = "RasterDataset"
            elif name.lower().startswith("fras_") or (
                    t.fields and t.fields[0].name.lower() in ("raster_id", "rasterband_id")):
                t.kind = "RasterInternal"
            elif t.is_feature_class:
                t.kind = "FeatureClass"
            else:
                t.kind = "Table"
        except Exception as exc:
            t.error = str(exc)
            warnings.append("%s：解析失败（%s）" % (name, exc))
        tables.append(t)
    return tables, warnings


if __name__ == "__main__":
    import sys
    gdb = sys.argv[1]
    tabs, warns = read_gdb(gdb)
    for w in warns:
        print("[warn]", w)
    for t in tabs:
        print("\n== %s [%s] %s，%d 字段，%d 要素" %
              (t.name, t.kind, t.geometry_type, len(t.fields), t.record_count))
        print("   WKT:", (t.wkt[:90] + "...") if len(t.wkt) > 90 else t.wkt)
        print("   extent:", t.extent)
        for f in t.fields:
            print("   %-14s %-14s %-12s w=%s n=%s r=%s" % (
                f.name, f.alias, f.type_name, f.width, f.nullable, f.required))
