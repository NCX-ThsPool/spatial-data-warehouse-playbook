# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# 项目：spatial-data-warehouse-study-notes（数据仓学习笔记 · 配套练习工具）
# 作者 / 维护：NCX-ThsPool  (https://github.com/NCX-ThsPool)
# 仓库：https://github.com/NCX-ThsPool/spatial-data-warehouse-study-notes
# 声明：个人学习研究用途的非官方示例代码，按“现状”提供，不构成任何明示或暗示
#       的担保，亦不代表任何单位或项目立场；使用、修改与再分发请保留本标识。
# 水印 · 仅供学习参考 ｜ 个人研究整理 · 非真实项目案例 · 请勿商用
# -----------------------------------------------------------------------------
"""字段层面合规规则：乱码识别、中英文对应、命名与语义核对 —— 纯标准库实现。

乱码识别不只做字符集猜测，还会尝试"反解"：
    latin-1 / cp1252 解码后的字符串 → 重新编码 → 按 GB18030 或 UTF-8 解码
若能还原出含中文的文本，说明原文是被错误解码的中文，并直接给出推测结果，
方便在报告里写"疑似『标识码』，建议改为『标识码』"。
"""
import re
import unicodedata

# 典型的 GBK 被按 Latin-1 解读后出现的字符（不含 ° ² ³ 等可能在正常别名里出现的符号）
_MOJIBAKE_CHARS = set(
    "ÃÂÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞß"
    "ãäåæçèéêëìíîïðñòóôõöøùúûüýþÿ"
    "±¼½¾¿¡¢£¤¥¦§¨©ª«¬®¯±µ¶·¸¹º»"
)

_CTRL_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
_ASCII_RE = re.compile(r'^[\x20-\x7e]*$')
_CJK_RE = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]')
_PUA_RE = re.compile(r'[\ue000-\uf8ff]')
_FULLWIDTH_RE = re.compile(r'[\uff01-\uff5e\u3000]')
_BAD_NAME_RE = re.compile(r'[^0-9A-Za-z_\u4e00-\u9fff]')
_DEFAULT_NAME_RE = re.compile(r'^(FIELD|F|TEXT|NUM)\d*$', re.I)

# 常见字段缩写 -> (允许的中文关键词, 标准中文名)
FIELD_GLOSSARY = {
    "BSM": (("标识",), "标识码"),
    "YSDM": (("要素", "代码"), "要素代码"),
    "TBBH": (("图斑", "编号"), "图斑编号"),
    "TBMJ": (("图斑", "面积"), "图斑面积"),
    "ZDMJ": (("宗地", "面积"), "宗地面积"),
    "XZQDM": (("行政区", "区划", "代码"), "行政区代码"),
    "XZQMC": (("行政区", "区划", "名称"), "行政区名称"),
    "XZQ": (("行政区", "区划"), "行政区"),
    "QSDWDM": (("权属", "单位", "代码"), "权属单位代码"),
    "QSDWMC": (("权属", "单位", "名称"), "权属单位名称"),
    "DLBM": (("地类", "编码", "代码"), "地类编码"),
    "DLMC": (("地类", "名称"), "地类名称"),
    "MC": (("名称",), "名称"),
    "MJ": (("面积",), "面积"),
    "BZ": (("备注", "说明"), "备注"),
    "ID": (("标识", "编号", "序号"), "标识"),
    "FID": (("标识", "编号"), "要素标识"),
    "OBJECTID": (("对象", "标识"), "对象标识"),
    "OID": (("对象", "标识"), "对象标识"),
    "NAME": (("名称",), "名称"),
    "AREA": (("面积",), "面积"),
    "LENGTH": (("长度",), "长度"),
    "CODE": (("代码", "编码"), "代码"),
    "TYPE": (("类型", "类别"), "类型"),
    "LAYER": (("图层",), "图层"),
    "SHAPE": (("几何", "形状"), "几何"),
    "SHAPE_AREA": (("面积",), "几何面积"),
    "SHAPE_LENGTH": (("长度",), "几何长度"),
    "XZQH": (("行政区", "区划"), "行政区划"),
    "DKBH": (("地块", "编号"), "地块编号"),
    "TBRQ": (("日期", "时间"), "图斑日期"),
}

RESERVED_NAMES = {
    "GLOBALID", "CREATED_DATE", "CREATED_USER", "LAST_EDITED_DATE", "LAST_EDITED_USER",
}

