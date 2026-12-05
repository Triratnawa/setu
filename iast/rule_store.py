# -*- coding: utf-8 -*-
"""``rules.json`` 的文档模型（纯函数，无 UI，与平台无关）。

规则文件格式::

    {"version": 1, "rules": [{"seq": "aa", "result": "ā"}, ...]}

语义与 ``rule_engine.parse_rules()`` 完全一致：小写建键、**首次出现生效**。
``rules`` 数组的**顺序**就是语义（决定谁生效），所以增删改都保持顺序。

首次启动时若只有旧的 ``rules.txt``，由 :func:`migrate_txt_to_json` 一次性导入，
并把旧文件改名为 ``rules.txt.legacy`` 留档；此后程序只读写 ``rules.json``。
"""
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from . import i18n

JSON_VERSION = 1
DEFAULT_FILENAME = "rules.json"
DEFAULT_SUFFIX = ".default"
BACKUP_KEEP = 5
BACKUP_DIR_NAME = "backups"

SEQ_RE = re.compile(r"[A-Za-z.,]{1,8}")
SEQ_MAX = 8
_WS = " \t\u3000"

# 旧 txt 格式（仅用于一次性导入）
_TXT_PAIR_RE = re.compile(r"【(.+?)】([^\s【】]+)")
_TXT_ASSIGN_RE = re.compile(r"^\s*([a-zA-Z.,]{1,8})\s*(?:=>|->|=)\s*(\S+?)\s*$")


class Rule:
    """一条规则：序列 + 结果 + 在数组中的位置。"""

    __slots__ = ("seq", "result", "index", "effective", "duplicate_of",
                 "duplicate_same", "pending")

    def __init__(self, seq, result, index=0):
        self.seq = seq
        self.result = result
        self.index = index           # 0 基
        self.effective = True
        self.duplicate_of = 0        # 生效那条的 1 基序号；0 表示自身生效
        self.duplicate_same = False  # 重复且结果与生效条目完全相同（无可观察差别）
        self.pending = False

    @property
    def line_label(self):
        """显示用的序号（1 基）。"""
        return self.index + 1

    def __repr__(self):
        return f"Rule({self.seq!r}->{self.result!r} #{self.line_label})"


Entry = Rule        # 兼容旧名字


