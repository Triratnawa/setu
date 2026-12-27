# -*- coding: utf-8 -*-
"""按键缓冲状态机：原始键入序列的后缀最长匹配 + 回删替换动作。

设计（“回删替换”，非全抑制）：
- 不拦截任何按键，零延迟、不破坏输入法；命中规则后才注入“回删 + 输出”。
- 缓冲区只记录可参与匹配的字符（字母、句点、逗号、尖括号）。
- 精确匹配但可能是更长规则前缀（.r / .rr，,r / ,rr）时暂等，
  下一键延续则继续，否则先冲账（回删 + 输出）再处理新键。
- Backspace 弹栈；导航/焦点类按键直接重置（不冲账，避免误删）；
  空格/回车/其他符号先冲账再清空；长时间停滞视为隐式断点。
"""
import time

from .rule_engine import EXACT_NOW, EXACT_PENDING, NONE

# 修饰键：忽略，不打断缓冲
_MODIFIERS = {
    "shift", "shift right", "ctrl", "ctrl right", "alt", "alt right",
    "alt gr", "windows", "windows left", "windows right",
    "cmd", "cmd left", "cmd right", "caps lock", "num lock",
    "scroll lock", "fn", "fn right", "print screen", "pause", "menu",
}
# 导航/功能键：重置缓冲并丢弃 pending（不冲账）
_NAV_RESET = {
    "up", "down", "left", "right", "home", "end", "page up", "page down",
    "delete", "esc", "tab",
    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12",
}

# 具名按键实际写入的字符（只有能确定的才参与“保留按键”的冲账计算）
_KEY_TEXT = {"space": " "}


def key_text(key):
    """按键最终写入文档的字符；无法确定（如 Enter 可能是 CR/LF）时返回 None。"""
    if len(key) == 1:
        return key
    return _KEY_TEXT.get(key)


class Action:
    """一次转换动作：回删 delete_n 个已键入字符，然后输入 text。"""

    __slots__ = ("delete_n", "text")

    def __init__(self, delete_n, text):
        self.delete_n = delete_n
        self.text = text

    def __repr__(self):
        return f"Action(delete_n={self.delete_n}, text={self.text!r})"


def _merge(a, b):
    """合并两个动作：先统一回删再输入，最终文本等价。"""
    if a is None:
        return b
    if b is None:
        return a
    return Action(a.delete_n + b.delete_n, a.text + b.text)


def _diff_action(old, new):
    """把文档中的文本 old 改成 new 的最小动作：保留公共前缀，替换尾部。"""
    limit = min(len(old), len(new))
    n = 0
    while n < limit and old[n] == new[n]:
        n += 1
    delete_n = len(old) - n
    text = new[n:]
    if delete_n == 0 and not text:
        return None
    return Action(delete_n, text)


