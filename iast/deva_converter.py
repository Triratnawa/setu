# -*- coding: utf-8 -*-
"""天城文转换状态机：按键 → 罗马字词缓冲（IAST / ISO 15919 写法）→ 实时天城文渲染 → 回删替换。

与 ``converter.Converter``（罗马字直出模式）共用同一个 ``RuleEngine`` 完成
“按键序列 → 罗马字字符”的解码，区别在于本模块把解码结果累积成“当前词”，
每次按键都重算整词的天城文渲染，再按“公共前缀之后的尾部”做最小回删替换。

这样即可实现 devanagari.txt 要求的排版机制：

- **元音附标**：``k``→क，``ki``→कि，``kā``→का（附标替换固有 a）
- **隐式连字**：``kṣa``→क्ष，``jñāna``→ज्ञान（辅音间的 virama 自动生成）
- **半字母**：连字中前一个辅音自动转为半形（क्）
- **整词定稿**：后接空格 / 标点 / 数字时词尾辅音补 virama（``rām``→राम्）
- **特殊连字**：``oṃ`` 定稿输出 ॐ；``|`` / ``||`` 输出 । / ॥；``0``-``9`` → ०-९
- **显式控制键**：``_`` = 强制 virama，``\\`` = 断开连字（ZWNJ），
  ``'`` = avagraha（ऽ，与词相连，如 ``so'bravīt`` → सोऽब्रवीत्）
- **吠陀符号**：``ḫ``（upadhmanīya）→ ᳶ，``ẖ``（jihvāmūlīya）→ ᳵ
- **智能回删**：Backspace 按 IAST 字母回退（组合标记一起回退），
  再重新渲染整词 —— 元音附标、半字母、连字都会正确拆解，不留乱码

状态量：

- ``buffer``  尚未解码的按键序列（规则前缀，例如等待第二个 ``a``）
- ``word``    当前词已解码的罗马字文本（IAST 或 ISO 15919 写法，可含 ``_`` / ``\\``）
- ``doc``     当前词在目标文档中的实际文本（= 渲染结果 + 未解码的按键原文），
              用于精确计算回删数量
"""
import time

from .converter import Action, _MODIFIERS, _NAV_RESET, _diff_action  # noqa: F401
from .devanagari import DIGITS, pop_char_len, render
from .rule_engine import EXACT_NOW, EXACT_PENDING, NONE

# 可参与规则匹配的按键字符（与 IAST 直出模式一致：ASCII 字母 + 句点 + 逗号 + 尖括号）
_SEQ_CHARS = ".,<>"

# 直接并入当前词的“控制字符”：显式 virama、连字分隔、avagraha（含右单引号）
_WORD_CONTROLS = ("_", "\\", "'", "\u2019")


def _is_seq_char(ch):
    return (ch.isascii() and ch.isalpha()) or ch in _SEQ_CHARS


# 具名按键实际输入的字符（只有能确定的才参与差异计算）
_KEY_TEXT = {
    "space": " ",
}


