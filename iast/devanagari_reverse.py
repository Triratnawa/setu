# -*- coding: utf-8 -*-
"""天城文 → IAST / ISO 15919 罗马字（纯函数，表驱动，单遍线性扫描）。

与 ``devanagari.py``（罗马字 → 天城文）互为逆向，但刻意保持简单：

- 辅音后若没有附标、也没有 virama，补上固有 a（``क`` → ``ka``）；virama 抑制它
  （``क्`` → ``k``，``क्ष`` → ``kṣa``，与常规天城文转写一致）。
- 词尾/标点前的裸辅音同样补固有 a（``नमः`` → ``namaḥ``、``धर्म`` → ``dharma``）。
- ``style="iast"`` 输出 ``ṛ ṝ ḷ ḹ ṃ``；``style="iso"`` 输出 ``r̥ r̥̄ l̥ l̥̄ ṁ``（其余相同）。
- 无法识别的字符原样保留；ZWNJ/ZWJ 丢弃；不推断大小写（输出小写）。
"""
import unicodedata

# 独立元音（含非梵语的短 e/o 与 candra 元音，保证原样往返）
_VOWELS = {
    "अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū",
    "ऋ": "ṛ", "ॠ": "ṝ", "ऌ": "ḷ", "ॡ": "ḹ",
    "ऎ": "e", "ए": "e", "ऐ": "ai", "ऒ": "o", "ओ": "o", "औ": "au",
    "ऍ": "ê", "ऑ": "ô",
}

# 元音附标（辅音后）
_MATRAS = {
    "ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū",
    "ृ": "ṛ", "ॄ": "ṝ", "ॢ": "ḷ", "ॣ": "ḹ",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॆ": "e", "ॊ": "o", "ॅ": "ê", "ॉ": "ô",
}

# 辅音（含 ळ，吠陀/马拉地语用；保证原样往返）
_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ṅ",
    "च": "c", "छ": "ch", "ज": "j", "झ": "jh", "ञ": "ñ",
    "ट": "ṭ", "ठ": "ṭh", "ड": "ḍ", "ढ": "ḍh", "ण": "ṇ",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "ś", "ष": "ṣ", "स": "s", "ह": "h", "ळ": "ḷ",
}

# 附加符号 / 特殊字符
_SIGNS = {
    "ं": "ṃ",      # anusvāra
    "ः": "ḥ",      # visarga
    "ँ": "m̐",      # candrabindu
    "ᳵ": "ẖ",      # jihvāmūlīya
    "ᳶ": "ḫ",      # upadhmanīya
    "ऽ": "'",      # avagraha
    "ॐ": "oṃ",     # oṃ
}

_PUNCT = {"।": "|", "॥": "||"}
_DIGITS = {ch: str(i) for i, ch in enumerate("०१२३४५६७८९")}
_ZERO_WIDTH = {"\u200c", "\u200d"}
_VIRAMA = "\u094d"

# ISO 15919 与 IAST 的差异只发生在元音/附标/符号上（辅音表不动，
# 特别是 ळ 在 ISO 里就是 ḷ，不能因为“ḷ→l̥”被误改）
_ISO_VALUE_MAP = (("ṛ", "r̥"), ("ṝ", "r̥̄"), ("ḷ", "l̥"), ("ḹ", "l̥̄"),
                  ("ṃ", "ṁ"))


def _iso_values(mapping):
    out = {}
    for key, value in mapping.items():
        for src, dst in _ISO_VALUE_MAP:
            value = value.replace(src, dst)
        out[key] = value
    return out


_TABLES = {
    "iast": (_VOWELS, _MATRAS, _SIGNS),
    "iso": (_iso_values(_VOWELS), _iso_values(_MATRAS), _iso_values(_SIGNS)),
}


def to_iast(text, style="iast"):
    """天城文 → 罗马字。``style``: ``iast``（默认）或 ``iso``。"""
    vowels, matras, signs = _TABLES.get(str(style).lower(), _TABLES["iast"])
    out = []
    pending = False          # 上一个辅音还在等“固有 a / 附标 / virama”
    for ch in text:
        if ch in _CONSONANTS:
            if pending:
                out.append("a")
            out.append(_CONSONANTS[ch])
            pending = True
        elif ch == _VIRAMA:
            pending = False                      # 抑制固有 a（半形/连字）
        elif ch in matras:
            pending = False
            out.append(matras[ch])
        elif ch in vowels:
            if pending:
                out.append("a")
                pending = False
            out.append(vowels[ch])
        elif ch in signs:
            if pending:
                out.append("a")
                pending = False
            out.append(signs[ch])
        elif ch in _DIGITS:
            if pending:
                out.append("a")
                pending = False
            out.append(_DIGITS[ch])
        elif ch in _PUNCT:
            if pending:
                out.append("a")
                pending = False
            out.append(_PUNCT[ch])
        elif ch in _ZERO_WIDTH:
            continue                             # 连字控制符丢弃
        else:
            if pending:
                out.append("a")
                pending = False
            out.append(ch)                       # 未知字符原样保留
    if pending:
        out.append("a")                          # 词尾裸辅音的固有 a
    return "".join(out)


def count_devanagari(text):
    """统计天城文相关码位数量（U+0900–097F / U+1CD0–1CFF / U+A8E0–A8FF）。"""
    n = 0
    for ch in text:
        cp = ord(ch)
        if 0x0900 <= cp <= 0x097F or 0x1CD0 <= cp <= 0x1CFF or 0xA8E0 <= cp <= 0xA8FF:
            n += 1
    return n


def count_latin(text):
    """统计拉丁字母数量（含带变音符的拉丁字母）。"""
    n = 0
    for ch in text:
        if ch.isascii():
            n += 1 if ch.isalpha() else 0
        elif unicodedata.category(ch).startswith("L") and "LATIN" in unicodedata.name(ch, ""):
            n += 1
    return n


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    for src in ["क्ष", "क्", "राम्", "सोऽब्रवीत्", "तपᳶफलम्", "॥", "१२३", "ॐ",
                "नमः", "धर्म", "श्री", "हुँ", "पितामहᳵ"]:
        print(f"{src!r:<16}-> iast {to_iast(src)!r:<22} iso {to_iast(src, 'iso')!r}")
