# -*- coding: utf-8 -*-
"""ISO 15919（梵语部分）字母覆盖自检。

只列**梵语实际使用**的字符：ISO 15919 里为印地语/马拉地语/达罗毗荼语等
准备的字形（æ ǣ ê ô ŭ q k͟h ġ z ž f w ṛ ḷ ṟ ṉ ḻ ṯ ṣ̌ ẕ …）不在检查范围。

每项给出：名称、键位序列、期望的 IAST 字母、期望的天城文字母。
两种输出模式分别跑一遍真实转换链路：
- 罗马字模式：键入序列 + 空格 → 期望 IAST 字母 + 空格
- 天城文模式：键入序列（+ 空格定稿）→ 期望天城文字符

用法：python -m iast.iso15919_check
"""
import sys
from pathlib import Path

from .converter import Converter
from .deva_converter import DevaConverter
from .rule_engine import RuleEngine

# (名称, 键位, IAST 期望, 天城文期望)
# 元音用独立字形（词首形态）
VOWELS = [
    ("a", "a", "a", "अ"),
    ("ā", "aa", "ā", "आ"),
    ("i", "i", "i", "इ"),
    ("ī", "ii", "ī", "ई"),
    ("u", "u", "u", "उ"),
    ("ū", "uu", "ū", "ऊ"),
    ("r̥ (ISO)", ",r", "r̥", "ऋ"),
    ("r̥̄ (ISO)", ",rr", "r̥̄", "ॠ"),
    ("l̥ (ISO)", ",l", "l̥", "ऌ"),
    ("l̥̄ (ISO)", ",ll", "l̥̄", "ॡ"),
    ("e", "e", "e", "ए"),
    ("ai", "ai", "ai", "ऐ"),
    ("o", "o", "o", "ओ"),
    ("au", "au", "au", "औ"),
    ("ē (ISO 可选)", "ee", "ē", "ए"),
    ("ō (ISO 可选)", "oo", "ō", "ओ"),
    # IAST 旧式写法（与 ISO 的 r̥/l̥ 并存）
    ("ṛ (IAST)", ".r", "ṛ", "ऋ"),
    ("ṝ (IAST)", ".rr", "ṝ", "ॠ"),
    ("ḷ (IAST)", ".l", "ḷ", "ऌ"),
    ("ḹ (IAST)", ".ll", "ḹ", "ॡ"),
]

CONSONANTS = [
    ("k", "k", "k", "क"),
    ("kh", "kh", "kh", "ख"),
    ("g", "g", "g", "ग"),
    ("gh", "gh", "gh", "घ"),
    ("ṅ", "..n", "ṅ", "ङ"),
    ("c", "c", "c", "च"),
    ("ch", "ch", "ch", "छ"),
    ("j", "j", "j", "ज"),
    ("jh", "jh", "jh", "झ"),
    ("ñ", ",,n", "ñ", "ञ"),
    ("ṭ", ".t", "ṭ", "ट"),
    ("ṭh", ".th", "ṭh", "ठ"),
    ("ḍ", ".d", "ḍ", "ड"),
    ("ḍh", ".dh", "ḍh", "ढ"),
    ("ṇ", ".n", "ṇ", "ण"),
    ("t", "t", "t", "त"),
    ("th", "th", "th", "थ"),
    ("d", "d", "d", "द"),
    ("dh", "dh", "dh", "ध"),
    ("n", "n", "n", "न"),
    ("p", "p", "p", "प"),
    ("ph", "ph", "ph", "फ"),
    ("b", "b", "b", "ब"),
    ("bh", "bh", "bh", "भ"),
    ("m", "m", "m", "म"),
    ("y", "y", "y", "य"),
    ("r", "r", "r", "र"),
    ("l", "l", "l", "ल"),
    ("v", "v", "v", "व"),
    ("ś", ",,s", "ś", "श"),
    ("ṣ", ".s", "ṣ", "ष"),
    ("s", "s", "s", "स"),
    ("h", "h", "h", "ह"),
]

