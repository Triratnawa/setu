# -*- coding: utf-8 -*-
"""Tkinter 设置面板（宣纸底色 + 中国红点缀）。

包含：状态显示与启停、输出模式（IAST / 天城文）切换、规则文件选择/重载、
快捷键录制、选中文本自动转写、界面语言、试打测试框、已知限制、关于。
界面语言切换时由 App 销毁旧窗口并按新语言重建（试打框与规则路径框内容不丢）。
"""
import threading
import tkinter as tk
from tkinter import messagebox
from tkinter import font as tkfont

import keyboard

from . import i18n

BG = "#F7F1E3"    # 宣纸
INK = "#3B3A36"   # 墨色
RED = "#9E2626"   # 中国红
TEAL = "#2E4F4F"  # 青灰
CREAM = "#FFF8EB"

# 预览框要用真正支持天城文的字体，否则 Tk 会逐字符回退，
# र् + 辅音 这类连字/repha 无法成形，看起来就像"没有转写成 repha"。
_DEVA_FONT_CANDIDATES = ("Nirmala UI", "Mangal", "Arial Unicode MS",
                         "Noto Sans Devanagari", "Sanskrit Text")


def deva_font(size=14):
    """返回一个支持天城文排版的字体（找不到时退回默认字体）。"""
    try:
        available = set(tkfont.families())
    except Exception:
        available = set()
    for name in _DEVA_FONT_CANDIDATES:
        if name in available:
            return (name, size)
    return ("Microsoft YaHei UI", size)


