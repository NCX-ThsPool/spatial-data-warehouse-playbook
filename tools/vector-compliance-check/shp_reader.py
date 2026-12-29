# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""Shapefile（.shp + .dbf + .prj + .cpg）元数据解析 —— 纯标准库实现。

Shapefile 本身没有"字段别名"概念（ArcGIS 中别名恒等于字段名），
若同目录存在 .shp.xml 元数据，则从中补读字段别名。

合规检查额外需要：
  * .prj 空间参考 WKT（缺失即"无坐标系"）
  * .cpg 编码声明（缺失时按 GBK 解析，中文可能被误读）
  * .shp 头中的图层范围，用于校核坐标系定义与坐标值是否匹配
"""
import os
import struct
import xml.etree.ElementTree as ET

SHAPEFILE_TYPES = {
    0: "Null Shape",
    1: "Point",
    3: "PolyLine",
    5: "Polygon",
    8: "MultiPoint",
    11: "PointZ",
    13: "PolyLineZ",
    15: "PolygonZ",
    18: "MultiPointZ",
    21: "PointM",
    23: "PolyLineM",
    25: "PolygonM",
    28: "MultiPatch",
}

DBF_TYPES = {
    "C": ("String", "文本"),
    "N": ("Double", "数值"),
    "F": ("Double", "浮点"),
    "D": ("Date", "日期"),
    "L": ("Boolean", "逻辑"),
    "M": ("Memo", "备注"),
    "I": ("Integer", "长整型"),
    "B": ("Double", "双精度"),
    "T": ("Datetime", "日期时间"),
    "Y": ("Currency", "货币"),
    "@": ("Timestamp", "时间戳"),
    "O": ("Double", "双精度"),
    "+": ("Integer", "自增"),
    "G": ("Binary", "二进制"),
    "P": ("Binary", "二进制"),
}


class ShpField(object):
    __slots__ = ("index", "name", "alias", "type_name", "type_cn",
                 "width", "precision", "nullable", "default_value", "domain",
                 "alias_empty")

    def __init__(self, index=0, name="", alias="", type_name="", type_cn="",
                 width=None, precision=None):
        self.index = index
        self.name = name
        self.alias = alias
        self.alias_empty = True      # Shapefile 无别名机制，恒为 True
        self.type_name = type_name
        self.type_cn = type_cn
        self.width = width
        self.precision = precision
        self.nullable = True
        self.default_value = ""
        self.domain = ""


class ShpLayer(object):
    def __init__(self):
        self.name = ""
        self.path = ""
        self.fields = []
        self.geometry_type = ""
        self.record_count = 0
        self.is_feature_class = True
        self.kind = "FeatureClass"
        self.error = ""
        self.wkt = ""
        self.prj_path = ""
        self.cpg = ""                # .cpg 声明的原始文本，空=未声明
        self.encoding = ""           # 实际解析属性用的编码
        self.extent = None           # (xmin, ymin, xmax, ymax)
        self.extent_source = ""


def _sidecar(shp_path, *exts):
    """按扩展名（忽略大小写）查找同名附属文件。"""
    base = os.path.splitext(shp_path)[0]
    for ext in exts:
        p = base + ext
        if os.path.isfile(p):
            return p
    return ""


def _read_cpg(shp_path):
    """读取 .cpg 编码声明，返回 (Python 编码名, 原始文本)。"""
    p = _sidecar(shp_path, ".cpg", ".CPG")
    if not p:
        return "gb18030", ""
    try:
        with open(p, "r", encoding="ascii", errors="ignore") as fh:
            txt = fh.read().strip()
    except Exception:
        return "gb18030", ""
    if not txt:
        return "gb18030", ""
    t = txt.upper().replace("-", "").replace(" ", "")
    if t in ("UTF8", "65001"):
        return "utf-8", txt
    if t in ("GBK", "936", "GB2312", "GB18030", "CP936"):
        return "gb18030", txt
    if t.isdigit():
        return "cp" + t, txt
    return txt, txt


def read_prj(shp_path):
    """读取 .prj 中的 WKT；文件缺失返回空字符串。"""
    p = _sidecar(shp_path, ".prj", ".PRJ")
    if not p:
        return "", ""
    try:
        with open(p, "rb") as fh:
            raw = fh.read()
    except Exception:
        return "", p
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return raw.decode(enc).strip().strip("\x00"), p
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", "ignore").strip(), p


def _read_shp_xml_aliases(shp_path):
    """从 .shp.xml 中尽力提取 字段名 -> 别名。"""
    base = os.path.splitext(shp_path)[0]
    aliases = {}
    for ext in (".shp.xml", ".SHP.XML"):
        p = base + ext
        if not os.path.isfile(p):
            continue
        try:
            tree = ET.parse(p)
        except Exception:
            continue
        for node in tree.iter():
            tag = node.tag.split("}")[-1].lower()
            if tag != "field":
                continue
            name = alias = ""
            for child in node:
                ctag = child.tag.split("}")[-1].lower()
                if ctag in ("name", "fieldname"):
                    name = (child.text or "").strip()
                elif ctag in ("alias", "aliasname"):
                    alias = (child.text or "").strip()
            if name and alias:
                aliases[name.lower()] = alias
    return aliases


def read_shp(shp_path):
    """解析一个 Shapefile，返回 ShpLayer。"""
    layer = ShpLayer()
    base = os.path.splitext(shp_path)[0]
    layer.name = os.path.basename(base)
    layer.path = shp_path

    if not os.path.isfile(shp_path):
        layer.error = "文件不存在"
        return layer

    # 几何类型 + 图层范围
    try:
        with open(shp_path, "rb") as fh:
            head = fh.read(100)
        if len(head) >= 36:
            code = struct.unpack_from("<i", head, 32)[0]
            layer.geometry_type = SHAPEFILE_TYPES.get(code, "Unknown(%d)" % code)
            layer.is_feature_class = code != 0
            if not layer.is_feature_class:
                layer.kind = "Table"
        if len(head) >= 68:
            layer.extent = struct.unpack_from("<4d", head, 36)
            layer.extent_source = "shp"
    except Exception as exc:
        layer.error = "读取 .shp 失败：%s" % exc

    layer.wkt, layer.prj_path = read_prj(shp_path)

    dbf = _sidecar(shp_path, ".dbf", ".DBF", ".Dbf")
    if not dbf:
        layer.error = (layer.error + "；" if layer.error else "") + "缺少同名 .dbf 文件"
        return layer

    enc, cpg_txt = _read_cpg(shp_path)
    layer.encoding = enc
    layer.cpg = cpg_txt
    try:
        with open(dbf, "rb") as fh:
            data = fh.read()
    except Exception as exc:
        layer.error = "读取 .dbf 失败：%s" % exc
        return layer

    if len(data) < 32:
        layer.error = ".dbf 文件损坏"
        return layer

    n_records = struct.unpack_from("<I", data, 4)[0]
    header_len = struct.unpack_from("<H", data, 8)[0]
    layer.record_count = n_records

    xml_aliases = _read_shp_xml_aliases(shp_path)

    pos = 32
    idx = 0
    while pos + 32 <= header_len and pos + 32 <= len(data):
        raw = data[pos:pos + 32]
        if raw[0] == 0x0D:
            break
        name_bytes = raw[:11].split(b"\x00")[0]
        try:
            name = name_bytes.decode(enc)
        except Exception:
            name = name_bytes.decode("latin-1", "ignore")
        name = name.strip()
        ftype = chr(raw[11])
        flen = raw[16]
        fdec = raw[17]
        if not name:
            break
        tname, tcn = DBF_TYPES.get(ftype.upper(), ("Unknown(%s)" % ftype, "未知"))
        f = ShpField(index=idx, name=name, alias=name, type_name=tname,
                     type_cn=tcn, width=flen, precision=fdec if ftype.upper() in ("N", "F") else None)
        if name.lower() in xml_aliases:
            f.alias = xml_aliases[name.lower()]
            f.alias_empty = False
        layer.fields.append(f)
        idx += 1
        pos += 32
    return layer
