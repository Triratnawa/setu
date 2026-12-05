# -*- coding: utf-8 -*-
"""转换规则图形化编辑器（Tkinter / ttk，独立 Toplevel）。

数据源是 ``rules.json``：界面上的增删改都作用在内存模型上，
保存时「备份 → 临时文件 → 原子替换」，随后调用 ``App.reload_rules()`` 立即生效。
程序不再读取任何 txt 规则文件。
切换界面语言时只重建窗口部件，内存中的 :class:`rule_store.Document`
与未保存修改保持不变（不重新载入文件）。
"""
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from . import debuglog, i18n, rule_store
from .devanagari import render
from .settings_ui import BG, INK, RED, TEAL, deva_font

LETTERS = ["ā", "ī", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "ṃ", "ḥ", "ṅ", "ñ", "ṭ", "ḍ",
           "ṇ", "ś", "ṣ", "m̐"]
_LEVEL_COLOR = {"error": RED, "warn": "#B26A00", "info": TEAL}


def _case_adjusted(seq, result):
    """按 rule_engine 语义：序列中第一个字母大写 → 结果大写。"""
    for ch in seq:
        if ch.isalpha():
            return result.upper() if ch.isupper() else result
    return result


def _issue_text(issue):
    """把 ``(level, key, params)`` 或旧式 ``(level, text)`` 统一成显示文本。"""
    if len(issue) == 3:
        level, key, params = issue
        return level, i18n.t(key, **params)
    level, text = issue
    return level, text