# ArcGIS / Shapefile 自带字段：不是业务字段，不做别名与命名规范要求
SYSTEM_FIELDS = {
    "OBJECTID", "OID", "FID", "SHAPE", "SHAPE_LENGTH", "SHAPE_AREA", "SHAPE_LENG",
    "SHAPE_LEN", "SHAPESTAREA", "SHAPESTLENGTH", "GLOBALID", "CREATED_DATE",
    "CREATED_USER", "LAST_EDITED_DATE", "LAST_EDITED_USER",
}

LEVEL_FATAL = "严重"
LEVEL_WARN = "提示"


# --------------------------------------------------------------------------
# 基础判定
# --------------------------------------------------------------------------
def has_cjk(s):
    return bool(_CJK_RE.search(s or ""))


def is_ascii_text(s):
    return bool(_ASCII_RE.match(s or ""))


def _repair(s):
    """尝试把乱码字符串还原为中文，成功返回 (还原结果, 乱码方向说明)。

    三个方向都要试：
      * Latin-1 / cp1252 反编码 → GB18030/UTF-8 解码（GBK 被当单字节读，典型 ±êÊ¶Âë）
      * GB18030 反编码 → UTF-8 解码（UTF-8 被当 GBK 读，典型 鍚嶇О）
    """
    if not s:
        return None, ""
    for enc in ("latin-1", "cp1252"):
        try:
            raw = s.encode(enc)
        except (UnicodeEncodeError, LookupError):
            continue
        for dec in ("gb18030", "utf-8"):
            try:
                fixed = raw.decode(dec)
            except (UnicodeDecodeError, LookupError):
                continue
            if fixed and fixed != s and has_cjk(fixed):
                return fixed, "中文被按单字节（Latin-1）解码"
    if has_cjk(s):
        try:
            raw = s.encode("gb18030")
        except (UnicodeEncodeError, LookupError):
            return None, ""
        try:
            fixed = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None, ""
        if fixed and fixed != s and has_cjk(fixed):
            return fixed, "中文以 UTF-8 存储却被按 GBK 解码"
    return None, ""


def detect_garbled(text):
    """返回 (是否乱码, 原因, 推测的正确文本)。"""
    s = text or ""
    if not s:
        return False, "", None
    if "\ufffd" in s or "ï¿½" in s:
        guess, _ = _repair(s.replace("\ufffd", ""))
        return True, "含 Unicode 替换字符（U+FFFD），原文编码在此处无法解码", guess
    if "锟斤拷" in s:
        return True, "含典型乱码串“锟斤拷”（GBK 与 UTF-8 反复转换导致）", None
    if re.search(r'\?{3,}', s):
        return True, "含连续问号，疑为编码转换时字符丢失", None
    if _CTRL_RE.search(s):
        return True, "含不可见控制字符", None
    guess, direction = _repair(s)
    if guess:
        return True, "疑似%s" % direction, guess
    bad = sum(1 for ch in s if ch in _MOJIBAKE_CHARS)
    if bad >= 3:
        return True, "含多个西文扩展字符（如 ±Ê¶），疑为中文被错误解码", None
    if _PUA_RE.search(s):
        return True, "含 Unicode 私用区字符（U+E000–U+F8FF），非标准文本", None
    return False, "", None


def _normalize_name(s):
    return re.sub(r'[^0-9A-Za-z_]', '', s or "").upper()