class SettingsWindow:
    def __init__(self, master, app, initial=None):
        self.app = app
        self.initial = initial or {}
        self.win = tk.Toplevel(master)
        self.win.withdraw()  # 构建完成前先隐藏，避免半成品窗口可点击
        self._build()
        self._fit()
        self._restore_initial()
        self.refresh_status()
        self.show()

    # ---------- UI ----------
    def _build(self):
        f = i18n.fonts()
        self.font, self.small = f["font"], f["small"]
        wide = i18n.language() == "en"
        wrap = 640 if wide else 540

        self.win.title(i18n.t("settings.title", name=i18n.name()))
        self.win.configure(bg=BG)
        self.win.minsize(660 if wide else 620, 520)

        # 内容高于屏幕时用滚动条，避免英文文案把窗口撑出屏幕后被截断
        self.canvas = tk.Canvas(self.win, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(self.win, orient="vertical",
                                      command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.body = tk.Frame(self.canvas, bg=BG, padx=16, pady=12)
        self._body_id = self.canvas.create_window((0, 0), window=self.body,
                                                 anchor="nw")
        self.body.bind("<Configure>", self._on_body_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._bind_wheel()

        pad = {"padx": 4, "pady": 4, "sticky": "we"}
        row = 0
        tk.Label(self.body, text=i18n.t("settings.heading", name=i18n.name()),
                 bg=BG, fg=RED, font=f["title"]).grid(
            row=row, column=0, columnspan=3, pady=(0, 2))
        row += 1
        tk.Label(self.body, text=i18n.t("app.tagline"), bg=BG, fg=TEAL,
                 font=self.small).grid(row=row, column=0, columnspan=3,
                                       pady=(0, 8))
        row += 1

        self.status_var = tk.StringVar()
        tk.Label(self.body, textvariable=self.status_var, bg=BG, fg=INK,
                 font=self.font, wraplength=wrap, justify="center").grid(
            row=row, column=0, columnspan=3, **pad)
        row += 1

        self.toggle_btn = tk.Button(self.body, command=self._toggle, bg=RED,
                                    fg=CREAM, activebackground=TEAL,
                                    activeforeground=CREAM, relief="flat",
                                    padx=14, font=self.font)
        self.toggle_btn.grid(row=row, column=0, columnspan=3, pady=6)
        row += 1

        # ---- 界面语言 ----
        lang_row = tk.Frame(self.body, bg=BG)
        lang_row.grid(row=row, column=0, columnspan=3, sticky="w", pady=(0, 8))
        tk.Label(lang_row, text=i18n.t("settings.language"), bg=BG, fg=INK,
                 font=self.font).pack(side="left")
        # OptionMenu 的变量与命令都按“显示名”工作，这里再映射回语言代码
        self.lang_var = tk.StringVar(value=self._language_label(i18n.setting()))
        self.lang_box = tk.OptionMenu(
            lang_row, self.lang_var,
            *[label for label, _code in language_choices()],
            command=self._set_language)
        self.lang_box.config(bg="#FFFDF7", fg=INK, font=self.font,
                             relief="flat", highlightthickness=0, width=18,
                             activebackground=BG)
        self.lang_box["menu"].config(font=self.font)
        self.lang_box.pack(side="left", padx=(6, 0))
        row += 1

        tk.Label(self.body, text=i18n.t("settings.rules_file"), bg=BG, fg=INK,
                 font=self.font).grid(row=row, column=0, sticky="e")
        self.rule_var = tk.StringVar()
        tk.Entry(self.body, textvariable=self.rule_var, font=self.font, width=44,
                 state="readonly", readonlybackground="#FFFDF7", fg=INK,
                 relief="flat", highlightthickness=1, highlightbackground=TEAL,
                 justify="left").grid(row=row, column=1, columnspan=2, **pad)
        row += 1

        btn_row = tk.Frame(self.body, bg=BG)
        btn_row.grid(row=row, column=0, columnspan=3, sticky="w", pady=4)
        tk.Button(btn_row, text=i18n.t("settings.reload"), command=self._reload,
                  bg=TEAL, fg=CREAM, relief="flat", font=self.font).pack(
            side="left", padx=(0, 6))
        tk.Button(btn_row, text=i18n.t("settings.rules_edit"),
                  command=self._open_rules_editor, bg=TEAL, fg=CREAM,
                  relief="flat", font=self.font).pack(side="left", padx=(0, 6))
        self.rule_info_var = tk.StringVar()
        tk.Label(btn_row, textvariable=self.rule_info_var, bg=BG, fg=TEAL,
                 font=self.font).pack(side="left", padx=(8, 0))
        row += 1

        tk.Label(self.body, text=i18n.t("settings.rules_note"), bg=BG, fg=TEAL,
                 font=self.small, justify="left", wraplength=wrap).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 2))
        row += 1

        # ---- 输出模式 ----
        mode_box = tk.LabelFrame(self.body, text=i18n.t("settings.group.mode"),
                                 bg=BG, fg=RED, font=self.font, bd=1,
                                 relief="groove", padx=10, pady=6)
        mode_box.grid(row=row, column=0, columnspan=3, sticky="we", pady=(8, 2))
        row += 1

        self.mode_var = tk.StringVar(value=self.app.output_mode())
        tk.Radiobutton(mode_box, text=i18n.t("settings.mode.iast"),
                       variable=self.mode_var, value="iast",
                       command=lambda: self._set_mode("iast"),
                       bg=BG, fg=INK, font=self.font, activebackground=BG,
                       selectcolor="#FFFDF7").grid(row=0, column=0, sticky="w")
        tk.Radiobutton(mode_box, text=i18n.t("settings.mode.deva"),
                       variable=self.mode_var, value="devanagari",
                       command=lambda: self._set_mode("devanagari"),
                       bg=BG, fg=INK, font=self.font, activebackground=BG,
                       selectcolor="#FFFDF7").grid(row=1, column=0, sticky="w")
        tk.Label(mode_box, text=i18n.t("settings.mode.note"), bg=BG, fg=TEAL,
                 font=self.small, justify="left", wraplength=wrap).grid(
            row=2, column=0, sticky="w", pady=(4, 0))

        tk.Label(self.body, text=i18n.t("settings.hotkey_mode"), bg=BG, fg=INK,
                 font=self.font).grid(row=row, column=0, sticky="e")
        self.mode_hotkey_var = tk.StringVar()
        tk.Entry(self.body, textvariable=self.mode_hotkey_var, font=self.font,
                 width=26, state="readonly", readonlybackground="#FFFDF7",
                 fg=INK, relief="flat", justify="center").grid(row=row, column=1,
                                                               **pad)
        self.mode_record_btn = tk.Button(
            self.body, text=i18n.t("settings.record"),
            command=lambda: self._record("mode"), bg=TEAL, fg=CREAM,
            relief="flat", font=self.font)
        self.mode_record_btn.grid(row=row, column=2, pady=4)
        row += 1

        tk.Label(self.body, text=i18n.t("settings.hotkey_toggle"), bg=BG, fg=INK,
                 font=self.font).grid(row=row, column=0, sticky="e")
        self.hotkey_var = tk.StringVar()
        tk.Entry(self.body, textvariable=self.hotkey_var, font=self.font,
                 width=26, state="readonly", readonlybackground="#FFFDF7",
                 fg=INK, relief="flat", justify="center").grid(row=row, column=1,
                                                               **pad)
        self.record_btn = tk.Button(self.body, text=i18n.t("settings.record"),
                                    command=lambda: self._record("toggle"),
                                    bg=TEAL, fg=CREAM, relief="flat",
                                    font=self.font)
        self.record_btn.grid(row=row, column=2, pady=4)
        row += 1

        # ---- 选中文本自动转写 ----
        tr_box = tk.LabelFrame(self.body,
                               text=i18n.t("settings.group.transcribe"), bg=BG,
                               fg=RED, font=self.font, bd=1, relief="groove",
                               padx=10, pady=6)
        tr_box.grid(row=row, column=0, columnspan=3, sticky="we", pady=(8, 2))
        row += 1

        self.auto_tr_var = tk.BooleanVar(value=self.app.auto_transcribe())
        tk.Checkbutton(
            tr_box, text=i18n.t("settings.transcribe.enable"),
            variable=self.auto_tr_var, command=self._toggle_auto_tr,
            bg=BG, fg=INK, font=self.font, activebackground=BG,
            selectcolor="#FFFDF7").grid(row=0, column=0, columnspan=3,
                                        sticky="w")

        tk.Label(tr_box, text=i18n.t("settings.transcribe.hotkey"), bg=BG,
                 fg=INK, font=self.font).grid(row=1, column=0, sticky="e",
                                              pady=(4, 0))
        self.tr_hotkey_var = tk.StringVar()
        tk.Entry(tr_box, textvariable=self.tr_hotkey_var, font=self.font,
                 width=22, state="readonly", readonlybackground="#FFFDF7",
                 fg=INK, relief="flat", justify="center").grid(
            row=1, column=1, sticky="w", pady=(4, 0))
        self.tr_record_btn = tk.Button(
            tr_box, text=i18n.t("settings.record"),
            command=lambda: self._record("transcribe"), bg=TEAL, fg=CREAM,
            relief="flat", font=self.font)
        self.tr_record_btn.grid(row=1, column=2, pady=(4, 0))

        dir_row = tk.Frame(tr_box, bg=BG)
        dir_row.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))
        tk.Label(dir_row, text=i18n.t("settings.transcribe.direction"), bg=BG,
                 fg=INK, font=self.font).pack(side="left")
        self.tr_dir_var = tk.StringVar(value=self.app.transcribe_direction())
        for key in ("auto", "to_deva", "to_iast"):
            tk.Radiobutton(dir_row, text=i18n.direction_label(key),
                           variable=self.tr_dir_var, value=key,
                           command=lambda k=key: self._set_tr_dir(k),
                           bg=BG, fg=INK, font=self.font, activebackground=BG,
                           selectcolor="#FFFDF7").pack(side="left", padx=(0, 6))

        style_row = tk.Frame(tr_box, bg=BG)
        style_row.grid(row=3, column=0, columnspan=3, sticky="w", pady=(2, 0))
        tk.Label(style_row, text=i18n.t("settings.transcribe.style"), bg=BG,
                 fg=INK, font=self.font).pack(side="left")
        self.tr_style_var = tk.StringVar(value=self.app.transcribe_style())
        for key in ("iast", "iso"):
            tk.Radiobutton(style_row, text=i18n.style_label(key),
                           variable=self.tr_style_var, value=key,
                           command=lambda k=key: self._set_tr_style(k),
                           bg=BG, fg=INK, font=self.font, activebackground=BG,
                           selectcolor="#FFFDF7").pack(side="left", padx=(0, 6))

        tk.Label(tr_box, text=i18n.t("settings.transcribe.note"), bg=BG,
                 fg=TEAL, font=self.small, justify="left", wraplength=wrap).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(4, 0))
        row += 1

        tk.Label(self.body, text=i18n.t("settings.test_label"), bg=BG, fg=INK,
                 font=self.font, justify="left", wraplength=wrap).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(10, 2))
        row += 1
        self.test_box = tk.Text(self.body, height=4, font=i18n.latin_font(14),
                                bg="#FFFDF7", fg=INK, relief="flat",
                                highlightthickness=1, highlightbackground=TEAL)
        self.test_box.grid(row=row, column=0, columnspan=3, sticky="we")
        row += 1

        tk.Label(self.body, text=i18n.t("settings.limits"), bg=BG, fg=TEAL,
                 font=self.small, justify="left", wraplength=wrap).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(12, 0))
        row += 1

        # 钩子自检警告（监听不可用时显示）
        self.warn_label = tk.Label(
            self.body, bg=BG, fg=RED, font=f["bold"], justify="left",
            wraplength=wrap, text=i18n.t("settings.warn.hook"))
        self.warn_label.grid(row=row, column=0, columnspan=3, sticky="w",
                             pady=(8, 0))
        if getattr(self.app, "hook_alive", True):
            self.warn_label.grid_remove()
        row += 1

        # 热键拦截开关
        self.suppress_var = tk.BooleanVar(
            value=bool(self.app.cfg.get("hotkey_suppress", True)))
        tk.Checkbutton(self.body, text=i18n.t("settings.suppress"),
                       variable=self.suppress_var, command=self._suppress_toggle,
                       bg=BG, fg=INK, font=self.font, activebackground=BG
                       ).grid(row=row, column=0, columnspan=3, sticky="w",
                              pady=(8, 0))
        row += 1

        # IME 感知开关
        self.ime_var = tk.BooleanVar(
            value=bool(self.app.cfg.get("ime_auto_pause", False)))
        tk.Checkbutton(self.body, text=i18n.t("settings.ime"),
                       variable=self.ime_var, command=self._ime_toggle,
                       bg=BG, fg=INK, font=self.font, activebackground=BG
                       ).grid(row=row, column=0, columnspan=2, sticky="w",
                              pady=(8, 0))
        self.ime_state_var = tk.StringVar()
        tk.Label(self.body, textvariable=self.ime_state_var, bg=BG, fg=TEAL,
                 font=self.font).grid(row=row, column=2, sticky="e",
                                      pady=(8, 0))
        row += 1

        # 关于
        self.about_var = tk.StringVar()
        tk.Label(self.body, textvariable=self.about_var, bg=BG, fg=TEAL,
                 font=self.small).grid(row=row, column=0, columnspan=3,
                                       sticky="w", pady=(10, 0))

        self.body.columnconfigure(1, weight=1)

    def _fit(self):
        """按内容与屏幕尺寸定窗口大小（内容高出屏幕时由滚动条兜底）。"""
        try:
            self.win.update_idletasks()
            sw = self.win.winfo_screenwidth()
            sh = self.win.winfo_screenheight()
            w = min(max(self.body.winfo_reqwidth(), 660 if
                        i18n.language() == "en" else 640), sw - 80)
            h = min(max(self.body.winfo_reqheight(), 560), sh - 120)
            self.win.geometry(f"{w}x{h}")
        except Exception:                                  # noqa: BLE001
            pass

    # ---------- 滚动 ----------
    def _on_body_configure(self, _event=None):
        try:
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        except Exception:                                  # noqa: BLE001
            pass

    def _on_canvas_configure(self, event):
        try:
            self.canvas.itemconfigure(self._body_id, width=event.width)
        except Exception:                                  # noqa: BLE001
            pass

    def _bind_wheel(self):
        def on_wheel(event):
            try:
                if self.canvas.yview() != (0.0, 1.0):
                    self.canvas.yview_scroll(int(-event.delta / 120), "units")
            except Exception:                              # noqa: BLE001
                pass

        for widget in (self.win, self.canvas, self.body):
            widget.bind("<MouseWheel>", on_wheel)

    def _restore_initial(self):
        """语言切换重建后回填用户输入，避免内容丢失。"""
        rule = self.initial.get("rule_file")
        if rule:
            self.rule_var.set(rule)
        text = self.initial.get("test_text")
        if text:
            self.test_box.insert("1.0", text)

    def text_state(self):
        """供 App 在重建前取出需要保留的内容。"""
        return {"rule_file": self.rule_var.get(),
                "test_text": self.test_box.get("1.0", "end-1c")}

    # ---------- 状态 ----------
    def refresh_status(self, note=""):
        cfg = self.app.cfg
        tip = i18n.t(
            "settings.status",
            state=i18n.t("state.enabled" if self.app.enabled() else "state.disabled"),
            mode=self.app.mode_label(),
            auto=i18n.t("state.on" if self.app.auto_transcribe() else "state.off"),
            hotkey=cfg["hotkey"])
        if note:
            tip += "    " + note
        self.status_var.set(tip)
        self.toggle_btn.config(
            text=i18n.t("settings.btn.disable" if self.app.enabled()
                        else "settings.btn.enable"))
        self.hotkey_var.set(cfg["hotkey"])
        self.mode_hotkey_var.set(cfg.get("mode_hotkey") or i18n.t("common.not_set"))
        self.tr_hotkey_var.set(cfg.get("transcribe_hotkey")
                               or i18n.t("common.not_set"))
        self.auto_tr_var.set(self.app.auto_transcribe())
        self.tr_dir_var.set(self.app.transcribe_direction())
        self.tr_style_var.set(self.app.transcribe_style())
        self.rule_var.set(cfg["rule_file"])
        self.rule_info_var.set(i18n.t("settings.rules_count",
                                      n=self.app.rule_count()))
        self.mode_var.set(self.app.output_mode())
        self.suppress_var.set(bool(cfg.get("hotkey_suppress", True)))
        self.ime_var.set(bool(cfg.get("ime_auto_pause", False)))
        self.ime_state_var.set(self.app.ime_state_text())
        self._apply_test_font()
        self.about_var.set(i18n.t("app.about", name=i18n.name(),
                                  version=i18n.t("app.version"),
                                  n=self.app.rule_count()))
        self.lang_var.set(self._language_label(i18n.setting()))
        if getattr(self.app, "hook_alive", True):
            self.warn_label.grid_remove()
        else:
            self.warn_label.grid()

    def _apply_test_font(self):
        """试打框字体随输出模式：罗马字用拉丁字体，天城文用天城文字体。"""
        try:
            font = (deva_font(14) if self.app.output_mode() == "devanagari"
                    else i18n.latin_font(14))
            self.test_box.config(font=font)
        except Exception:                                  # noqa: BLE001
            pass

    def show(self):
        self.refresh_status()
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def _hide(self):
        self.win.withdraw()

    def destroy(self):
        try:
            self.win.destroy()
        except Exception:
            pass

    # ---------- 行为 ----------
    def _toggle(self):
        self.app.toggle_enabled()
        self.refresh_status()

    def _set_mode(self, mode):
        self.app.set_output_mode(mode)
        self.refresh_status()

    def _ime_toggle(self):
        self.app.set_ime_pause(self.ime_var.get())
        self.refresh_status()

    def _suppress_toggle(self):
        self.app.set_hotkey_suppress(self.suppress_var.get())
        self.refresh_status()

    def _toggle_auto_tr(self):
        self.app.set_auto_transcribe(self.auto_tr_var.get())
        self.refresh_status()

    def _set_tr_dir(self, direction):
        self.app.set_transcribe_direction(direction)
        self.refresh_status()

    def _set_tr_style(self, style):
        self.app.set_transcribe_style(style)
        self.refresh_status()

    @staticmethod
    def _language_label(code):
        """语言代码 → 当前语言下的下拉显示名。"""
        for label, value in language_choices():
            if value == code:
                return label
        return language_choices()[0][0]

    def _set_language(self, label):
        """下拉框回调收到的是显示名，这里换回语言代码再交给 App。"""
        code = None
        for text, value in language_choices():
            if text == label:
                code = value
                break
        if code is None:
            return
        # 延后到当前回调返回之后再重建窗口，避免销毁正在执行回调的控件
        self.win.after_idle(lambda: self.app.set_language(code))

    def _open_rules_editor(self):
        try:
            self.app.open_rules_editor()
        except Exception as e:                             # noqa: BLE001
            messagebox.showerror(i18n.t("settings.dialog.open_failed"),
                                 i18n.t("settings.dialog.open_body", error=e),
                                 parent=self.win)

    def _reload(self):
        try:
            self.app.reload_rules()
        except Exception as e:                             # noqa: BLE001
            messagebox.showerror(i18n.t("settings.dialog.load_failed"),
                                 i18n.t("settings.dialog.load_body", error=e),
                                 parent=self.win)
            return
        self.refresh_status()

    def _record(self, target="toggle"):
        btn = self._record_button(target)
        btn.config(state="disabled", text=i18n.t("settings.recording"))

        def worker():
            try:
                hk = keyboard.read_hotkey(suspend=True)
            except Exception:                              # noqa: BLE001
                hk = None
            self.win.after(0, lambda: self._record_done(target, hk))

        threading.Thread(target=worker, daemon=True).start()

    def _record_button(self, target):
        if target == "mode":
            return self.mode_record_btn
        if target == "transcribe":
            return self.tr_record_btn
        return self.record_btn

    def _record_done(self, target, hk):
        self._record_button(target).config(state="normal",
                                           text=i18n.t("settings.record"))
        if not hk:
            self.refresh_status(i18n.t("settings.note.record_cancelled"))
            return
        try:
            if target == "mode":
                self.app.apply_mode_hotkey(hk)
            elif target == "transcribe":
                self.app.apply_transcribe_hotkey(hk)
            else:
                self.app.apply_hotkey(hk)
        except Exception as e:                             # noqa: BLE001
            messagebox.showerror(i18n.t("settings.dialog.record_failed"), str(e),
                                 parent=self.win)
        self.refresh_status()


def language_choices():
    """下拉框的 (显示名, 语言代码) 列表，显示名随当前语言变化。"""
    return [(i18n.language_label(code), code) for code in ("auto", "zh", "en")]