class Converter:
    def __init__(self, engine, stale_seconds=2.0):
        self.engine = engine
        self.stale_seconds = stale_seconds
        self.buffer = ""
        self._last_time = 0.0

    @staticmethod
    def _is_seq_char(ch):
        return (ch.isascii() and ch.isalpha()) or ch in ".,<>"

    def feed(self, key, now=None):
        """输入一个按键名（单字符或命名键），返回 Action 或 None。"""
        now = time.monotonic() if now is None else now
        action = None
        if self.buffer and now - self._last_time > self.stale_seconds:
            action = self._stale_flush(key)  # 长时间停滞视为隐式断点
        self._last_time = now

        if key in _MODIFIERS:
            return action
        if key in _NAV_RESET:
            self.reset()
            return action
        if key == "backspace":
            self._pop()
            return action
        if len(key) == 1 and self._is_seq_char(key):
            # 待定序列（如 .r，可能是 .rr 的前缀）被新键终结时，先冲账再从头开始
            if self._pending_blocked_by(key):
                return _merge(action, self._flush_then_start(key))
            self.buffer += key
            kind = self.engine.classify(self.buffer)
            if kind == EXACT_NOW:
                return _merge(action, self._convert())
            if kind == NONE:
                keep = self.engine.longest_prefix_suffix_len(self.buffer)
                self.buffer = self.buffer[-keep:] if keep else ""
            return action
        # 空格/回车/数字/其他符号：冲账后清空（并保留刚键入的按键本身）
        return _merge(action, self._flush_key(key))

    def _pending_blocked_by(self, key):
        """当前缓冲区是可转换的待定序列，而接上 key 后不再可能匹配。"""
        if not self.buffer:
            return False
        if self.engine.classify(self.buffer) not in (EXACT_NOW, EXACT_PENDING):
            return False
        return self.engine.classify(self.buffer + key) == NONE

    def _flush_then_start(self, key):
        """冲账待定序列，并把刚键入的字符作为新序列的开头。"""
        raw = self.buffer
        self.reset()
        result = self.engine.result_for(raw)
        self.buffer = key if self.engine.classify(key) != NONE else ""
        return Action(len(raw) + 1, result + key)

    def _convert(self):
        raw = self.buffer
        self.reset()
        return Action(len(raw), self.engine.result_for(raw))

    def _convert_with(self, key):
        """冲账：把 pending 序列换成结果，并保留刚键入的那个按键。"""
        raw = self.buffer
        self.reset()
        if not raw:
            return None
        if self.engine.classify(raw) not in (EXACT_NOW, EXACT_PENDING):
            return None
        text = key_text(key)
        if text is None:
            return None      # 无法确知按键字符：放弃冲账，原文按字面保留
        return Action(len(raw) + 1, self.engine.result_for(raw) + text)

    def _flush_key(self, key):
        return self._convert_with(key) if self.buffer else None

    def _stale_flush(self, key):
        """停滞后的第一键：先冲账旧的 pending 序列，再把新按键接在后面。

        缓冲区仍只是规则前缀（如 ``.``、``,,``）时不算停滞，继续等待消歧。
        """
        if self.engine.classify(self.buffer) not in (EXACT_NOW, EXACT_PENDING):
            return None
        return self._convert_with(key)

    def _pop(self):
        if self.buffer:
            self.buffer = self.buffer[:-1]

    def reset(self):
        self.buffer = ""