# --------------------------------------------------------------------------
# 单字段检查
# --------------------------------------------------------------------------
def check_field(field, source_type, layer_name):
    """返回 (issues, summary)。

    issues : [{level, category, desc, advice}]
    summary: 报告用的逐字段结论字段
    """
    issues = []
    name = field.name or ""
    alias = field.alias or ""
    alias_is_empty = getattr(field, "alias_empty", False) and alias == name
    gdb = source_type == "FileGDB"

    key = _normalize_name(name)
    if key in SYSTEM_FIELDS:
        # 系统字段（OBJECTID / Shape / Shape_Area 等）不参与业务字段规范检查
        return issues, {
            "zh_state": "系统字段（无需别名）",
            "garble_state": "正常",
            "sem_state": "—",
            "other_state": "",
            "level": "正常",
        }

    def add(level, category, desc, advice):
        issues.append({"level": level, "category": category,
                       "desc": desc, "advice": advice})

    # ---------- 1. 乱码 ----------
    name_garbled, name_reason, name_guess = detect_garbled(name)
    alias_garbled, alias_reason, alias_guess = detect_garbled(alias) if alias != name else (False, "", None)
    garble_state = "正常"
    if name_garbled:
        garble_state = "字段名乱码"
        advice = "按原始编码重新登记字段名（GBK/UTF-8 择一，建议 UTF-8）"
        if name_guess:
            advice += "；疑似应为『%s』" % name_guess
        add(LEVEL_FATAL, "乱码", "字段名乱码：%s（%s）" % (name, name_reason), advice)
    if alias_garbled:
        garble_state = "别名乱码" if not name_garbled else "字段名与别名均乱码"
        advice = "按原始编码重新登记字段别名"
        if alias_guess:
            advice += "；疑似应为『%s』，建议改为『%s』" % (alias_guess, alias_guess)
        add(LEVEL_FATAL, "乱码", "字段别名乱码：%s（%s）" % (alias, alias_reason), advice)

    # ---------- 2. 中英文对应 ----------
    name_has_cjk = has_cjk(name)
    alias_has_cjk = has_cjk(alias)
    name_ascii = is_ascii_text(name) and bool(name)
    alias_ascii = is_ascii_text(alias) and bool(alias)

    if name_garbled or alias_garbled:
        zh_state = "存在乱码，无法判断对应"
    elif not gdb:
        # Shapefile 无别名机制，只记录状态，不作为问题
        if name_has_cjk:
            zh_state = "中文字段名（Shapefile 无别名机制）"
        elif alias and alias != name:
            zh_state = "英文名 + 别名（来自 .shp.xml）"
        else:
            zh_state = "无别名机制（.dbf 字段名直用）"
    elif name_has_cjk and alias_has_cjk:
        zh_state = "字段名为中文、别名为中文"
        add(LEVEL_WARN, "中英文对应", "字段名为中文『%s』，物理字段名建议使用英文或拼音" % name,
            "物理字段名改为英文/拼音，中文名放在字段别名中")
    elif name_has_cjk and alias_ascii:
        zh_state = "中英颠倒（名中文/别名英文）"
        add(LEVEL_WARN, "中英文对应", "字段名为中文『%s』而别名为英文『%s』，中英文位置颠倒" % (name, alias),
            "物理字段名用英文，别名用中文")
    elif name_ascii and alias_has_cjk:
        zh_state = "英文名 → 中文别名"
    elif name_ascii and alias_ascii and alias == name:
        zh_state = "未设中文别名（别名=字段名）"
        if gdb and alias_is_empty:
            zh_hint = FIELD_GLOSSARY.get(key, ("", ""))[1]
            add(LEVEL_WARN, "中英文对应", "字段『%s』未设置字段别名，中英文无对应关系" % name,
                ("补充中文别名（建议『%s』）" % zh_hint) if zh_hint else "补充中文别名")
        elif gdb:
            add(LEVEL_WARN, "中英文对应", "字段别名与字段名相同（均为『%s』），缺少中文名称" % alias,
                "补充中文别名")
    elif name_ascii and alias_ascii:
        zh_state = "英文名 + 英文别名"
        add(LEVEL_WARN, "中英文对应", "字段名『%s』与别名『%s』均为英文，缺少中文名称" % (name, alias),
            "别名改为中文")
    elif not name_ascii and not name_has_cjk:
        zh_state = "含符号或混合字符"
        add(LEVEL_WARN, "中英文对应", "字段名『%s』含符号或全半角混排，无法判断中英文对应" % name,
            "规范为「英文物理名 + 中文别名」")
    else:
        zh_state = "其他"

    # ---------- 3. 语义核对 ----------
    sem_state = "未收录（未做语义判定）"
    key = _normalize_name(name)
    if alias_garbled:
        sem_state = "需先修复乱码后再核对"
    elif key in FIELD_GLOSSARY and alias_has_cjk:
        keywords, standard = FIELD_GLOSSARY[key]
        if any(k in alias for k in keywords):
            sem_state = "一致"
        else:
            sem_state = "不一致（按惯例应为『%s』）" % standard
            add(LEVEL_WARN, "中英文对应",
                "字段『%s』的别名『%s』与字段名含义不符，按惯例应为『%s』" % (name, alias, standard),
                "核对字段与别名的对应关系，改为『%s』" % standard)
    elif key in FIELD_GLOSSARY and not alias_has_cjk:
        sem_state = "待补别名（应为『%s』）" % FIELD_GLOSSARY[key][1]

    # ---------- 4. 其他字段问题 ----------
    others = []
    if name != name.strip():
        others.append("字段名含首尾空格")
    if name_garbled:
        pass                    # 乱码已单独报，命名字符检查会重复报警，跳过
    elif " " in name:
        others.append("字段名含空格")
        add(LEVEL_FATAL, "字段命名", "字段名『%s』含空格，入库/发布时易出错" % name, "去掉空格，用下划线连接")
    if not name_garbled and _FULLWIDTH_RE.search(name):
        others.append("字段名含全角字符")
        add(LEVEL_WARN, "字段命名", "字段名『%s』含全角字符" % name, "改为半角英文字符")
    bad_chars = set() if name_garbled else set(_BAD_NAME_RE.findall(name))
    if bad_chars:
        others.append("字段名含特殊符号 %s" % "".join(sorted(bad_chars)))
        add(LEVEL_WARN, "字段命名", "字段名『%s』含特殊符号 %s" % (name, "".join(sorted(bad_chars))),
            "只保留字母、数字、下划线")
    if not name_garbled and name[:1].isdigit():
        others.append("字段名以数字开头")
        add(LEVEL_WARN, "字段命名", "字段名『%s』以数字开头" % name, "以字母开头命名")
    if not name_garbled and len(name) > 30:
        others.append("字段名超长（%d 字符）" % len(name))
        add(LEVEL_WARN, "字段命名", "字段名『%s』长度 %d 字符，超过 30 字符" % (name, len(name)),
            "精简字段名，中文含义放别名")
    if key in RESERVED_NAMES:
        others.append("与系统/保留字段同名")
        add(LEVEL_WARN, "字段命名", "字段名『%s』与系统保留字段同名，易与几何/OID 字段冲突" % name,
            "改名，避免与 ArcGIS 系统/保留字段冲突")
    if not name_garbled and _DEFAULT_NAME_RE.match(name) and not alias_has_cjk:
        others.append("字段名为默认占位名")
        add(LEVEL_WARN, "字段命名", "字段名『%s』形似系统默认占位名" % name, "改为有业务含义的字段名")
    if alias and len(alias) > 50:
        others.append("别名超长（%d 字符）" % len(alias))
        add(LEVEL_WARN, "字段属性", "字段别名长度 %d 字符，超出常规显示与入库限制" % len(alias), "精简别名")
    if field.type_name == "Unknown" or (field.type_name or "").startswith("Unknown("):
        others.append("字段类型未知")
        add(LEVEL_WARN, "字段属性", "字段『%s』类型『%s』无法识别" % (name, field.type_name),
            "检查 dbf 字段描述是否损坏")

    level = LEVEL_FATAL if any(i["level"] == LEVEL_FATAL for i in issues) else (
        LEVEL_WARN if issues else "正常")

    summary = {
        "zh_state": zh_state,
        "garble_state": garble_state,
        "sem_state": sem_state,
        "other_state": "；".join(others) if others else "",
        "level": level,
    }
    return issues, summary