class Document:
    def __init__(self, path):
        self.path = Path(path)
        self.entries = []
        self.stat = None
        self.new_seqs = set()
        self.changed_seqs = set()
        self.counts = {"add": 0, "modify": 0, "delete": 0}
        self.note = ""

    # ---------- 读写 ----------
    @classmethod
    def load(cls, path):
        doc = cls(path)
        doc.reload()
        return doc

    def reload(self):
        path = Path(self.path)
        data = json.loads(path.read_text(encoding="utf-8"))
        self.entries = []
        seen = set()
        for item in data.get("rules", []):
            if not isinstance(item, dict):
                continue
            seq = str(item.get("seq", "")).strip()
            result = str(item.get("result", "")).strip()
            if not seq or not result:
                continue
            key = seq.lower()
            if key in seen:
                continue                    # 文件里手写的重复项按首次生效读入
            seen.add(key)
            self.entries.append(Rule(seq, result))
        self.note = str(data.get("note", ""))
        self.stat = file_state(path)
        self.clear_changes()
        self._reindex()

    def to_data(self):
        return {
            "version": JSON_VERSION,
            "note": self.note or i18n.t("rules.json.note"),
            "rules": [{"seq": e.seq, "result": e.result} for e in self.entries],
        }

    def serialize(self):
        return json.dumps(self.to_data(), ensure_ascii=False, indent=2) + "\n"

    def clear_changes(self):
        self.new_seqs.clear()
        self.changed_seqs.clear()
        self.counts = {"add": 0, "modify": 0, "delete": 0}

    # ---------- 派生信息 ----------
    def _reindex(self):
        seen = {}
        for i, entry in enumerate(self.entries):
            entry.index = i
            key = entry.seq.lower()
            if key in seen:
                first = seen[key]
                entry.effective = False
                entry.duplicate_of = first.line_label
                entry.duplicate_same = (first.result == entry.result)
            else:
                entry.effective = True
                entry.duplicate_of = 0
                entry.duplicate_same = False
                seen[key] = entry
        keys = list(seen)
        for entry in self.entries:
            key = entry.seq.lower()
            entry.pending = any(len(k) > len(key) and k.startswith(key) for k in keys)

    def to_mapping(self):
        """与 parse_rules() 完全一致（小写键、首次出现赢）。"""
        mapping = {}
        for entry in self.entries:
            mapping.setdefault(entry.seq.lower(), entry.result)
        return mapping

    @property
    def effective_count(self):
        return sum(1 for e in self.entries if e.effective)

    @property
    def duplicate_same_count(self):
        return sum(1 for e in self.entries if e.duplicate_same)

    @property
    def dirty(self):
        return bool(self.new_seqs or self.changed_seqs)

    def status_text(self, entry):
        parts = []
        if entry.effective:
            parts.append(i18n.t("rules.status.effective"))
            if entry.seq.lower() in self.new_seqs:
                parts.append(i18n.t("rules.status.new"))
        elif entry.duplicate_same:
            parts.append(i18n.t("rules.status.duplicate_same", line=entry.duplicate_of))
        else:
            parts.append(i18n.t("rules.status.overridden", line=entry.duplicate_of))
        if entry.pending:
            parts.append(i18n.t("rules.status.pending"))
        if entry.seq.lower() in self.changed_seqs:
            parts.append(i18n.t("rules.status.unsaved"))
        return " · ".join(parts)

    def conflict(self, seq, ignore_entry=None):
        """同序列重复的生效条目（不含 ignore_entry 自己）。"""
        key = seq.lower()
        for entry in self.entries:
            if entry is ignore_entry:
                continue
            if entry.effective and entry.seq.lower() == key:
                return entry
        return None

    # ---------- 变更 ----------
    def set_result(self, entry, new_result):
        entry.result = new_result
        self.changed_seqs.add(entry.seq.lower())
        self.counts["modify"] += 1
        self._reindex()

    def rename_seq(self, entry, new_seq):
        self.changed_seqs.add(entry.seq.lower())
        entry.seq = new_seq
        self.changed_seqs.add(new_seq.lower())
        self.counts["modify"] += 1
        self._reindex()

    def delete(self, entry):
        """删除一条规则；返回给用户的提示（可能为 None）。"""
        if entry in self.entries:
            self.entries.remove(entry)
        self.changed_seqs.add(entry.seq.lower())
        self.counts["delete"] += 1
        self._reindex()
        return None

    def add(self, seq, result):
        """在末尾追加一条规则（数组顺序靠后者不会覆盖前面的同名规则）。"""
        self.entries.append(Rule(seq, result))
        self.new_seqs.add(seq.lower())
        self.counts["add"] += 1
        self._reindex()

    def replace_all(self, pairs):
        """用 ``[(seq, result)]`` 整体替换（用于「恢复默认」/导入）。

        同一序列（不区分大小写）只保留**首次出现**，与引擎语义一致。
        """
        seen = set()
        entries = []
        for seq, result in pairs:
            key = str(seq).lower()
            if not seq or not result or key in seen:
                continue
            seen.add(key)
            entries.append(Rule(seq, result))
        self.entries = entries
        self._reindex()

    def pairs(self):
        return [(e.seq, e.result) for e in self.entries]


# ---------- 校验（store 与 UI 共用） ----------
def validate(seq, result, doc=None, ignore_entry=None):
    """返回 ``[(level, key, params)]``；level ∈ error / warn / info。

    只返回**文案键与参数**，本地化交给 UI（``i18n.t``），这样校验逻辑与语言无关。
    """
    issues = []
    if not seq:
        issues.append(("error", "rules.warn.seq_empty", {}))
    elif len(seq) > SEQ_MAX:
        issues.append(("error", "rules.warn.seq_long", {"max": SEQ_MAX}))
    elif not SEQ_RE.fullmatch(seq):
        issues.append(("error", "rules.warn.seq_chars", {}))
    elif any(ch.isupper() for ch in seq):
        issues.append(("warn", "rules.warn.uppercase", {}))
    if not result:
        issues.append(("error", "rules.warn.result_empty", {}))
    else:
        if any(ch.isspace() or ch in _WS for ch in result):
            issues.append(("error", "rules.warn.result_space", {}))
        if "【" in result or "】" in result:
            issues.append(("error", "rules.warn.result_brackets", {}))
    if doc is not None and seq:
        other = doc.conflict(seq, ignore_entry)
        if other is not None:
            issues.append(("warn", "rules.msg.duplicate_note",
                           {"line": other.line_label}))
        key = seq.lower()
        for entry in doc.entries:
            if ignore_entry is not None and entry is ignore_entry:
                continue
            other_key = entry.seq.lower()
            if len(other_key) > len(key) and other_key.startswith(key):
                issues.append(("info", "rules.warn.prefix_pending",
                               {"other": entry.seq, "seq": seq}))
                break
            if len(key) > len(other_key) and key.startswith(other_key):
                issues.append(("info", "rules.warn.prefix_makes_pending",
                               {"seq": seq, "other": entry.seq}))
                break
    return issues


