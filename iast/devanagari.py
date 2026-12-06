# -*- coding: utf-8 -*-
"""罗马字（IAST / ISO 15919）→ 天城文（Devanagari）渲染引擎。

本模块是纯函数实现：输入一段“已解码的罗马字文本（IAST 或 ISO 15919 写法）”，输出天城文文本；
按键解码 / 实时预览 / 回删替换由 ``deva_converter.DevaConverter`` 负责。

排版机制（对应 devanagari.txt 的需求）：

- **元音附标（matra）**：元音紧跟辅音时用附标替换固有 a（``ka``→क，
  ``ki``→कि，``kā``→का）；词首或元音后用独立元音字形（``atra``→अत्र）。
- **隐式连字**：连续辅音之间自动插入 virama 形成连字（``kṣa``→क्ष，
  ``tra``→त्र，``jñāna``→ज्ञान）。
- **固有 a 与词尾**：未定稿的词尾辅音保留固有 a（``ka``→क）；整词定稿
  （后接空格 / 标点 / 数字）时词尾辅音补 virama（``tat``→तत्，``rām``→राम्）。
- **特殊连字**：``oṃ`` 定稿时输出 ॐ；``kṣ``/``jñ``/``tr``/``śr`` 等由
  Unicode 连字自动成形，无需专门规则。
- **数字与标点**：``0``-``9`` → ०-९；``|`` 与 ``||`` → । 与 ॥。
- **其他符号**：``'`` → avagraha ऽ；``ṃ``/``ḥ``/``m̐`` → ं/ः/ँ；
  吠陀符号 ``ḫ``（upadhmanīya）→ ᳶ，``ẖ``（jihvāmūlīya）→ ᳵ。

用户可直接键入的控制字符（属于 IAST 词的一部分，转换器负责传递）：

- ``_``  显式 virama（्）：强制去掉固有 a，可用于词尾辅音。
- ``\\`` 连字分隔符（ZWNJ U+200C）：阻止相邻辅音合成连字字形，
  例如 ``k\\ṣa`` → क्‌ष（半形 क् 与 ष 分开显示）。
"""
import unicodedata

VIRAMA = "\u094d"      # ्  virama / 止声符号
ZWNJ = "\u200c"        # 零宽不连字（连字分隔）
ANUSVARA = "\u0902"    # ं
VISARGA = "\u0903"     # ः
CANDRABINDU = "\u0901" # ँ
AVAGRAHA = "\u093d"    # ऽ
JIHVAMULIYA = "\u1cf5" # ᳵ 吠陀“舌根止韵”（क/ख 前）
UPADHMANIYA = "\u1cf6" # ᳶ 吠陀“唇止韵”（प/फ 前）
OM = "\u0950"          # ॐ
DANDA = "\u0964"       # ।
DOUBLE_DANDA = "\u0965"# ॥

# 独立元音（词首 / 元音后）
INDEPENDENT = {
    "a": "अ", "ā": "आ", "i": "इ", "ī": "ई", "u": "उ", "ū": "ऊ",
    "ṛ": "ऋ", "ṝ": "ॠ", "ḷ": "ऌ", "ḹ": "ॡ",
    "e": "ए", "ai": "ऐ", "o": "ओ", "au": "औ",
}

# 元音附标（辅音后）；"a" 是固有元音，不写任何符号
MATRA = {
    "a": "", "ā": "ा", "i": "ि", "ī": "ी", "u": "ु", "ū": "ू",
    "ṛ": "ृ", "ṝ": "ॄ", "ḷ": "ॢ", "ḹ": "ॣ",
    "e": "े", "ai": "ै", "o": "ो", "au": "ौ",
}

# 辅音；双字母送气音必须优先匹配
CONSONANTS = {
    "k": "क", "kh": "ख", "g": "ग", "gh": "घ", "ṅ": "ङ",
    "c": "च", "ch": "छ", "j": "ज", "jh": "झ", "ñ": "ञ",
    "ṭ": "ट", "ṭh": "ठ", "ḍ": "ड", "ḍh": "ढ", "ṇ": "ण",
    "t": "त", "th": "थ", "d": "द", "dh": "ध", "n": "न",
    "p": "प", "ph": "फ", "b": "ब", "bh": "भ", "m": "म",
    "y": "य", "r": "र", "l": "ल", "v": "व",
    "ś": "श", "ṣ": "ष", "s": "स", "h": "ह",
}