class RulesEditor:
    def __init__(self, master, app):
        self.app = app
        self.master = master
        self.path = Path(app.cfg["rule_file"])
        self.doc = None
        self._rows = {}
        self._create_window()
        self._load()
        self.show()

    # ---------- 窗口与部件 ----------
    def _create_window(self):
        wide = i18n.language() == "en"
        self.win = tk.Toplevel(self.master)
        self.win.withdraw()
        self.win.title(i18n.t("rules.title", name=i18n.name(), file=self.path.name))
        self.win.configure(bg=BG, padx=12, pady=10)
        self.win.geometry("1000x660" if wide else "880x620")
        self.win.minsize(940 if wide else 820, 560)
        self.win.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build()
        self._refresh()

    def show(self):
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def rebuild(self):
        """按当前语言重建部件；保留路径、Document、搜索词与选中行。"""
        search = ""
        selected = None
        try:
            search = self.search_var.get()
            entry = self._selected()
            selected = entry.seq if entry is not None else None
        except Exception:                                  # noqa: BLE001
            pass
        old = self.win
        self._rows = {}
        self._create_window()
        try:
            old.destroy()
        except Exception:                                  # noqa: BLE001
            pass
        self.search_var.set(search)
        self._refresh()
        if selected:
            for iid, entry in self._rows.items():
                if entry.seq == selected:
                    self.tree.selection_set(iid)
                    self.tree.see(iid)
                    break
        self.show()
        if self.doc is not None:
            self.status_var.set(i18n.t("rules.msg.loaded")
                                if not self.doc.dirty else self.status_var.get())

    # ---------- 构建界面 ----------
    def _build(self):
        f = i18n.fonts()
        small, font = f["small"], f["font"]
        wide = i18n.language() == "en"

        tk.Label(self.win, text=i18n.name(), bg=BG, fg=RED, font=f["title"]
                 ).pack(anchor="w")
        self.path_var = tk.StringVar()
        tk.Label(self.win, textvariable=self.path_var, bg=BG, fg=TEAL,
                 font=small, anchor="w", justify="left").pack(fill="x", pady=(2, 0))
        self.info_var = tk.StringVar()
        tk.Label(self.win, textvariable=self.info_var, bg=BG, fg=INK,
                 font=small, anchor="w").pack(fill="x")

        search_row = tk.Frame(self.win, bg=BG)
        search_row.pack(fill="x", pady=(6, 4))
        tk.Label(search_row, text=i18n.t("rules.search"), bg=BG, fg=INK,
                 font=font).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh())
        tk.Entry(search_row, textvariable=self.search_var, font=font, width=28,
                 bg="#FFFDF7", fg=INK, relief="flat", highlightthickness=1,
                 highlightbackground=TEAL).pack(side="left")

        style = ttk.Style(self.win)
        # 表格里既有 IAST/ISO 拉丁文本也有天城文：必须用拉丁字体渲染，
        # 否则印地字体把 U+0325（下加圈）画得和下加点一样，r̥ 看着像 ṛ。
        style.configure("Rules.Treeview", font=i18n.latin_font(12), rowheight=26,
                        background="#FFFDF7", fieldbackground="#FFFDF7")
        style.configure("Rules.Treeview.Heading", font=font)
        frame = tk.Frame(self.win, bg=BG)
        frame.pack(fill="both", expand=True)
        columns = ("seq", "result", "deva", "status")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings",
                                 style="Rules.Treeview", selectmode="browse")
        widths = ((140, 200, 210, 300) if wide else (110, 190, 210, 260))
        for col, key, width in zip(columns,
                                   ("rules.col.seq", "rules.col.result",
                                    "rules.col.deva", "rules.col.status"),
                                   widths):
            self.tree.heading(col, text=i18n.t(key))
            self.tree.column(col, width=width, anchor="w", stretch=(col != "seq"))
        self.tree.tag_configure("overridden", foreground="#8A8A8A")
        self.tree.tag_configure("dup_same", foreground="#6B7B7B")
        self.tree.tag_configure("pending", foreground="#B26A00")
        self.tree.tag_configure("new", foreground="#1F5F1F")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self._edit())
        self.tree.bind("<Return>", lambda _e: self._edit())

        buttons = tk.Frame(self.win, bg=BG)
        buttons.pack(fill="x", pady=(8, 0))
        for key, command in (("rules.btn.new", self._new),
                             ("rules.btn.edit", self._edit),
                             ("rules.btn.delete", self._delete),
                             ("rules.btn.save", self._save),
                             ("rules.btn.revert", self._revert),
                             ("rules.btn.reload", self._reload),
                             ("rules.btn.default", self._restore_default)):
            tk.Button(buttons, text=i18n.t(key), command=command, bg=TEAL,
                      fg="#FFF8EB", activebackground=RED, activeforeground="#FFF8EB",
                      relief="flat", font=font, padx=10).pack(side="left", padx=(0, 6))

        self.status_var = tk.StringVar(value="")
        tk.Label(self.win, textvariable=self.status_var, bg=BG, fg=INK,
                 font=small, anchor="w", justify="left").pack(fill="x", pady=(8, 0))

    # ---------- 载入 / 刷新 ----------
    def _load(self):
        try:
            self.doc = rule_store.Document.load(self.path)
        except Exception as exc:                           # noqa: BLE001
            messagebox.showerror(i18n.t("rules.msg.load_failed"),
                                 i18n.t("rules.msg.load_body", error=exc),
                                 parent=self.win)
            self.doc = None
            return
        try:
            rule_store.ensure_default(self.path)
        except Exception:                                  # noqa: BLE001
            pass
        try:
            # 旧版本把备份直接放在规则文件旁边，这里顺手收进 backups/
            rule_store.migrate_backups(self.path)
        except Exception:                                  # noqa: BLE001
            pass
        self.path_var.set(i18n.t("rules.path", path=self.path))
        self._refresh()
        self.status_var.set(i18n.t("rules.msg.loaded"))

    def _refresh(self):
        if self.doc is None or not hasattr(self, "tree"):
            return
        needle = self.search_var.get().strip().lower()
        selected = None
        try:
            entry = self._selected()
            selected = entry.seq if entry is not None else None
        except Exception:                                  # noqa: BLE001
            pass
        self.tree.delete(*self.tree.get_children())
        self._rows = {}
        shown = 0
        for entry in self.doc.entries:
            if needle and needle not in entry.seq.lower() \
                    and needle not in entry.result.lower():
                continue
            tags = []
            if not entry.effective:
                tags.append("dup_same" if entry.duplicate_same else "overridden")
            if entry.pending:
                tags.append("pending")
            if entry.seq.lower() in self.doc.new_seqs:
                tags.append("new")
            iid = self.tree.insert(
                "", "end", tags=tuple(tags),
                values=(entry.seq, entry.result,
                        render(entry.result, final=True),
                        self.doc.status_text(entry)))
            self._rows[iid] = entry
            if selected and entry.seq == selected:
                self.tree.selection_set(iid)
            shown += 1
        text = i18n.t("rules.counts", total=len(self.doc.entries),
                      effective=self.doc.effective_count)
        if self.doc.duplicate_same_count:
            text += i18n.t("rules.counts_duplicate",
                           n=self.doc.duplicate_same_count)
        if needle:
            text += i18n.t("rules.counts_filtered", shown=shown)
        self.info_var.set(text)
        self._update_title()

    def _update_title(self):
        base = i18n.t("rules.title", name=i18n.name(), file=self.path.name)
        self.win.title(base + (i18n.t("rules.dirty") if self.doc.dirty else ""))

    def _selected(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self._rows.get(selection[0])

    # ---------- 增 / 改 / 删 ----------
    def _new(self):
        if self.doc is None:
            return
        data = self._dialog(i18n.t("rules.dialog.new"), "", "")
        if data is None:
            return
        seq, result = data
        self.doc.add(seq, result)
        self._refresh()
        self.status_var.set(i18n.t("rules.msg.added", seq=seq, result=result))

    def _edit(self):
        entry = self._selected()
        if entry is None:
            self.status_var.set(i18n.t("rules.msg.select_first"))
            return
        data = self._dialog(i18n.t("rules.dialog.edit"), entry.seq, entry.result,
                            entry)
        if data is None:
            return
        seq, result = data
        if seq != entry.seq:
            # rename_seq 原地修改同一个 Rule 对象，列表里引用的就是它；
            # 改名后可能和别的条目同序列，按 seq 反查会拿错条目，所以直接用 entry。
            self.doc.rename_seq(entry, seq)
        if result != entry.result:
            self.doc.set_result(entry, result)
        self._refresh()
        self.status_var.set(i18n.t("rules.msg.modified", seq=seq, result=result))

    def _delete(self):
        entry = self._selected()
        if entry is None:
            self.status_var.set(i18n.t("rules.msg.select_first"))
            return
        if not messagebox.askyesno(
                i18n.t("rules.dialog.delete_title"),
                i18n.t("rules.dialog.delete_body", seq=entry.seq,
                       result=entry.result, line=entry.line_label),
                parent=self.win):
            return
        note = self.doc.delete(entry)
        self._refresh()
        self.status_var.set(note or i18n.t("rules.msg.deleted", seq=entry.seq))
        if note:
            messagebox.showinfo(i18n.t("rules.dialog.note_title"), note,
                                parent=self.win)

    # ---------- 保存 / 回退 ----------
    def _save(self):
        if self.doc is None:
            return
        if not self.doc.dirty:
            self.status_var.set(i18n.t("rules.msg.no_changes"))
            return
        try:
            if rule_store.file_state(self.path) != self.doc.stat:
                if messagebox.askyesno(i18n.t("rules.msg.external_title"),
                                       i18n.t("rules.msg.external_body"),
                                       parent=self.win):
                    self._load()
                    self.status_var.set(i18n.t("rules.msg.reloaded"))
                    return
            bad = 0
            for entry in self.doc.entries:
                issues = rule_store.validate(entry.seq, entry.result, self.doc, entry)
                if any(_issue_text(i)[0] == "error" for i in issues):
                    bad += 1
            if bad:
                messagebox.showerror(i18n.t("rules.msg.invalid_title"),
                                     i18n.t("rules.msg.invalid_body", n=bad),
                                     parent=self.win)
                return
            bak = rule_store.save_document(self.doc)
            counts = dict(self.doc.counts)
            self.doc.clear_changes()
            n = 0
            try:
                n = self.app.reload_rules(str(self.path))
            except Exception as exc:                       # noqa: BLE001
                messagebox.showerror(i18n.t("rules.msg.reload_failed"),
                                     i18n.t("rules.msg.reload_body", error=exc),
                                     parent=self.win)
            self._refresh()
            self.status_var.set(i18n.t(
                "rules.msg.saved", n=n,
                backup=rule_store.backup_label(self.path, bak) if bak else "-",
                add=counts["add"], modify=counts["modify"],
                delete=counts["delete"]))
            debuglog.log("规则编辑器保存:", f"增 {counts['add']}",  # i18n: keep
                         f"改 {counts['modify']}", f"删 {counts['delete']}",  # i18n: keep
                         f"规则数 {n}")  # i18n: keep
            try:
                self.app._update_status()
            except Exception:                              # noqa: BLE001
                pass
        except Exception as exc:                           # noqa: BLE001
            messagebox.showerror(i18n.t("rules.msg.save_failed"),
                                 i18n.t("rules.msg.save_body",
                                        file=self.path.name, error=exc),
                                 parent=self.win)

    def _revert(self):
        if self.doc is None:
            return
        if not self.doc.dirty:
            self.status_var.set(i18n.t("rules.msg.no_dirty"))
            return
        if messagebox.askyesno(i18n.t("rules.msg.revert_title"),
                               i18n.t("rules.msg.revert_body"), parent=self.win):
            self._load()

    def _reload(self):
        if self.doc is not None and self.doc.dirty:
            if not messagebox.askyesno(i18n.t("rules.msg.reload_title"),
                                       i18n.t("rules.msg.reload_confirm"),
                                       parent=self.win):
                return
        self._load()
        self.status_var.set(i18n.t("rules.msg.reloaded"))

    def _restore_default(self):
        if self.doc is None:
            return
        base = rule_store.default_path(self.path)   # rules.default.json
        if not base.exists():
            messagebox.showinfo(i18n.t("rules.msg.default_title"),
                                i18n.t("rules.msg.default_missing"),
                                parent=self.win)
            return
        if not messagebox.askyesno(i18n.t("rules.msg.default_title"),
                                   i18n.t("rules.msg.default_confirm1"),
                                   parent=self.win):
            return
        if not messagebox.askyesno(i18n.t("rules.msg.default_title"),
                                   i18n.t("rules.msg.default_confirm2",
                                          file=base.name),
                                   parent=self.win):
            return
        try:
            text = base.read_text(encoding="utf-8")
            bak = rule_store.backup(self.path)
            rule_store.atomic_write(self.path, text)
            self._load()
            self.status_var.set(i18n.t("rules.msg.default_done",
                                       backup=rule_store.backup_label(self.path, bak)))
            try:
                n = self.app.reload_rules(str(self.path))
                self.status_var.set(self.status_var.get()
                                    + i18n.t("rules.msg.default_count", n=n))
            except Exception as exc:                       # noqa: BLE001
                messagebox.showerror(i18n.t("rules.msg.reload_failed"), str(exc),
                                     parent=self.win)
        except Exception as exc:                           # noqa: BLE001
            messagebox.showerror(i18n.t("rules.msg.default_failed"), str(exc),
                                 parent=self.win)

    def _on_close(self):
        if self.doc is not None and self.doc.dirty:
            if not messagebox.askyesno(i18n.t("rules.msg.close_title"),
                                       i18n.t("rules.msg.close_body"),
                                       parent=self.win):
                return
        try:
            # 关掉后要让 App 忘掉这个实例，否则切换语言时会把它重新弹出来
            if getattr(self.app, "rules_editor", None) is self:
                self.app.rules_editor = None
        except Exception:                                  # noqa: BLE001
            pass
        self.win.destroy()

    # ---------- 编辑对话框 ----------
    def _dialog(self, title, seq, result, entry=None):
        f = i18n.fonts()
        dlg = tk.Toplevel(self.win)
        dlg.title(title)
        dlg.transient(self.win)
        dlg.grab_set()
        dlg.configure(bg=BG, padx=14, pady=12)
        dlg.resizable(False, False)

        tk.Label(dlg, text=i18n.t("rules.dialog.seq"), bg=BG, fg=INK,
                 font=f["small"], anchor="w").grid(row=0, column=0, columnspan=2,
                                                   sticky="w")
        seq_var = tk.StringVar(value=seq)
        seq_entry = tk.Entry(dlg, textvariable=seq_var, font=f["font"], width=32,
                            bg="#FFFDF7", fg=INK, relief="flat",
                            highlightthickness=1, highlightbackground=TEAL)
        seq_entry.grid(row=1, column=0, columnspan=2, sticky="we", pady=(0, 8))

        tk.Label(dlg, text=i18n.t("rules.dialog.result"), bg=BG, fg=INK,
                 font=f["small"], anchor="w").grid(row=2, column=0, columnspan=2,
                                                   sticky="w")
        result_var = tk.StringVar(value=result)
        result_entry = tk.Entry(dlg, textvariable=result_var,
                                font=i18n.latin_font(14),
                                width=32, bg="#FFFDF7", fg=INK, relief="flat",
                                highlightthickness=1, highlightbackground=TEAL)
        result_entry.grid(row=3, column=0, columnspan=2, sticky="we", pady=(0, 6))

        letters = tk.Frame(dlg, bg=BG)
        letters.grid(row=4, column=0, columnspan=2, sticky="w", pady=(0, 8))
        for letter in LETTERS:
            tk.Button(letters, text=letter, font=deva_font(11), relief="flat",
                      bg="#EFE7D3", fg=INK, padx=4,
                      command=lambda ch=letter: self._insert(result_entry, ch)
                      ).pack(side="left", padx=(0, 2))

        preview = tk.Frame(dlg, bg="#FFFDF7", padx=10, pady=6)
        preview.grid(row=5, column=0, columnspan=2, sticky="we")
        iast_var = tk.StringVar()
        deva_var = tk.StringVar()
        tk.Label(preview, textvariable=iast_var, bg="#FFFDF7", fg=INK,
                 font=f["font"], anchor="w").pack(fill="x")
        tk.Label(preview, textvariable=deva_var, bg="#FFFDF7", fg=INK,
                 font=deva_font(16), anchor="w").pack(fill="x")

        message_var = tk.StringVar()
        message = tk.Label(dlg, textvariable=message_var, bg=BG, fg=TEAL,
                           font=f["small"], anchor="w", justify="left",
                           wraplength=520)
        message.grid(row=6, column=0, columnspan=2, sticky="we", pady=(6, 8))

        state = {"error": False, "value": None}

        def refresh_preview(*_args):
            seq_text = seq_var.get().strip()
            result_text = result_var.get().strip()
            empty = i18n.t("rules.dialog.empty")
            iast_var.set(i18n.t("rules.dialog.preview_iast",
                                value=_case_adjusted(seq_text, result_text) or empty))
            deva_var.set(i18n.t("rules.dialog.preview_deva",
                                value=render(result_text, final=True) if result_text
                                else empty))
            issues = [_issue_text(i) for i in
                      rule_store.validate(seq_text, result_text, self.doc, entry)]
            state["error"] = any(lv == "error" for lv, _t in issues)
            if issues:
                level = issues[0][0]
                message_var.set("；".join(text for _lv, text in issues)
                                if i18n.language() == "zh"
                                else "; ".join(text for _lv, text in issues))
                message.config(fg=_LEVEL_COLOR.get(level, TEAL))
            else:
                message_var.set(i18n.t("rules.dialog.ok_hint"))
                message.config(fg=TEAL)

        def on_ok():
            refresh_preview()
            if state["error"]:
                messagebox.showerror(i18n.t("rules.dialog.cannot_save"),
                                     message_var.get(), parent=dlg)
                return
            state["value"] = (seq_var.get().strip(), result_var.get().strip())
            dlg.destroy()

        def on_cancel():
            dlg.destroy()

        buttons = tk.Frame(dlg, bg=BG)
        buttons.grid(row=7, column=0, columnspan=2, sticky="e")
        tk.Button(buttons, text=i18n.t("rules.dialog.ok"), command=on_ok, bg=RED,
                  fg="#FFF8EB", relief="flat", font=f["font"], padx=16
                  ).pack(side="left", padx=(0, 8))
        tk.Button(buttons, text=i18n.t("rules.dialog.cancel"), command=on_cancel,
                  bg=TEAL, fg="#FFF8EB", relief="flat", font=f["font"], padx=16
                  ).pack(side="left")

        seq_var.trace_add("write", refresh_preview)
        result_var.trace_add("write", refresh_preview)
        refresh_preview()
        dlg.bind("<Escape>", lambda _e: on_cancel())
        dlg.bind("<Return>", lambda _e: on_ok())
        dlg.update_idletasks()
        dlg.geometry(f"+{self.win.winfo_rootx() + 80}+{self.win.winfo_rooty() + 90}")
        (result_entry if result else seq_entry).focus_force()
        self.win.wait_window(dlg)
        return state["value"]

    @staticmethod
    def _insert(entry, text):
        try:
            entry.insert("insert", text)
            entry.focus_force()
        except Exception:                                  # noqa: BLE001
            pass
