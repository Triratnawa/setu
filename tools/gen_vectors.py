# -*- coding: utf-8 -*-
"""重新生成前端默认规则与一致性向量。

用法::

    python web/test/gen_vectors.py            # 重算期望值（保留原有按键序列）
    python web/test/gen_vectors.py --rules    # 只重新生成 web/js/rules-data.js

改动 ``rules.json`` / ``rules.default.json`` 之后跑一次这个脚本，
再跑 ``node web/test/parity.test.js``，前端与桌面版即始终对齐。

说明：``roman`` / ``deva`` 两组是随机按键序列，本脚本**保留序列、重算期望**，
所以覆盖率不随规则变化而丢失；要换一批随机序列用 ``--reseed``。
"""
import json
import random
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
# 兼容两种布局：源码树（web/test/gen_vectors.py）与桌面仓库（tools/gen_vectors.py，产物写给同级 setu-web）
ROOT = _HERE.parents[2] if (_HERE.parents[2] / "iast").is_dir() else _HERE.parents[1]
WEB = (ROOT / "web") if (ROOT / "web").is_dir() else (ROOT.parent / "setu-web")
sys.path.insert(0, str(ROOT))

from iast import devanagari, devanagari_reverse, rule_engine          # noqa: E402
from iast.converter import Converter                                  # noqa: E402
from iast.deva_converter import DevaConverter                         # noqa: E402

VECTORS = WEB / "test" / "vectors.json"
RULES_JS = WEB / "js" / "rules-data.js"


def _show(path):
    try:
        return str(Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


def rules_path():
    """优先用出厂基线，保证与网页一致。"""
    base = ROOT / "rules.default.json"
    return base if base.exists() else ROOT / "rules.json"


def load_pairs():
    data = json.loads(rules_path().read_text(encoding="utf-8"))
    pairs = []
    for item in data.get("rules", []):
        seq = str(item.get("seq", "")).strip()
        result = str(item.get("result", "")).strip()
        if seq and result:
            pairs.append((seq, result))
    return pairs


def write_rules_js(pairs):
    body = ",\n".join(
        f'    {{ seq: {json.dumps(seq, ensure_ascii=False)}, '
        f'result: {json.dumps(res, ensure_ascii=False)} }}'
        for seq, res in pairs)
    text = (
        "/* 默认转换规则（与桌面版 rules.default.json 一致，"
        "由 web/test/gen_vectors.py 生成）。\n"
        " * 浏览器内可增删改，改动存在 localStorage，不会回写本文件。 */\n"
        "(function (root) {\n"
        "  'use strict';\n"
        "  var DEFAULT_RULES = [\n"
        f"{body},\n"
        "  ];\n"
        "  root.SetuRules = { DEFAULT_RULES: DEFAULT_RULES };\n"
        "  if (typeof module !== 'undefined' && module.exports) "
        "module.exports = root.SetuRules;\n"
        "})(typeof globalThis !== 'undefined' ? globalThis : this);\n"
    )
    RULES_JS.write_text(text, encoding="utf-8")
    return RULES_JS


def run_roman(engine, keys):
    conv = Converter(engine)
    doc = ""
    for k in keys:
        if k == "backspace":
            doc = doc[:-1]
        elif k == "space":
            doc += " "
        else:
            doc += k
        act = conv.feed(k)
        if act:
            doc = doc[:len(doc) - act.delete_n] + act.text
    return doc


def run_deva(engine, keys):
    conv = DevaConverter(engine)
    doc = ""
    for k in keys:
        if k == "backspace":
            doc = doc[:-1]
        elif k == "space":
            doc += " "
        else:
            doc += k
        act = conv.feed(k)
        if act:
            doc = doc[:len(doc) - act.delete_n] + act.text
    return doc


ALPHABET = ["a", "i", "u", "e", "o", "k", "r", "l", "m", "n", "s", "t", "d",
            "h", "j", "g", ".", ",", "|", "'", "A", "R", "S", "N", "M", "H",
            "backspace", "space", "1", "x"]


def reseed(vec, engine, count=375, seed=20261205):
    rng = random.Random(seed)
    vec["roman"] = []
    vec["deva"] = []
    for _ in range(count):
        keys = [rng.choice(ALPHABET) for _ in range(rng.randint(2, 14))]
        vec["roman"].append({"keys": keys, "doc": run_roman(engine, keys)})
        vec["deva"].append({"keys": keys, "doc": run_deva(engine, keys)})


def main(argv):
    pairs = load_pairs()
    written = write_rules_js(pairs)
    print(f"已写入 {_show(written)}（{len(pairs)} 条）")
    if "--rules" in argv:
        return 0

    engine = rule_engine.RuleEngine.from_file(str(rules_path()))
    vec = json.loads(VECTORS.read_text(encoding="utf-8"))

    if "--reseed" in argv:
        reseed(vec, engine)
        print("已重新抽样按键序列")

    for case in vec["render"]:
        case["out"] = devanagari.render(case["text"], case["final"])
    for case in vec["text"]:
        case["out"] = devanagari.to_devanagari_text(case["in"])
    for case in vec["roman"]:
        case["doc"] = run_roman(engine, case["keys"])
    for case in vec["deva"]:
        case["doc"] = run_deva(engine, case["keys"])
    for case in vec.get("reverse", []):
        case["iast"] = devanagari_reverse.to_iast(case["in"], "iast")
        case["iso"] = devanagari_reverse.to_iast(case["in"], "iso")
    for case in vec.get("counts", []):
        case["deva"] = devanagari_reverse.count_devanagari(case["in"])
        case["latin"] = devanagari_reverse.count_latin(case["in"])

    VECTORS.write_text(json.dumps(vec, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
    total = sum(len(v) for v in vec.values())
    print(f"已重算 {_show(VECTORS)}（{total} 条向量）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