# ---------- 安全写入 ----------
def file_state(path):
    st = Path(path).stat()
    return (st.st_mtime_ns, st.st_size)


def backup_dir(path):
    """备份目录：与规则文件同级的 ``backups/``，免得每次保存都在根目录落文件。"""
    return Path(path).parent / BACKUP_DIR_NAME


def backup_label(path, bak=None):
    """界面上显示的短备份名，如 ``backups/rules.json.bak-20261205-203120``。"""
    if bak is None:
        return BACKUP_DIR_NAME + "/"
    bak = Path(bak)
    return f"{bak.parent.name}/{bak.name}" if bak.parent.name else bak.name


def backup(path, keep=BACKUP_KEEP):
    """备份到 ``backups/rules.json.bak-YYYYMMDD-HHMMSS``，最多保留 keep 份。"""
    path = Path(path)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = backup_dir(path)
    folder.mkdir(parents=True, exist_ok=True)
    dst = folder / f"{path.name}.bak-{stamp}"
    shutil.copy2(path, dst)
    baks = sorted(folder.glob(f"{path.name}.bak-*"),
                  key=lambda p: p.stat().st_mtime, reverse=True)
    for old in baks[keep:]:
        try:
            old.unlink()
        except OSError:
            pass
    return dst


def migrate_backups(path):
    """把旧版本散落在规则文件旁的 ``*.bak-*`` 挪进 ``backups/``；返回移动条数。"""
    path = Path(path)
    folder = backup_dir(path)
    moved = 0
    for old in sorted(path.parent.glob(f"{path.name}.bak-*")):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / old.name
            if target.exists():
                target = folder / f"{old.name}-moved"
            shutil.move(str(old), str(target))
            moved += 1
        except OSError:
            pass
    return moved


def atomic_write(path, text):
    """先写临时文件再 os.replace；失败时原文件保持不变。"""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def default_path(path):
    """出厂基线：同目录的 rules.default.json。"""
    path = Path(path)
    return path.with_name(path.stem + DEFAULT_SUFFIX + path.suffix)


def ensure_default(path):
    """基线不存在时，用当前规则文件补一份。"""
    base = default_path(path)
    if not base.exists() and Path(path).exists():
        shutil.copy2(path, base)
    return base


def save_document(doc, path=None):
    """备份 → 原子写回规则文件；返回备份文件路径（新建文件时为 None）。"""
    target = Path(path or doc.path)
    bak = backup(target) if target.exists() else None
    text = doc.serialize()
    atomic_write(target, text)
    doc.path = target
    doc.stat = file_state(target)
    return bak


# ---------- 由旧的 rules.txt 一次性导入 ----------
def import_rules_from_txt(txt_path):
    """按文件顺序读出 ``[(seq, result)]``（保留重复项，与旧引擎的匹配语义一致）。"""
    text = Path(txt_path).read_text(encoding="utf-8")
    pairs = []
    for line in text.splitlines():
        for result, seq in _TXT_PAIR_RE.findall(line):
            seq, result = seq.strip(), result.strip()
            if seq and result:
                pairs.append((seq, result))
        m = _TXT_ASSIGN_RE.match(line)
        if m:
            pairs.append((m.group(1), m.group(2)))
    return pairs


def migrate_txt_to_json(txt_path, json_path=None, keep_legacy=True):
    """把旧 ``rules.txt`` 导入为 ``rules.json``，并把旧文件改名留档。

    返回 ``(导入条数, 旧文件新路径或 None)``。
    """
    txt_path = Path(txt_path)
    json_path = Path(json_path or txt_path.with_name(DEFAULT_FILENAME))
    pairs = import_rules_from_txt(txt_path)
    doc = Document(json_path)
    doc.replace_all(pairs)                 # 同一序列只保留首次出现
    atomic_write(json_path, doc.serialize())
    legacy = None
    if keep_legacy:
        legacy = txt_path.with_name(txt_path.name + ".legacy")
        try:
            if legacy.exists():
                legacy.unlink()
            txt_path.rename(legacy)
        except OSError:
            legacy = None
    return len(doc.entries), legacy