class DevaConverter:
    """天城文输出模式的转换状态机（接口与 converter.Converter 一致）。"""

    def __init__(self, engine, stale_seconds=10.0):
        self.engine = engine
        self.stale_seconds = stale_seconds
        self.buffer = ""
        self.word = ""
        self.doc = ""
        self._last_time = 0.0
        self._last_danda = False   # 上一个动作是否刚输出 । / ॥（用于 || 升级）

    # ---------- 对外接口 ----------
    def feed(self, key, now=None):
        """输入一个按键名（单字符或命名键），返回 Action 或 None。"""
        now = time.monotonic() if now is None else now
        if ((self.word or self.buffer)
                and now - self._last_time > self.stale_seconds):
            self.reset()   # 长时间停滞：静默丢弃词状态（不做任何回删，避免误删）
        self._last_time = now

        if key in _MODIFIERS:
            return None
        if key in _NAV_RESET:
            self.reset()
            return None

        last_danda, self._last_danda = self._last_danda, False

        if key == "backspace":
            return self._backspace()
        if key == "|":
            return self._danda(last_danda)
        if len(key) == 1 and key in DIGITS:
            return self._digit(key)
        if key in _WORD_CONTROLS:
            # avagraha / virama / 连字分隔：属于当前词，继续累积
            self._absorb_buffer()
            self.word += key
            return self._sync(key)
        if len(key) == 1 and _is_seq_char(key):
            return self._sequence(key)
        return self._terminate(key)

    def reset(self):
        self.buffer = ""
        self.word = ""
        self.doc = ""
        self._last_danda = False

    # ---------- 内部：渲染同步 ----------
    def _sync(self, key):
        """重算整词渲染，返回把 ``doc + key`` 变成新渲染所需的动作。"""
        target = render(self.word) + self.buffer
        old = self.doc + key
        self.doc = target
        return _diff_action(old, target)

    def _absorb_buffer(self):
        """把未解码的按键并入词。

        可转换的待定序列（如 ``.r`` / ``,h`` / ``,r``）要按解码结果并入
        （``.r`` → ṛ），其余前缀按键（如 ``a``、``r``）本身就是字面罗马字文本。
        """
        if not self.buffer:
            return
        if self.engine.classify(self.buffer) in (EXACT_NOW, EXACT_PENDING):
            self.word += self.engine.result_for(self.buffer)
        else:
            self.word += self.buffer
        self.buffer = ""

    # ---------- 内部：各类按键 ----------
    def _sequence(self, key):
        """字母 / 句点 / 逗号：走规则引擎解码后并入词。"""
        # 待定序列（如 .r，可能是 .rr 的前缀）被新键终结时，先并入其转换结果
        if self.buffer:
            prev = self.engine.classify(self.buffer)
            if (prev in (EXACT_NOW, EXACT_PENDING)
                    and self.engine.classify(self.buffer + key) == NONE):
                self.word += self.engine.result_for(self.buffer)
                self.buffer = ""
        self.buffer += key
        kind = self.engine.classify(self.buffer)
        if kind == EXACT_NOW:
            self.word += self.engine.result_for(self.buffer)
            self.buffer = ""
        elif kind == NONE:
            keep = self.engine.longest_prefix_suffix_len(self.buffer)
            if keep:
                self.word += self.buffer[:-keep]
                self.buffer = self.buffer[-keep:]
            else:
                self.word += self.buffer
                self.buffer = ""
        # PREFIX / EXACT_PENDING：继续等待下一个按键
        return self._sync(key)

    def _terminate(self, key):
        """空格 / 标点等：先给当前词定稿（词尾辅音补 virama），按键自身照常输入。"""
        if len(key) == 1:
            text = key          # 普通符号：按键即字符
        else:
            text = _KEY_TEXT.get(key)
        if text is None:
            # 无法确知实际写入的字符（如 Enter 可能是 CR/LF），只丢状态不做替换
            self.reset()
            return None
        self._absorb_buffer()
        old = self.doc + text
        target = render(self.word, final=True) + text
        self.reset()
        return _diff_action(old, target)

    def _digit(self, key):
        """数字定稿当前词后映射为天城文数字（0-9 → ०-९）。"""
        self._absorb_buffer()
        old = self.doc + key
        target = render(self.word, final=True) + DIGITS[key]
        self.reset()
        return _diff_action(old, target)

    def _danda(self, last_danda):
        """``|`` → ।；紧接着再按 ``|`` → ॥（单/双句号）。"""
        if last_danda:
            self.reset()
            self._last_danda = True
            return Action(2, "॥")   # 删掉已输出的 । 与刚键入的 |
        self._absorb_buffer()
        old = self.doc + "|"
        target = render(self.word, final=True) + "।"
        self.reset()
        self._last_danda = True
        return _diff_action(old, target)

    def _backspace(self):
        """智能回删：按 IAST 字母回退并重新渲染整词。"""
        if self.buffer:
            # 未解码的按键原文已在文档中，退格由目标程序自己完成
            self.buffer = self.buffer[:-1]
            self.doc = self.doc[:-1] if self.doc else ""
            return None
        if not self.word:
            return None
        self.word = self.word[:-pop_char_len(self.word)]
        target = render(self.word)
        old = self.doc[:-1] if self.doc else ""
        self.doc = target
        return _diff_action(old, target)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    from .rule_engine import RuleEngine

    root = Path(__file__).resolve().parents[1]
    rules = root / "rules.json"
    if not rules.exists():               # 未初始化时用出厂基线
        rules = root / "rules.default.json"
    eng = RuleEngine.from_file(str(rules))

    def run(keys):
        """模拟真实输入：按键先由目标程序写入文档，再应用本模块返回的动作。"""
        conv = DevaConverter(eng)
        doc = ""
        acts = []
        for k in keys:
            if k == "backspace":
                doc = doc[:-1]          # 退格键由目标程序自己删除一个字符
            elif k == "space":
                doc += " "
            else:
                doc += k
            a = conv.feed(k)
            if a:
                acts.append(a)
                doc = doc[:len(doc) - a.delete_n] + a.text
        return doc, acts

    cases = [
        # (按键序列, 期望文档最终内容)
        (["k", "a", "space"], "क "),
        (["k", "i", "space"], "कि "),
        (["k", "a", "a", "space"], "का "),
        (["k", ".", "s", "a", "space"], "क्ष "),                 # kṣa
        (["t", "r", "a", "space"], "त्र "),                       # tra
        (["j", "<", "n", "a", "a", "n", "a", "space"], "ज्ञान "),  # jñāna
        (["r", "a", "a", "m", "space"], "राम् "),                 # rām
        (["t", "a", "t", "space"], "तत् "),
        (["s", "a", ".", "m", "s", "a", "a", "r", "a", "space"], "संसार "),
        (["o", ".", "m", "space"], "ॐ "),
        (["1", "2"], "१२"),
        (["r", "a", "a", "m", "a", "|"], "राम।"),
        (["k", "a", "|", "|"], "क॥"),
        (["k", "_", "space"], "क् "),
        (["h", "e", "l", "l", "o", "space"], "हेल्लो "),
        # 待定序列（.r 可能是 .rr 的前缀）被新键终结时先冲账，再继续
        (["s", ".", "r", ".", "s", ".", "t", "i", "space"], "सृष्टि "),
        (["k", ".", "r", ".", "space"], "कृ. "),
        # 智能回删
        # kā 回退掉 ā 后词为 “k”，词尾辅音按 IAST 惯例定稿为 virama（क्）
        (["k", "a", "a", "backspace", "space"], "क् "),
        (["k", ".", "s", "a", "backspace", "backspace", "space"], "क् "),
        (["k", ".", "s", "backspace", "space"], "क् "),
        # 回退到仍有元音的形态
        (["k", "a", "a", "backspace", "a", "a", "space"], "का "),
        (["k", "i", "backspace", "a", "space"], "क "),
        # avagraha / daṇḍa / candrabindu / 吠陀符号
        (["s", "o", "'", "b", "r", "a", "v", "i", "i", "t", "space"],
         "सोऽब्रवीत् "),
        (["s", "o", "'", "space", "'", "t", "i", "space"], "सोऽ ऽति "),
        (["r", "a", "a", "m", "a", "|", "|", "space", "i", "t", "i", "space"],
         "राम॥ इति "),
        (["h", "u", "<", "m", "space"], "हुँ "),
        (["t", "a", "p", "a", ",", "h", "p", "h", "a", "l", "a", "m",
          "space"], "तपᳶफलम् "),
        (["d", "u", ",", "h", "h", "k", "h", "a", "space"], "दुᳵख "),
        (["p", "i", "t", "a", "a", "m", "a", "h", "a", ",", "h", "h",
          "space"], "पितामहᳵ "),
        (["k", "a", "a", "r", "y", "a", "space", "n", "a", "m", "a", ".", "h",
          "space"], "कार्य नमः "),
        # .h 自带规则（不等待）；,h 因 ,hh 存在而待定
        (["n", "a", "m", "a", ".", "h", "a", "space"], "नमःअ "),
        (["t", "a", "p", "a", ",", "h", "space"], "तपᳶ "),
        # 词尾的待定序列（.r / .h）必须按解码结果并入词，而不是当字面文本
        (["k", ".", "r", "space"], "कृ "),
        (["n", "a", "m", "a", ".", "h", "space"], "नमः "),
        (["m", ".", "r", "space"], "मृ "),
        # 上加点 / 上加其他符号：Shift+句点、Shift+逗号
        ([">", "n", "a", "space"], "ङ "),
        ([">", "m", "a", "space"], "ंअ "),
        (["<", "n", "a", "space"], "ञ "),
        (["<", "s", "a", "space"], "श "),
    ]

    failed = 0
    for keys, want in cases:
        got, acts = run(keys)
        ok = got == want
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {' '.join(keys):<40} -> {got!r}"
              f"  期望 {want!r}")
    print(f"\n{len(cases) - failed}/{len(cases)} 通过")
    sys.exit(1 if failed else 0)