# 附加符号 / 标点 / 其他（默认放在元音 a 之后）
SIGNS = [
    ("anusvāra ṁ (ISO)", "a..m", "aṁ", "अं"),
    ("anusvāra ṃ (IAST)", "a.m", "aṃ", "अं"),
    ("candrabindu m̐", "a,,m", "am̐", "अँ"),
    ("visarga ḥ", "a.h", "aḥ", "अः"),
    ("jihvāmūlīya ẖ", "a,hh", "aẖ", "अᳵ"),
    ("upadhmanīya ḫ", "a,h", "aḫ", "अᳶ"),
    ("avagraha", "a'", "a'", "अऽ"),
    ("daṇḍa", "a|", "a|", "अ।"),
    ("double daṇḍa", "a||", "a||", "अ॥"),
    ("oṃ / ॐ", "o.m", "oṃ", "ॐ"),
    ("数字 0-9", "0123456789", "0123456789", "०१२३४५६७८९"),
    ("连字 kṣa", "k.sa", "kṣa", "क्ष"),
    ("连字 jñāna", "j,,naana", "jñāna", "ज्ञान"),
    ("repha karma", "karma", "karma", "कर्म"),
]


def _run_iast(engine, keys):
    conv = Converter(engine)
    doc = ""
    for key in list(keys) + ["space"]:
        doc += " " if key == "space" else key
        act = conv.feed(key)
        if act:
            doc = doc[:len(doc) - act.delete_n] + act.text
    return doc


def _run_deva(engine, keys):
    conv = DevaConverter(engine)
    doc = ""
    for key in list(keys) + ["space"]:
        doc += " " if key == "space" else key
        act = conv.feed(key)
        if act:
            doc = doc[:len(doc) - act.delete_n] + act.text
    return doc


def check(engine=None, verbose=True):
    """返回 [(名称, 键位, 模式, 实际, 期望)] 失败列表。"""
    if engine is None:
        engine = RuleEngine.from_file(
            str(Path(__file__).resolve().parents[1] / "rules.json"))
    failures = []
    rows = []
    cases = []
    for name, keys, iast_want, deva_want in VOWELS + SIGNS:
        cases.append((name, keys, iast_want, deva_want))
    # 辅音测“辅音 + 固有 a”，即 Devanagari 的独立字母形态（क 而不是 क्）
    for name, keys, iast_want, deva_want in CONSONANTS:
        cases.append((name, keys + "a", iast_want + "a", deva_want))
    for name, keys, iast_want, deva_want in cases:
        iast_got = _run_iast(engine, keys)
        deva_got = _run_deva(engine, keys)
        if iast_got != iast_want + " ":
            failures.append((name, keys, "IAST", iast_got, iast_want + " "))
        if deva_got != deva_want + " ":
            failures.append((name, keys, "天城文", deva_got, deva_want + " "))
        rows.append((name, keys, iast_got.rstrip(" "), deva_got.rstrip(" "),
                     iast_got == iast_want + " ",
                     deva_got == deva_want + " "))
    # 大小写：带附加符号的字母用大写首字母输入（rules.txt 第 6 条）
    upper_cases = [
        (".T", "Ṭ"), (".D", "Ḍ"), (".N", "Ṇ"), (".S", "Ṣ"),
        (".R", "Ṛ"), (".RR", "Ṝ"), (".L", "Ḷ"), (".LL", "Ḹ"),
        ("..N", "Ṅ"), (",,N", "Ñ"), (",,S", "Ś"), (".M", "Ṃ"),
        (".H", "Ḥ"), (",H", "Ḫ"), (",HH", "ẖ".upper()),
        (",,M", "M̐"), (",R", "R̥"), (".RR", "Ṝ"),
    ]
    upper_rows = []
    for keys, want in upper_cases:
        got = _run_iast(engine, keys)
        got = got.rstrip(" ")
        ok = got == want
        if not ok:
            failures.append((f"大写 {want}", keys, "IAST", got, want))
        upper_rows.append((keys, got, want, ok))
    if verbose:
        print(f"{'字符':<18}{'键位':<12}{'IAST':<10}{'天城文':<10}结果")
        for name, keys, iast_got, deva_got, ok1, ok2 in rows:
            mark = "OK" if (ok1 and ok2) else (
                "IAST 不匹配" if not ok1 else "天城文不匹配")
            print(f"{name:<18}{keys:<12}{iast_got:<10}{deva_got:<10}{mark}")
        print("\n大小写（首字母大写）：")
        for keys, got, want, ok in upper_rows:
            print(f"  {keys:<8}-> {got:<6}期望 {want:<6}{'OK' if ok else 'FAIL'}")
        print(f"\n共 {len(rows)} 项字符 + {len(upper_rows)} 项大小写，"
              f"失败 {len(failures)} 项")
        for item in failures:
            print("  FAIL:", item)
    return failures


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    failed = check()
    sys.exit(1 if failed else 0)
