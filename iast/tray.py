# -*- coding: utf-8 -*-
"""系统托盘（pystray）。菜单回调只向线程安全队列投递命令，UI 状态由主线程刷新。"""
from PIL import Image, ImageDraw, ImageFont
from pystray import Icon, Menu, MenuItem

from . import i18n

_RED = (158, 38, 38, 255)      # 中国红
_GRAY = (120, 120, 120, 255)
_CREAM = (255, 248, 235, 255)  # 宣纸色


def _build_icon_image(enabled):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([2, 2, 62, 62], fill=_RED if enabled else _GRAY)
    font = None
    for name in ("msyh.ttc", "simhei.ttf", "simsun.ttc"):
        try:
            font = ImageFont.truetype(f"C:/Windows/Fonts/{name}", 30)
            break
        except Exception:
            continue
    if font is not None:
        d.text((32, 32), "梵", font=font, fill=_CREAM, anchor="mm")
    else:  # 字体缺失时兜底：画一个长音符号 + 下加点
        d.line([16, 24, 48, 24], fill=_CREAM, width=4)
        d.ellipse([26, 36, 38, 48], fill=_CREAM)
    return img


class TrayApp:
    def __init__(self, state_getter, events, hotkey_label, mode_getter=None,
                 auto_getter=None, transcribe_hotkey="",
                 direction_getter=None, style_getter=None,
                 writeback_getter=None, language_getter=None):
        self._state_getter = state_getter
        self._events = events          # queue.Queue，主线程轮询
        self._mode_getter = mode_getter or (lambda: "iast")
        self._auto_getter = auto_getter or (lambda: False)
        self._direction_getter = direction_getter or (lambda: "auto")
        self._style_getter = style_getter or (lambda: "iast")
        self._writeback_getter = writeback_getter or (lambda: "paste")
        self._language_getter = language_getter or (lambda: "auto")
        self.hotkey_label = hotkey_label
        self.transcribe_hotkey = transcribe_hotkey
        self.status_note = ""          # 附加状态提示（如“键盘监听不可用”）
        self.icon = Icon(i18n.name(), _build_icon_image(state_getter()),
                         self._title(), menu=self._build_menu())

    # ---------- 菜单 ----------
    def _radio_group(self, keys, getter, prefix, labeler):
        def make_action(key):
            def action(icon, item):
                self._events.put(f"{prefix}{key}")
            return action

        def make_checked(key):
            def checked(item):
                return getter() == key
            return checked

        items = []
        for key in keys:
            items.append(MenuItem(labeler(key), make_action(key),
                                  checked=make_checked(key), radio=True))
        return Menu(*items)

    def _build_menu(self):
        return Menu(
            MenuItem(i18n.t("tray.toggle", hotkey=self.hotkey_label),
                     self._on_toggle,
                     checked=lambda item: self._state_getter()),
            MenuItem(i18n.t("tray.mode"), self._radio_group(
                ("iast", "devanagari"), self._mode_getter, "mode:",
                i18n.mode_menu_label)),
            MenuItem(i18n.t("tray.auto", hotkey=self.transcribe_hotkey
                            or i18n.t("common.not_set")),
                     self._on_transcribe_toggle,
                     checked=lambda item: self._auto_getter()),
            MenuItem(i18n.t("tray.direction"), self._radio_group(
                ("auto", "to_deva", "to_iast"), self._direction_getter,
                "transcribe:direction:", i18n.direction_label)),
            MenuItem(i18n.t("tray.style"), self._radio_group(
                ("iast", "iso"), self._style_getter, "transcribe:style:",
                i18n.style_label)),
            MenuItem(i18n.t("tray.writeback"), self._radio_group(
                ("paste", "type"), self._writeback_getter,
                "transcribe:writeback:", i18n.writeback_label)),
            MenuItem(i18n.t("tray.language"), self._radio_group(
                ("auto", "zh", "en"), self._language_getter, "language:",
                i18n.language_label)),
            Menu.SEPARATOR,
            MenuItem(i18n.t("tray.settings"), self._on_settings),
            MenuItem(i18n.t("tray.rules_editor"), self._on_rules_editor),
            MenuItem(i18n.t("tray.reload"), self._on_reload),
            Menu.SEPARATOR,
            MenuItem(i18n.t("tray.quit"), self._on_quit),
        )

    def _title(self):
        enabled = self._state_getter()
        return (i18n.t("tray.title", name=i18n.name(),
                       state=i18n.t("state.enabled" if enabled else "state.disabled"),
                       mode=i18n.mode_label(self._mode_getter()),
                       auto=i18n.t("tray.auto_suffix") if self._auto_getter() else "")
                + self.status_note)

    # ---------- 回调 ----------
    def _on_toggle(self, icon, item):
        self._events.put("toggle")

    def _on_transcribe_toggle(self, icon, item):
        self._events.put("transcribe:toggle")

    def _on_settings(self, icon, item):
        self._events.put("settings")

    def _on_rules_editor(self, icon, item):
        self._events.put("rules_editor")

    def _on_reload(self, icon, item):
        self._events.put("reload")

    def _on_quit(self, icon, item):
        self._events.put("quit")

    def refresh(self):
        """状态变化后由主线程调用：刷新图标、标题与菜单勾选。"""
        enabled = self._state_getter()
        self.icon.icon = _build_icon_image(enabled)
        self.icon.title = self._title()
        self.icon.menu = self._build_menu()
        self.icon.update_menu()

    def retitle(self):
        """语言切换后刷新名称（图标与菜单由 refresh 一并重建）。"""
        self.icon.name = i18n.name()
        self.refresh()

    def start(self):
        self.icon.run_detached()

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass
