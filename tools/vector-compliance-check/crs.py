# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""坐标系（WKT）解析与判定 —— 纯标准库实现。

判定口径（国土空间数据入仓场景，可按当地要求调整）：
  * 国家2000 —— 基准面为 CGCS2000（含地理坐标系 EPSG:4490 与高斯-克吕格投影）
  * 地方2000 —— 基准面 CGCS2000 + 名称/基准面命中地方关键字，或中央经线等于配置的地方参数
  * 无坐标系 —— .prj 缺失，或 FileGDB 中存的是 ESRI 未知坐标系 GUID
  * 其他 —— 西安80、北京54、WGS84、UTM、本地坐标系等

> 地方坐标系参数（LOCAL_CRS_*）在本文件顶部配置，默认值是占位示例，使用前请改为当地参数。

同时用图层范围做“定义与实际坐标值是否匹配”的交叉校核。
"""
import math
import re

UNKNOWN_GUID_MARK = "B286C06B-0879-11D2-AACA-00C04FA33C20"

# ===== 地方城市坐标系配置（占位示例，请按项目所在地修改）=====
# 判定规则：基准面 CGCS2000 的投影坐标系，且满足以下任一条件即判为地方 2000：
#   1) PROJCS 名称或基准面名称包含 LOCAL_CRS_KEYS 中的任一关键字
#   2) 中央经线（度）与 LOCAL_CRS_CM 的差值小于 LOCAL_CRS_CM_TOL
LOCAL_CRS_LABEL = "地方2000"
LOCAL_CRS_KEYS = ("local_2000", "local2000", "本地2000", "地方2000")
LOCAL_CRS_CM = 117.5          # 占位示例（非真实参数）：请改为当地城市坐标系的中央经线（十进制度）
LOCAL_CRS_CM_TOL = 0.02
LOCAL_CRS_HINT = "地方城市坐标系（如地方2000）"

_RE = {
    "head": re.compile(r'^\s*(PROJCS|GEOGCS|PROJCRS|GEOGCRS|LOCAL_CS|COMPD_CS|BOUNDCRS)\s*\[\s*"([^"]*)"', re.I),
    "datum": re.compile(r'DATUM\s*\[\s*"([^"]*)"', re.I),
    "spheroid": re.compile(r'SPHEROID\s*\[\s*"([^"]*)"\s*,\s*([-\d.eE+]+)\s*,\s*([-\d.eE+]+)', re.I),
    "projection": re.compile(r'PROJECTION\s*\[\s*"([^"]*)"', re.I),
    "param": re.compile(r'PARAMETER\s*\[\s*"([^"]+)"\s*,\s*([-\d.eE+]+)\s*\]', re.I),
    "unit": re.compile(r'UNIT\s*\[\s*"([^"]+)"\s*,\s*([-\d.eE+]+)\s*\]', re.I),
    "primem": re.compile(r'PRIMEM\s*\[\s*"([^"]+)"', re.I),
    "authority": re.compile(r'AUTHORITY\s*\[\s*"([^"]+)"\s*,\s*"([^"]+)"\s*\]', re.I),
}

PROJ_CN = {
    "gauss_kruger": "高斯-克吕格投影",
    "transverse_mercator": "高斯-克吕格（横轴墨卡托）投影",
    "mercator": "墨卡托投影",
    "lambert_conformal_conic": "兰伯特等角圆锥投影",
    "albers": "阿尔伯斯等积圆锥投影",
    "utm": "UTM 投影",
}

DATUM_RULES = [
    ("CGCS2000", ("china_2000", "china2000", "cgcs2000", "2000国家大地坐标系", "china_geodetic_coordinate_system_2000")),
    ("西安80", ("xian_1980", "xian1980", "西安80", "1980西安坐标系")),
    ("北京54", ("beijing_1954", "beijing1954", "北京54", "1954北京坐标系")),
    ("WGS84", ("wgs_1984", "wgs1984", "wgs_84")),
    (LOCAL_CRS_LABEL, LOCAL_CRS_KEYS),
]


def _norm(s):
    return re.sub(r'[^0-9a-z\u4e00-\u9fff]', '_', (s or "").lower())


def fmt_degree(v):
    """十进制度转度分秒字符串，如 117.5 -> 117°30′00.00″"""
    if v is None:
        return ""
    neg = v < 0
    v = abs(v)
    d = int(v)
    m = int(round((v - d) * 60, 6))
    if m >= 60:
        d += 1
        m -= 60
    s = (v - d - m / 60.0) * 3600
    return "%s%d°%02d′%05.2f″" % ("-" if neg else "", d, m, s)


def parse_wkt(wkt):
    """把 WKT 解析成关键要素字典；无法识别返回 None。"""
    if not wkt:
        return None
    text = wkt.strip().strip("\x00").lstrip("\ufeff")
    if not text:
        return None
    if UNKNOWN_GUID_MARK.lower() in text.lower():
        return None
    if text.startswith("{"):            # ESRI 的空间参考 GUID，非 WKT
        return None
    m = _RE["head"].search(text)
    if not m:
        return None
    kind_raw = m.group(1).upper()
    info = {
        "wkt_type": kind_raw,
        "name": m.group(2).strip(),
        "kind": "投影" if kind_raw in ("PROJCS", "PROJCRS") else ("地理" if kind_raw in ("GEOGCS", "GEOGCRS") else "本地"),
        "datum": "",
        "spheroid": "",
        "projection": "",
        "params": {},
        "unit": "",
        "unit_factor": None,
        "primem": "",
    }
    dm = _RE["datum"].search(text)
    if dm:
        info["datum"] = dm.group(1).strip()
    sm = _RE["spheroid"].search(text)
    if sm:
        info["spheroid"] = sm.group(1).strip()
        try:
            info["spheroid_a"] = float(sm.group(2))
            info["spheroid_inv_f"] = float(sm.group(3))
        except ValueError:
            pass
    pm = _RE["projection"].search(text)
    if pm:
        info["projection"] = pm.group(1).strip()
    for k, v in _RE["param"].findall(text):
        try:
            info["params"][k.strip().lower()] = float(v)
        except ValueError:
            pass
    units = _RE["unit"].findall(text)
    if units:
        info["unit"], uf = units[-1][0].strip(), units[-1][1]
        try:
            info["unit_factor"] = float(uf)
        except ValueError:
            info["unit_factor"] = None
    prm = _RE["primem"].search(text)
    if prm:
        info["primem"] = prm.group(1).strip()
    auth = _RE["authority"].findall(text)
    if auth:
        info["authority"] = "%s:%s" % (auth[-1][0], auth[-1][1])
    return info


def _datum_group(datum, name):
    nd = _norm(datum)
    nn = _norm(name)
    for label, keys in DATUM_RULES:
        for k in keys:
            if k in nd or k in nn:
                return label
    return ""


def _geom_unit(info):
    """返回 (单位中文, 是否经纬度)。"""
    unit = (info.get("unit") or "").lower()
    factor = info.get("unit_factor")
    if info["kind"] == "地理":
        return "度", True
    if "meter" in unit or "metre" in unit or (factor is not None and abs(factor - 1.0) < 1e-9):
        return "米", False
    if "foot" in unit or "feet" in unit:
        return "英尺", False
    return info.get("unit") or "未知单位", False


def _proj_cn(name):
    return PROJ_CN.get(_norm(name).strip("_"), name)


def describe_crs(wkt, source="", source_type=""):
    """把 WKT 判成 {category, kind, name, datum, ...}。source: .prj / gdb。"""
    result = {
        "category": "无坐标系",
        "kind": "未知",
        "name": "",
        "datum": "",
        "datum_group": "",
        "projection": "",
        "central_meridian": "",
        "central_meridian_deg": None,
        "false_easting": None,
        "unit": "",
        "is_geographic": None,
        "wkt_type": "",
        "source": source,
        "basis": "",
        "note": "",
        "authority": "",
    }
    info = parse_wkt(wkt)
    if info is None:
        if (wkt or "").strip().startswith("{"):
            result["basis"] = "FileGDB 空间参考为 ESRI 未知坐标系标记（GUID），等同于未定义坐标系"
        elif not (wkt or "").strip():
            if source_type == "Shapefile":
                result["basis"] = "缺少 .prj 文件，无空间参考定义"
            elif source_type == "FileGDB":
                result["basis"] = "FileGDB 几何字段未写入空间参考"
            else:
                result["basis"] = "无空间参考定义"
        else:
            result["basis"] = "空间参考定义无法解析：%s" % (wkt or "")[:80]
        result["note"] = "需补充坐标系后再入仓"
        return result

    unit_cn, is_geo = _geom_unit(info)
    group = _datum_group(info["datum"], info["name"])
    result.update({
        "kind": info["kind"],
        "name": info["name"],
        "datum": info["datum"],
        "datum_group": group,
        "projection": info["projection"],
        "wkt_type": info["wkt_type"],
        "unit": unit_cn,
        "is_geographic": is_geo,
        "authority": info.get("authority", ""),
    })

    cm = info["params"].get("central_meridian")
    if cm is not None:
        result["central_meridian"] = "%s（%.5f°）" % (fmt_degree(cm), cm)
        result["central_meridian_deg"] = cm
    fe = info["params"].get("false_easting")
    if fe is not None:
        result["false_easting"] = fe

    if info["kind"] == "地理":
        if group == "CGCS2000":
            result["category"] = "国家2000"
            result["basis"] = "GEOGCS，基准面 %s，地理坐标系（经纬度，单位度）" % info["datum"]
        elif group:
            result["category"] = "其他"
            result["basis"] = "GEOGCS，基准面 %s（非国家2000）" % (info["datum"] or info["name"])
        else:
            result["category"] = "其他"
            result["basis"] = "GEOGCS，基准面 %s 无法归入国家2000" % (info["datum"] or info["name"])
    elif info["kind"] == "投影":
        proj_cn = _proj_cn(info["projection"])
        params_cn = []
        if cm is not None:
            params_cn.append("中央经线 %s" % fmt_degree(cm))
        if fe is not None:
            params_cn.append("东偏 %.0f m" % fe)
        detail = "，".join(params_cn)
        if group == "CGCS2000":
            nn = _norm(info["name"]) + "_" + _norm(info["datum"])
            by_name = any(k in nn for k in LOCAL_CRS_KEYS)
            by_cm = cm is not None and abs(cm - LOCAL_CRS_CM) < LOCAL_CRS_CM_TOL
            if by_name or by_cm:
                result["category"] = LOCAL_CRS_LABEL
                result["basis"] = ("PROJCS 名称/中央经线符合%s城市坐标系（%s，基准面 %s%s）"
                                   % (LOCAL_CRS_LABEL, proj_cn, info["datum"], ("，" + detail) if detail else ""))
            else:
                result["category"] = "国家2000"
                result["basis"] = ("PROJCS，基准面 %s，%s%s"
                                   % (info["datum"], proj_cn, ("，" + detail) if detail else ""))
        elif group == LOCAL_CRS_LABEL:
            result["category"] = LOCAL_CRS_LABEL
            result["basis"] = "PROJCS 名称标识为%s（%s%s）" % (LOCAL_CRS_LABEL, proj_cn, ("，" + detail) if detail else "")
        elif group:
            result["category"] = "其他"
            result["basis"] = "PROJCS，基准面 %s（%s%s）" % (info["datum"] or info["name"], proj_cn,
                                                        ("，" + detail) if detail else "")
        else:
            result["category"] = "其他"
            result["basis"] = "PROJCS，基准面无法识别（%s，%s）" % (info["datum"] or info["name"], proj_cn)
    else:
        result["category"] = "其他"
        result["basis"] = "%s（非标准地理/投影坐标系）" % info["wkt_type"]

    return result


def check_extent(crs, extent):
    """校核坐标系定义与实际坐标范围是否自洽，返回 [(级别, 描述, 建议)]。"""
    issues = []
    if not extent:
        return issues
    try:
        xmin, ymin, xmax, ymax = [float(v) for v in extent]
    except (TypeError, ValueError):
        return issues
    if not all(math.isfinite(v) for v in (xmin, ymin, xmax, ymax)):
        return issues                        # 空图层常写入 NaN，不参与校核
    if not any((xmin, ymin, xmax, ymax)):
        return issues
    if max(abs(xmin), abs(ymin), abs(xmax), abs(ymax)) > 1e10:
        return issues                        # 明显的占位/异常范围，不参与校核
    if xmax < xmin or ymax < ymin:      # 点图层宽高为 0，仍属有效范围
        return issues

    is_geo = crs.get("is_geographic")
    looks_geo = (-180 <= xmin and xmax <= 180 and -90 <= ymin and ymax <= 90)
    looks_proj = max(abs(xmin), abs(xmax)) > 1000 or max(abs(ymin), abs(ymax)) > 1000

    if is_geo is True and not looks_geo:
        issues.append(("严重",
                       "坐标系定义为经纬度，但坐标范围为 X %.1f~%.1f、Y %.1f~%.1f，超出经纬度范围，疑似实际存储的是投影坐标"
                       % (xmin, xmax, ymin, ymax),
                       "核对数据是否被错误写出（prj 与实际坐标不一致），必要时重新定义坐标系"))
    elif is_geo is False and not looks_proj:
        issues.append(("严重",
                       "坐标系定义为投影坐标（米），但坐标范围为 X %.4f~%.4f、Y %.4f~%.4f，量级与米制不符，疑似实际存储的是经纬度"
                       % (xmin, xmax, ymin, ymax),
                       "核对坐标系定义；若为经纬度数据应改用国家2000地理坐标系"))
    elif is_geo is None:                     # 无坐标系，仅推断坐标形态
        if looks_geo:
            issues.append(("提示",
                           "未定义坐标系，坐标范围 X %.4f~%.4f、Y %.4f~%.4f 呈经纬度量级，疑似国家2000地理坐标系"
                           % (xmin, xmax, ymin, ymax),
                           "按实际坐标形态补充坐标系定义（补 .prj 或在 gdb 中设置空间参考）"))
        elif looks_proj:
            issues.append(("提示",
                           "未定义坐标系，坐标范围 X %.1f~%.1f、Y %.1f~%.1f 呈投影坐标量级，疑似高斯-克吕格投影"
                           % (xmin, xmax, ymin, ymax),
                           "确认投影参数后补充坐标系定义（本地常见为%s）" % LOCAL_CRS_HINT))
    return issues


def fmt_extent(extent):
    if not extent:
        return ""
    try:
        xmin, ymin, xmax, ymax = [float(v) for v in extent]
    except (TypeError, ValueError):
        return ""
    if not all(math.isfinite(v) for v in (xmin, ymin, xmax, ymax)):
        return ""
    if not any((xmin, ymin, xmax, ymax)) or xmax < xmin or ymax < ymin:
        return ""
    if max(abs(xmin), abs(ymin), abs(xmax), abs(ymax)) > 1e10:
        return ""
    return "X %.4f~%.4f，Y %.4f~%.4f" % (xmin, xmax, ymin, ymax)


if __name__ == "__main__":
    samples = [
        'GEOGCS["GCS_China_Geodetic_Coordinate_System_2000",DATUM["D_China_2000",SPHEROID["CGCS2000",6378137.0,298.257222101]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]',
        'PROJCS["CGCS2000_3_Degree_GK_CM_117E",GEOGCS["GCS_China_Geodetic_Coordinate_System_2000",DATUM["D_China_2000",SPHEROID["CGCS2000",6378137.0,298.257222101]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Gauss_Kruger"],PARAMETER["False_Easting",500000.0],PARAMETER["Central_Meridian",117.0],PARAMETER["Scale_Factor",1.0],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
        'PROJCS["Xian_1980_3_Degree_GK_CM_117E",GEOGCS["GCS_Xian_1980",DATUM["D_Xian_1980",SPHEROID["Xian_1980",6378140.0,298.257]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Gauss_Kruger"],PARAMETER["False_Easting",500000.0],PARAMETER["Central_Meridian",117.0],PARAMETER["Scale_Factor",1.0],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
        '{B286C06B-0879-11D2-AACA-00C04FA33C20}',
    ]
    for s in samples:
        r = describe_crs(s, "test")
        print(r["category"], "|", r["kind"], "|", r["name"], "|", r["basis"])