if __name__ == "__main__":
    import sys
    from pathlib import Path

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    from .rule_engine import RuleEngine

    root = Path(__file__).resolve().parents[1]
    rules_path = root / "rules.json"
    if not rules_path.exists():          # 未初始化时用出厂基线
        rules_path = root / "rules.default.json"
    engine = RuleEngine.from_file(str(rules_path))

    def run(keys):
        """模拟真实输入：按键先写入文档，再应用本模块返回的动作。"""
        c = Converter(engine)
        doc = ""
        for k in keys:
            if k == "backspace":
                doc = doc[:-1]
            elif k == "space":
                doc += " "
            elif len(k) == 1:
                doc += k          # 具名键（left/enter…）不写入文档
            a = c.feed(k)
            if a:
                doc = doc[:len(doc) - a.delete_n] + a.text
        return doc

    cases = [
        # (按键序列, 期望文档内容)
        # 下加点 / 下加其他符号 = 前置句点 / 逗号；上加点 / 上加其他符号 = 前置 Shift+同键（> / <）；长音 = 双写
        (["a", "a"], "ā"),
        (["A", "a"], "Ā"),
        ([".", "r", "space"], "ṛ "),           # pending 冲账，空格保留
        ([".", "r", "r"], "ṝ"),
        ([".", "r", "r", "space"], "ṝ "),
        ([",", "r", "r"], "r̥̄"),
        ([",", "r", "space"], "r̥ "),           # ,r 冲账
        ([",", "l", "l"], "l̥̄"),
        ([".", "r", "backspace", "x"], ".x"),   # 退格丢掉待定的标记
        ([".", "r", "left", "r"], ".rr"),       # 导航重置，丢 pending
        ([".", "r", "-"], "ṛ-"),                # 标点冲账
        ([">", "n"], "ṅ"),                       # 上加点：Shift+句点引导
        ([">", "m"], "ṁ"),
        ([".", "m"], "ṃ"),
        ([">", "n", "a"], "ṅa"),
        (["<", "n"], "ñ"),                       # 上加其他符号：Shift+逗号引导
        (["<", "s"], "ś"),
        (["<", "m"], "m̐"),
        ([">", "r"], ">r"),                      # Shift 符号 + 无关键 → 原样
        (["<", "r"], "<r"),
        ([".", "h", " "], "ḥ "),                 # .h 本身即规则，不必等下一键
        ([",", "h"], ",h"),                      # ,h 是 ,hh 的前缀 → 待定
        ([",", "h", "space"], "ḫ "),             # 空格冲账出 upadhmanīya
        ([",", "h", "h"], "ẖ"),                  # 双写 h → jihvāmūlīya
        ([",", "h", "h", "space"], "ẖ "),
        (["t", "a", "p", "a", ",", "h", "p"], "tapaḫp"),
        (["d", "u", ",", "h", "h", "k"], "duẖk"),
        ([".", "t"], "ṭ"),
        ([".", "d"], "ḍ"),
        ([".", "n"], "ṇ"),
        ([".", "s"], "ṣ"),
        ([".", "l", "l"], "ḹ"),
        ([".", "R", "R"], "Ṝ"),
        ([".", "R", "space"], "Ṛ "),
        (["<", "S"], "Ś"),
        ([">", "N"], "Ṅ"),
        (["m", "a", "n"], "man"),              # 普通单词零干扰
        (["h", "e", "l", "l", "o"], "hello"),
        (["i", "i"], "ī"),
        (["u", "u"], "ū"),
        (["e", "e"], "ē"),
        (["o", "o"], "ō"),
        (["s", ".", "r", ".", "s", ".", "t", "i", "space"], "sṛṣṭi "),
        (["s", "a", ".", "m", "s", "a", "a", "r", "a"], "saṃsāra"),
    ]

    failed = 0
    total = 0
    for keys, want in cases:
        got = run(keys)
        total += 1
        ok = got == want
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {' '.join(keys):<30} -> {got!r}"
              f"  期望 {want!r}")

    # ---- 用户自定义规则同样参与前缀消歧（不是写死给内置规则的） ----
    def run_with(engine, keys):
        conv = Converter(engine)
        doc = ""
        for k in keys:
            if k == "backspace":
                doc = doc[:-1]
            elif k == "space":
                doc += " "
            elif len(k) == 1:
                doc += k
            a = conv.feed(k)
            if a:
                doc = doc[:len(doc) - a.delete_n] + a.text
        return doc

    def report(name, ok, extra=""):
        global failed, total
        total += 1
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {name}{('  ' + extra) if extra else ''}")

    custom = RuleEngine({"qq": "ḳ", "qqq": "ḵ"})
    report("自定义 qq / qqq：短序列变为待定",
           custom.classify("qq") == EXACT_PENDING and custom.classify("qqq") == EXACT_NOW,
           f"{custom.classify('qq')} / {custom.classify('qqq')}")
    report("自定义 qq：键入后先等待，不立即转换",
           run_with(custom, ["q", "q"]) == "qq")
    report("自定义 qqq：第三键走更长规则",
           run_with(custom, ["q", "q", "q"]) == "ḵ")
    report("自定义 qq：空格终结后冲账",
           run_with(custom, ["q", "q", "space"]) == "ḳ ")
    report("自定义 qq：无关按键终结后冲账",
           run_with(custom, ["q", "q", "z"]) == "ḳz")
    only_short = RuleEngine({"qq": "ḳ"})
    report("删掉更长的 qqq 后 qq 立即转换",
           only_short.classify("qq") == EXACT_NOW and run_with(only_short, ["q", "q"]) == "ḳ")
    grown = RuleEngine({".m": "ṃ", ".mh": "m̐h"})
    report("给已有 .m 补一条 .mh 后，.m 自动变成待定",
           grown.classify(".m") == EXACT_PENDING
           and run_with(grown, [".", "m"]) == ".m"
           and run_with(grown, [".", "m", "space"]) == "ṃ ")

    print(f"\n{total - failed}/{total} 通过")
    sys.exit(1 if failed else 0)