# 附加符号
SIGNS = {
    "ṃ": ANUSVARA,        # 随韵
    "ḥ": VISARGA,         # 止韵
    "m̐": CANDRABINDU,     # 鼻音（m + U+0310）
    "ḫ": UPADHMANIYA,     # 吠陀：upadhmanīya（h + 下短音符）
    "ẖ": JIHVAMULIYA,     # 吠陀：jihvāmūlīya（h + 下横线）
    "'": AVAGRAHA,        # avagraha（撇号）
    "’": AVAGRAHA,        # avagraha（右单引号）
}

# 阿拉伯数字 → 天城文数字
DIGITS = {str(i): ch for i, ch in enumerate("०१२३४५६७८९")}

# IAST 的等价写法归一化（组合字符 → 预组合字符；非梵语长音 ē/ō → e/o）
_NORMALIZE = (
    ("r\u0325\u0304", "ṝ"), ("l\u0325\u0304", "ḹ"),   # r̥̄ / l̥̄
    ("r\u0325", "ṛ"), ("l\u0325", "ḷ"),               # r̥ / l̥
    ("\u1e41", "ṃ"),                                  # ṁ（上加点）→ ṃ
    ("h\u032e", "ḫ"), ("h\u0331", "ẖ"),               # 分解写的吠陀 h 符号
    ("ē", "e"), ("ō", "o"),
    ("\u0113", "e"), ("\u014d", "o"),
)


def _build_patterns():
    """构造按长度降序排列的匹配表：(模式, 类型, 值)。"""
    items = []
    for pat, ch in CONSONANTS.items():
        items.append((pat, "cons", ch))
    for pat in INDEPENDENT:
        items.append((pat, "vowel", pat))
    for pat, ch in SIGNS.items():
        items.append((pat, "sign", ch))
    items.append(("_", "virama", VIRAMA))
    items.append(("\\", "zwnj", ZWNJ))
    items.sort(key=lambda t: len(t[0]), reverse=True)   # 最长优先
    return tuple(items)


_PATTERNS = _build_patterns()

# 词定稿时可整体替换的特殊写法
_OM_FORMS = ("oṃ",)


def normalize(text):
    """统一 IAST 的各种等价写法（大小写、组合字符、ē/ō）。"""
    s = text.lower()
    for src, dst in _NORMALIZE:
        if src in s:
            s = s.replace(src, dst)
    return s


def tokenize(text):
    """把罗马字文本切成 (类型, 值) 记号序列。

    类型：cons（辅音）、vowel（元音）、sign（附加符号）、virama（显式 virama）、
    zwnj（连字分隔）、raw（原样输出，含数字映射）。
    """
    toks = []
    i = 0
    n = len(text)
    while i < n:
        for pat, kind, val in _PATTERNS:
            if text.startswith(pat, i):
                toks.append((kind, val))
                i += len(pat)
                break
        else:
            ch = text[i]
            toks.append(("raw", DIGITS.get(ch, ch)))
            i += 1
    return toks


def is_combining(ch):
    """判断是否为组合标记（用于智能退格按“一个字母”回退）。"""
    return unicodedata.combining(ch) != 0 or unicodedata.category(ch).startswith("M")


def pop_char_len(text):
    """从词尾回退一个罗马字字符所需的码位数量（组合标记与基字符一起回退）。"""
    if not text:
        return 0
    k = 1
    while k < len(text) and is_combining(text[-k]):
        k += 1
    return k


def render(text, final=False):
    """把罗马字文本渲染为天城文。

    :param text: 罗马字文本（IAST 或 ISO 15919 写法，可含 ``_`` / ``\\`` 控制字符）
    :param final: 是否为“整词定稿”——为 True 时词尾辅音补 virama，
                  ``oṃ`` 输出 ॐ
    """
    s = normalize(text)
    if final and s in _OM_FORMS:
        return OM

    out = []
    pending_cons = False   # 上一个记号是“等待元音的辅音”
    for kind, val in tokenize(s):
        if kind == "cons":
            if pending_cons:
                out.append(VIRAMA)          # 前一个辅音转为半形
            out.append(val)
            pending_cons = True
        elif kind == "vowel":
            if pending_cons:
                out.append(MATRA[val])      # 附标替换固有 a
                pending_cons = False
            else:
                out.append(INDEPENDENT[val])
        elif kind == "sign":
            pending_cons = False            # 保留固有 a，符号接在辅音后
            out.append(val)
        elif kind == "virama":
            out.append(VIRAMA)              # 显式 virama
            pending_cons = False
        elif kind == "zwnj":
            if pending_cons:
                out.append(VIRAMA)          # 连字分隔：先给半形，再插入 ZWNJ
            out.append(ZWNJ)
            pending_cons = False
        else:  # raw：原样（数字已映射），并结束当前的固有 a 等待
            pending_cons = False
            out.append(val)

    if pending_cons and final:
        out.append(VIRAMA)                  # 词尾辅音去掉固有 a
    return "".join(out)