def check_layer_name(name):
    issues = []
    garbled, reason, guess = detect_garbled(name)
    if garbled:
        adv = "重命名图层（按原始编码重新登记）"
        if guess:
            adv += "；疑似应为『%s』" % guess
        issues.append({"level": LEVEL_FATAL, "category": "乱码",
                       "desc": "图层名乱码：%s（%s）" % (name, reason), "advice": adv})
    if " " in name:
        issues.append({"level": LEVEL_WARN, "category": "图层命名",
                       "desc": "图层名含空格", "advice": "改用下划线或直接去掉空格"})
    if _FULLWIDTH_RE.search(name):
        issues.append({"level": LEVEL_WARN, "category": "图层命名",
                       "desc": "图层名含全角字符", "advice": "改为半角"})
    if len(name) > 50:
        issues.append({"level": LEVEL_WARN, "category": "图层命名",
                       "desc": "图层名长度 %d 字符，偏长" % len(name), "advice": "精简图层名"})
    return issues


def dedupe_field_names(fields):
    """大小写不敏感的重名字段检查，返回 {字段名: 重复次数}。"""
    seen = {}
    for f in fields:
        k = (f.name or "").strip().lower()
        if k:
            seen[k] = seen.get(k, 0) + 1
    return {k: v for k, v in seen.items() if v > 1}
