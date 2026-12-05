# -*- coding: utf-8 -*-
"""规则解析与匹配引擎。

规则保存在同目录的 ``rules.json``（由图形界面「转换规则编辑器」维护）::

    {"version": 1, "rules": [{"seq": "aa", "result": "ā"}, ...]}

匹配规则：
- 序列大小写不敏感；结果大小写由序列中第一个字母的大小写决定；
- 同一序列出现多次时**首次出现的那条生效**（与图形界面的“生效 / 被覆盖”标记一致）。
"""
import json
import sys
from pathlib import Path

EXACT_NOW = "exact_now"          # 精确匹配且非更长规则前缀 → 立即转换
EXACT_PENDING = "exact_pending"  # 精确匹配但可能是更长规则前缀 → 暂等
PREFIX = "prefix"                # 仅是某规则前缀 → 等待
NONE = "none"                    # 无匹配 → 截断缓冲

def parse_rules_data(data):
    """把 ``rules.json`` 的字典解析为 ``{lower_seq: result}``（重复取首次出现）。"""
    rules = {}
    for item in (data or {}).get("rules", []):
        if not isinstance(item, dict):
            continue
        seq = str(item.get("seq", "")).strip()
        result = str(item.get("result", "")).strip()
        if seq and result:
            rules.setdefault(seq.lower(), result)
    return rules


def parse_rules(path):
    """解析规则文件（``rules.json``），返回 {lower_seq: result}（重复映射取首次出现）。"""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_rules_data(data)


class RuleEngine:
    def __init__(self, rules):
        self._rules = dict(rules)
        self._keys = sorted(self._rules, key=len, reverse=True)
        self.max_len = max((len(k) for k in self._rules), default=0)

    @classmethod
    def from_file(cls, path):
        return cls(parse_rules(path))

    def __len__(self):
        return len(self._rules)

    def __contains__(self, lower_key):
        return lower_key in self._rules

    def is_prefix_key(self, lower_key):
        return any(k.startswith(lower_key) for k in self._keys)

    def classify(self, raw_seq):
        key = raw_seq.lower()
        if key in self._rules:
            for k in self._keys:
                if len(k) > len(key) and k.startswith(key):
                    return EXACT_PENDING
            return EXACT_NOW
        return PREFIX if self.is_prefix_key(key) else NONE

    def result_for(self, raw_seq):
        """按“第一个字母的大小写决定输出大小写”返回转换结果。"""
        result = self._rules[raw_seq.lower()]
        for ch in raw_seq:
            if ch.isalpha():
                return result.upper() if ch.isupper() else result
        return result

    def longest_prefix_suffix_len(self, raw_seq):
        """raw_seq 中最长的、本身是某规则前缀的后缀长度（用于缓冲截断）。"""
        for k in range(min(len(raw_seq) - 1, self.max_len), 0, -1):
            if self.is_prefix_key(raw_seq[-k:].lower()):
                return k
        return 0

    def items(self):
        return sorted(self._rules.items(), key=lambda kv: (len(kv[0]), kv[0]))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    path = sys.argv[1] if len(sys.argv) > 1 else "rules.json"
    engine = RuleEngine.from_file(path)
    for seq, res in engine.items():
        print(f"{seq!r:>10} -> {res}    (大写 {res.upper()})")
    print(f"\n共 {len(engine)} 条唯一映射，最长序列 {engine.max_len} 键")