# 兼容别名
to_devanagari = render


def _is_word_char(ch):
    """词内字符：拉丁字母、组合变音符、撇号（avagraha）。"""
    if ch in ("'", "’"):
        return True
    if ch.isascii():
        return ch.isalpha()
    return unicodedata.category(ch)[0] in ("L", "M")


def to_devanagari_text(text):
    """文本级：罗马字 → 天城文（供“选中文本自动转写”使用）。

    按“词 / 非词”切分：连续字母（含变音组合标记、撇号）整体交给
    ``render(word, final=True)``；其余字符原样保留，只有 ``|`` / ``||``
    分别换成 । / ॥。数字与标点不动，换行/制表符保持不变。
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if _is_word_char(ch):
            j = i + 1
            while j < n and _is_word_char(text[j]):
                j += 1
            out.append(render(text[i:j], final=True))
            i = j
            continue
        if ch == "|":
            j = i
            while j < n and text[j] == "|":
                j += 1
            out.append(DOUBLE_DANDA * ((j - i) // 2))
            if (j - i) % 2:
                out.append(DANDA)
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    cases = [
        # (IAST 输入, 是否定稿, 期望天城文)
        ("ka", False, "क"),
        ("ka", True, "क"),
        ("ki", False, "कि"),
        ("kā", False, "का"),
        ("kī", False, "की"),
        ("ku", False, "कु"),
        ("kū", False, "कू"),
        ("kṛ", False, "कृ"),
        ("kḷ", False, "कॢ"),
        ("ke", False, "के"),
        ("kai", False, "कै"),
        ("ko", False, "को"),
        ("kau", False, "कौ"),
        ("atra", False, "अत्र"),
        ("kṣa", False, "क्ष"),
        ("tra", False, "त्र"),
        ("jñāna", False, "ज्ञान"),
        ("jñāna", True, "ज्ञान"),
        ("rām", False, "राम"),
        ("rām", True, "राम्"),
        ("tat", False, "तत"),
        ("tat", True, "तत्"),
        ("saṃskṛta", False, "संस्कृत"),
        ("saṃskṛta", True, "संस्कृत"),
        ("saṃskṛtam", True, "संस्कृतम्"),
        ("namaḥ", True, "नमः"),
        ("haṃ", True, "हं"),
        ("hum̐", True, "हुँ"),
        ("oṃ", True, "ॐ"),
        ("oṃkāra", False, "ओंकार"),
        ("stra", True, "स्त्र"),
        ("k_", True, "क्"),
        ("k_ṣa", True, "क्ष"),
        ("k\\ṣa", True, "क्\u200cष"),
        ("dharmakṣetre", True, "धर्मक्षेत्रे"),
        ("123", False, "१२३"),
        ("śrī", True, "श्री"),
        ("r̥", False, "ऋ"),
        ("r̥̄", False, "ॠ"),
        ("l̥", False, "ऌ"),
        ("ṁ", False, "ं"),
        ("m̐", False, "ँ"),
        ("K", False, "क"),
        ("ka.", False, "क."),
        # avagraha / 吠陀符号 / 句号符号
        ("so'bravīt", True, "सोऽब्रवीत्"),
        ("so’bravīt", True, "सोऽब्रवीत्"),
        ("tava pitāmahaẖ kaḥ", True, "तव पितामहᳵ कः"),
        ("bhoḫ pāhi", True, "भोᳶ पाहि"),
        ("tapaḫphalam", True, "तपᳶफलम्"),
        ("h\u0331", False, "ᳵ"),
        ("h\u032e", False, "ᳶ"),
        ("|", False, "|"),          # daṇḍa 由转换器处理，渲染器原样保留
        ("'", False, "ऽ"),
        ("aṃ'", True, "अंऽ"),
    ]

    failed = 0
    for src, final, want in cases:
        got = render(src, final=final)
        ok = got == want
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {src!r:<18} final={int(final)} "
              f"-> {got!r}  期望 {want!r}")
    print(f"\n{len(cases) - failed}/{len(cases)} 通过")
    sys.exit(1 if failed else 0)