# --------------------------------------------------------------------------
if __name__ == "__main__":
    import tempfile

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from iast.rule_engine import RuleEngine, parse_rules

    root = Path(__file__).resolve().parents[1]
    real = root / "rules.default.json"
    failed = 0
    total = 0

    def check(name, ok, extra=""):
        global failed, total
        total += 1
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {name}{('  ' + str(extra)) if extra else ''}")

    def _tmpdir():
        """优先系统临时目录；受限环境（不可写 TEMP）退回项目内临时目录。"""
        try:
            d = Path(tempfile.mkdtemp(prefix="iast-rules-"))
            (d / ".probe").write_text("x", encoding="utf-8")
            return d
        except Exception:
            fallback = root / ".tmp-rule-store"
            fallback.mkdir(exist_ok=True)
            return fallback

    tmpdir = _tmpdir()

    # 1) 默认规则可解析，且与引擎一致
    doc = Document.load(real)
    check("rules.default.json 可载入", bool(doc.entries), f"{len(doc.entries)} 条")
    check("to_mapping() 与 parse_rules() 一致",
          doc.to_mapping() == parse_rules(real), f"{len(doc.to_mapping())} 条")

    # 2) 序列化幂等
    check("未修改时 serialize() 与原文件逐字符相同",
          doc.serialize() == real.read_text(encoding="utf-8"))

    # 3) 改结果 → mapping 只变该键
    src = tmpdir / DEFAULT_FILENAME
    src.write_text(doc.serialize(), encoding="utf-8")
    d = Document.load(src)
    target = next(e for e in d.entries if e.seq == "aa")
    d.set_result(target, "āā")
    mapping = d.to_mapping()
    check("改结果：mapping 只变该键",
          mapping["aa"] == "āā" and mapping["ii"] == next(
              e.result for e in d.entries if e.seq == "ii"))

    # 4) 新增 → 删除
    d = Document.load(src)
    before = dict(d.to_mapping())
    d.add("am", "aṃ")
    mapping = d.to_mapping()
    check("新增规则：多一条且在末尾", mapping.get("am") == "aṃ"
          and d.entries[-1].seq == "am")
    d.delete(next(e for e in d.entries if e.seq == "am"))
    check("删除新增规则：mapping 回到原值", d.to_mapping() == before)

    # 5) 大写序列：首字母决定结果大小写（引擎语义不变）
    d = Document.load(src)
    d.rename_seq(next(x for x in d.entries if x.seq == "aa"), "Aa")
    out = tmpdir / "upper.json"
    out.write_text(d.serialize(), encoding="utf-8")
    engine = RuleEngine.from_file(str(out))
    check("大写序列：匹配不区分大小写、首字母决定结果大小写",
          engine.classify("aa") != "none" and engine.result_for("aa") == "ā"
          and engine.result_for("Aa") == "Ā",
          f"{engine.result_for('aa')!r}/{engine.result_for('Aa')!r}")

    # 5b) rename_seq / set_result 都是原地修改同一个 Rule 对象
    #     （规则编辑器据此不必按序号反查，反查在改名撞车时会拿错条目）
    d = Document.load(src)
    target = next(x for x in d.entries if x.seq == "ii")
    d.rename_seq(target, "Iii")
    check("rename_seq 原地改名：引用仍指向列表里的同一条",
          target.seq == "Iii" and any(e is target for e in d.entries),
          f"{target.seq!r}")
    d.set_result(target, "īī")
    check("set_result 原地改值：同一对象、映射已同步",
          target.result == "īī" and d.to_mapping()["iii"] == "īī")

    # 6) 重复规则：结果相同 / 结果不同
    d = Document.load(src)
    d.add("aa", "ā")
    d.add("aa", "à")
    same = [e for e in d.entries if e.duplicate_same]
    diff = [e for e in d.entries if not e.effective and not e.duplicate_same]
    check("同序列同结果 → duplicate_same（不算失效）", len(same) == 1
          and d.duplicate_same_count == 1, f"same={len(same)} diff={len(diff)}")
    check("同序列不同结果 → 被覆盖", len(diff) == 1
          and diff[0].duplicate_of == d.conflict("aa").line_label,
          f"duplicate_of={diff[0].duplicate_of if diff else None}")

    # 7) 存盘 → 备份 → 重新载入
    d = Document.load(src)
    d.add("zy", "ẑ")
    bak = save_document(d)
    check("保存生成备份文件", bak is not None and bak.exists(),
          bak.name if bak else "")
    check("备份落在 backups/ 子目录、根目录不留文件",
          bak is not None and bak.parent.name == BACKUP_DIR_NAME
          and not list(src.parent.glob(f"{src.name}.bak-*")),
          backup_label(src, bak))
    again = Document.load(src)
    check("重新载入后新规则仍在", again.to_mapping().get("zy") == "ẑ")

    # 7b) 旧版散落在根目录的备份会被搬进 backups/
    stray = src.parent / f"{src.name}.bak-19990101-000000"
    stray.write_text("old", encoding="utf-8")
    moved = migrate_backups(src)
    check("旧备份迁移进 backups/",
          moved == 1 and not stray.exists()
          and (backup_dir(src) / stray.name).exists(), f"moved={moved}")
    check("备份最多保留 BACKUP_KEEP 份",
          len(list(backup_dir(src).glob(f"{src.name}.bak-*"))) <= BACKUP_KEEP,
          len(list(backup_dir(src).glob(f"{src.name}.bak-*"))))

    # 8) 损坏文件的行为
    bad = tmpdir / "bad.json"
    bad.write_text("{ not json", encoding="utf-8")
    try:
        Document.load(bad)
        check("损坏文件应抛异常", False)
    except Exception:
        check("损坏文件抛异常（由调用方提示）", True)

    # 9) txt → json 迁移
    legacy_dir = tmpdir / "legacy"
    legacy_dir.mkdir(exist_ok=True)
    txt = legacy_dir / "rules.txt"
    txt.write_text("来源：测试\n"
                   "　　【ā】aa　【ī】ii　说明文字\n"
                   "　　【ā】aa\n"
                   "ka => क\n", encoding="utf-8")
    count, legacy = migrate_txt_to_json(txt, legacy_dir / DEFAULT_FILENAME)
    migrated = Document.load(legacy_dir / DEFAULT_FILENAME)
    check("txt 迁移：去重后条数与顺序正确", count == 3
          and [e.seq for e in migrated.entries] == ["aa", "ii", "ka"],
          str([e.seq for e in migrated.entries]))
    check("txt 迁移：旧文件改名为 .legacy", legacy is not None
          and legacy.name == "rules.txt.legacy" and not txt.exists(),
          legacy.name if legacy else "")
    check("txt 迁移后引擎结果与旧解析一致",
          migrated.to_mapping()["aa"] == "ā"
          and migrated.to_mapping()["ka"] == "क")

    # 10) 编辑器标记：自定义规则同样会标出“待定序列”
    prefix_src = tmpdir / "prefix.json"
    prefix_src.write_text(json.dumps({
        "version": 1,
        "rules": [{"seq": "qq", "result": "ḳ"}, {"seq": "qqq", "result": "ḵ"},
                  {"seq": "zz", "result": "ẑ"}],
    }, ensure_ascii=False), encoding="utf-8")
    d = Document.load(prefix_src)
    by_seq = {e.seq: e for e in d.entries}
    check("自定义规则：短序列被标记为待定",
          by_seq["qq"].pending is True and by_seq["qqq"].pending is False
          and by_seq["zz"].pending is False,
          str({k: v.pending for k, v in by_seq.items()}))
    check("自定义规则：状态文案含“待定”",
          "待定" in d.status_text(by_seq["qq"]) or
          d.status_text(by_seq["qq"]) != d.status_text(by_seq["qqq"]),
          d.status_text(by_seq["qq"]))

    # 校验函数
    check("校验：非法序列报错",
          any(lv == "error" for lv, _k, _p in validate("abc!", "x")))
    check("校验：结果含空格报错",
          any(lv == "error" for lv, _k, _p in validate("ab", "a b")))
    check("校验：大写序列给提示",
          any(lv == "warn" for lv, _k, _p in validate("Aa", "ā")))
    check("校验：重复给提示",
          any(k == "rules.msg.duplicate_note" for _lv, k, _p in
              validate("aa", "ā", doc=Document.load(real))))
    check("校验：前缀给提示",
          any(k == "rules.warn.prefix_pending" for _lv, k, _p in
              validate(",r", "x", doc=Document.load(real))))
    check("校验：提示文案可本地化",
          all(i18n.t(k, **p).strip() for _lv, k, p in
              validate("abc!", "x") + validate("aa", "ā", doc=Document.load(real))))

    try:
        shutil.rmtree(tmpdir, ignore_errors=True)
    except Exception:
        pass
    print(f"\n{total - failed}/{total} 通过")
    sys.exit(1 if failed else 0)
