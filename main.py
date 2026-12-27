# -*- coding: utf-8 -*-
"""IAST 实时转写输入助手 — Windows 专用入口。

线程模型：
- 主线程：Tkinter（隐藏 root + after 轮询），按需弹设置窗、处理托盘/热键命令
- keyboard 库监听线程：全局钩子回调（缓冲匹配、IME 快查、注入）
- pystray 托盘线程（run_detached）
"""
import ctypes
import os
import queue
import shutil
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

import keyboard

from iast import (config, debuglog, hotkey, i18n, inject_guard, inserter,
                  rule_store, win_ime)

InjectGuard = inject_guard.InjectGuard
from iast.converter import Converter
from iast.deva_converter import DevaConverter
from iast.mouse_watch import MouseWatcher
from iast.rule_engine import RuleEngine
from iast.transcribe import Transcriber
from iast.tray import TrayApp

user32 = ctypes.windll.user32
user32.GetKeyState.argtypes = [wintypes.INT]
user32.GetKeyState.restype = wintypes.SHORT
user32.GetAsyncKeyState.argtypes = [wintypes.INT]
user32.GetAsyncKeyState.restype = wintypes.SHORT
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND,
                                            ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
_SELF_PID = os.getpid()

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_mutex_handle = None
_legacy_mutex_handle = None
MUTEX_NAME = "Setu_SingleInstance"
LEGACY_MUTEX_NAME = "IAST_Assistant_SingleInstance"


def _acquire_single_instance():
    """单实例保护：多开会叠加全局钩子导致同一按键被双重转换。

    同时占用新名 ``Setu_SingleInstance`` 与旧名 ``IAST_Assistant_SingleInstance``，
    这样升级过程中新旧版本不会同时运行（两个句柄都留到进程退出）。
    返回 False 表示已有实例在运行。
    """
    global _mutex_handle, _legacy_mutex_handle
    _kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    _kernel32.CreateMutexW.restype = wintypes.HANDLE
    _legacy_mutex_handle = _kernel32.CreateMutexW(None, False, LEGACY_MUTEX_NAME)
    legacy_ok = ctypes.get_last_error() != 183        # True：本进程新建成功
    _mutex_handle = _kernel32.CreateMutexW(None, False, MUTEX_NAME)
    ok = ctypes.get_last_error() != 183
    return ok and legacy_ok

VK_SHIFT = 0x10
VK_CAPITAL = 0x14

# US 布局的 Shift 映射：把 keyboard 库报告的“键名”还原为用户真正键入的字符
_SHIFT_MAP = {
    "`": "~", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%",
    "6": "^", "7": "&", "8": "*", "9": "(", "0": ")",
    "-": "_", "=": "+", "[": "{", "]": "}", "\\": "|",
    ";": ":", "'": '"', ",": "<", ".": ">", "/": "?",
}

# 修饰键（用于组合键识别）。keyboard 库在不同版本/布局下会给出两种词序
# （``ctrl left`` 与 ``left ctrl``），两种都收，避免修饰键被当成普通按键。
_MOD_TRACK = {
    "ctrl", "ctrl left", "ctrl right", "left ctrl", "right ctrl",
    "alt", "alt left", "alt right", "left alt", "right alt", "alt gr",
    "shift", "shift left", "shift right", "left shift", "right shift",
    "windows", "windows left", "windows right", "left windows", "right windows",
    "cmd", "cmd left", "cmd right", "left cmd", "right cmd",
}
# 这些修饰键按下时不参与转换（AltGr 除外，它用于输入特殊字符）
_COMMAND_MODS = {
    "ctrl", "ctrl left", "ctrl right", "left ctrl", "right ctrl",
    "alt", "alt left", "alt right", "left alt", "right alt",
    "windows", "windows left", "windows right", "left windows", "right windows",
    "cmd", "cmd left", "cmd right", "left cmd", "right cmd",
}
# 修饰键名 → 虚拟键码（用于和系统实时状态核对）
_MOD_VK = {
    "ctrl": 0x11, "ctrl left": 0x11, "ctrl right": 0x11,
    "left ctrl": 0x11, "right ctrl": 0x11,
    "alt": 0x12, "alt left": 0x12, "alt right": 0x12,
    "left alt": 0x12, "right alt": 0x12, "alt gr": 0xA5,
    "shift": 0x10, "shift left": 0x10, "shift right": 0x10,
    "left shift": 0x10, "right shift": 0x10,
    "windows": 0x5B, "windows left": 0x5B, "windows right": 0x5C,
    "left windows": 0x5B, "right windows": 0x5C,
    "cmd": 0x5B, "cmd left": 0x5B, "cmd right": 0x5C,
    "left cmd": 0x5B, "right cmd": 0x5C,
}


def _vk_down(vk):
    return bool(vk and (user32.GetAsyncKeyState(vk) & 0x8000))

OUTPUT_MODES = config.OUTPUT_MODES


class App:
    def __init__(self):
        self.cfg = config.load()
        self.cfg["enabled"] = True  # 每次启动默认开启转换（不沿用上次退出时的状态）
        config.save(self.cfg)
        debuglog.setup(self.cfg.get("debug", True))
        i18n.load_from_config(self.cfg)
        self.events = queue.Queue()
        self.guard = InjectGuard()
        self.engine = self._initial_engine()
        self.converters = self._build_converters(self.engine)
        self._lock = threading.Lock()
        self._fg_hwnd = None
        self._mods = set()      # 自行跟踪的修饰键状态（见 _track_modifier）
        self._hotkey_sig = None
        self._hotkey_cache = []
        self._last_hotkey_time = 0.0
        self.settings = None
        self.rules_editor = None
        self.tray = None
        self.transcriber = Transcriber(self)
        self.watcher = MouseWatcher(self.transcriber.trigger)
        self.hook_alive = True
        self.root = tk.Tk()
        self.root.withdraw()

    # ---------- 启动自检 ----------
    def _probe_hook(self):
        """验证全局钩子真正生效：注入一个无副作用的 F15 键并等待钩子回波。

        部分运行环境（安全软件/受限沙箱）会拒绝安装低级键盘钩子，
        此时 keyboard 库不报错但收不到任何按键——必须显式探测出来。
        """
        got = {"hit": False}

        def probe(event):
            if event.event_type == "down":
                got["hit"] = True

        keyboard.hook(probe)
        try:
            seq = (inserter.INPUT * 2)(
                inserter._kb(vk=0x7E),                      # VK_F15，无任何默认行为
                inserter._kb(vk=0x7E, flags=inserter.KEYEVENTF_KEYUP),
            )
            user32.SendInput(2, seq, ctypes.sizeof(inserter.INPUT))
            deadline = time.time() + 1.0
            while not got["hit"] and time.time() < deadline:
                time.sleep(0.05)
        except Exception as e:
            debuglog.log("自检异常", repr(e))  # i18n: keep
        finally:
            try:
                keyboard.unhook(probe)
            except Exception:
                pass
        return got["hit"]

    # ---------- 规则 ----------
    @staticmethod
    def _build_converters(engine):
        """两套输出模式各自的状态机（共用同一规则引擎）。"""
        return {"iast": Converter(engine), "devanagari": DevaConverter(engine)}

    def _initial_engine(self):
        """载入规则（``rules.json``）；首次启动时把旧的 ``rules.txt`` 导入并留档。

        规则完全由图形界面维护，程序此后不再读取任何 txt 规则文件。
        启动阶段绝不因一个失效的路径就整体崩溃：先做一次性迁移，再依次尝试
        配置路径 → 程序目录 rules.json，全都失败才抛出明确的错误。
        """
        project = Path(__file__).resolve().parent
        target = project / "rules.json"
        configured = (self.cfg.get("rule_file") or "").strip()

        # 1) 一次性迁移：没有 rules.json 时，从旧的 rules.txt 导入（并改名留档），
        #    或从出厂基线 rules.default.json 复制一份。
        if not target.exists():
            legacy_txt = project / "rules.txt"
            try:
                if legacy_txt.exists():
                    n, legacy = rule_store.migrate_txt_to_json(legacy_txt, target)
                    debuglog.log("旧规则已导入 rules.json:", n, legacy)  # i18n: keep
                    print(i18n.both("console.rules_migrated", n=n,
                                    legacy=legacy.name if legacy else legacy_txt.name))
                elif rule_store.default_path(target).exists():
                    shutil.copy2(rule_store.default_path(target), target)
                    debuglog.log("已从出厂基线建立规则文件:", target)  # i18n: keep
                else:
                    draft = rule_store.Document(target)
                    rule_store.atomic_write(target, draft.serialize())
            except Exception as exc:                       # noqa: BLE001
                debuglog.log("建立规则文件失败:", repr(exc))  # i18n: keep

        # 2) 载入：配置里若还是旧的 .txt 路径则忽略，统一用 rules.json
        candidates = []
        if configured and configured.lower().endswith(".json"):
            candidates.append(configured)
        if str(target) not in candidates:
            candidates.append(str(target))
        last_error = None
        for path in candidates:
            try:
                engine = RuleEngine.from_file(path)
            except Exception as exc:                       # noqa: BLE001
                last_error = (path, exc)
                debuglog.log("规则加载失败:", path, repr(exc))  # i18n: keep
                continue
            if path != configured:
                self.cfg["rule_file"] = path
                config.save(self.cfg)
                debuglog.log("规则文件已切换到:", path)  # i18n: keep
                legacy = configured.lower().endswith((".txt", ".legacy"))
                if not legacy:      # 旧的 txt 配置属正常迁移，不必警告
                    print(i18n.both("console.rules_fallback",
                                    path=configured or i18n.t("common.not_set"),
                                    fallback=path))
            return engine
        path, exc = last_error if last_error else (
            "", RuntimeError(i18n.t("console.no_rules_file")))
        raise RuntimeError(i18n.t("console.rules_load_failed", path=path, error=exc))

    def reload_rules(self, path=None):
        path = path or self.cfg["rule_file"]
        engine = RuleEngine.from_file(path)  # 解析失败时向上抛异常
        self.engine = engine
        with self._lock:
            self.converters = self._build_converters(engine)
        self.cfg["rule_file"] = path
        config.save(self.cfg)
        return len(engine)

    def rule_count(self):
        return len(self.engine)

    # ---------- 输出模式 ----------
    def output_mode(self):
        mode = self.cfg.get("output_mode", "iast")
        return mode if mode in OUTPUT_MODES else "iast"

    def mode_label(self):
        return i18n.mode_label(self.output_mode())

    def set_output_mode(self, mode):
        if mode not in OUTPUT_MODES or mode == self.output_mode():
            return
        self.cfg["output_mode"] = mode
        config.save(self.cfg)
        with self._lock:
            for conv in self.converters.values():
                conv.reset()
        debuglog.log("输出模式切换:", mode)  # i18n: keep
        self._update_status()

    def toggle_output_mode(self):
        self.set_output_mode(
            "devanagari" if self.output_mode() == "iast" else "iast")

    @property
    def converter(self):
        """当前输出模式使用的状态机。"""
        return self.converters[self.output_mode()]

    # ---------- 选中文本自动转写 ----------
    def auto_transcribe(self):
        return bool(self.cfg.get("auto_transcribe", False))

    def transcribe_direction(self):
        direction = str(self.cfg.get("transcribe_direction", "auto"))
        return direction if direction in config.TRANSCRIBE_DIRECTIONS else "auto"

    def transcribe_style(self):
        style = str(self.cfg.get("transcribe_style", "iast"))
        return style if style in config.TRANSCRIBE_STYLES else "iast"

    def transcribe_writeback(self):
        how = str(self.cfg.get("transcribe_writeback", "paste"))
        return how if how in config.TRANSCRIBE_WRITEBACKS else "paste"

    def set_transcribe_writeback(self, how):
        if how not in config.TRANSCRIBE_WRITEBACKS:
            return
        self.cfg["transcribe_writeback"] = how
        config.save(self.cfg)
        debuglog.log("自动转写写回方式:", how)  # i18n: keep
        self._update_status()

    def set_auto_transcribe(self, value):
        """开/关“选中文本自动转写”；开关会立即启停鼠标轮询线程。"""
        value = bool(value)
        if value == self.auto_transcribe():
            return
        self.cfg["auto_transcribe"] = value
        config.save(self.cfg)
        self.sync_auto_transcribe()
        debuglog.log("自动转写:", "开启" if value else "关闭")  # i18n: keep
        self._update_status()

    def toggle_auto_transcribe(self):
        self.set_auto_transcribe(not self.auto_transcribe())

    def set_transcribe_direction(self, direction):
        if direction not in config.TRANSCRIBE_DIRECTIONS:
            return
        self.cfg["transcribe_direction"] = direction
        config.save(self.cfg)
        debuglog.log("自动转写方向:", direction)  # i18n: keep
        self._update_status()

    def set_transcribe_style(self, style):
        if style not in config.TRANSCRIBE_STYLES:
            return
        self.cfg["transcribe_style"] = style
        config.save(self.cfg)
        debuglog.log("自动转写罗马字风格:", style)  # i18n: keep
        self._update_status()

    def sync_auto_transcribe(self):
        """按配置启停轮询线程（关闭时不残留任何线程）。"""
        if self.auto_transcribe():
            if self.watcher.start():
                debuglog.log("自动转写: 轮询线程已启动")  # i18n: keep
        elif self.watcher.running:
            self.watcher.stop()
            debuglog.log("自动转写: 轮询线程已退出")  # i18n: keep

    def transcribe_hotkey_label(self):
        return self.cfg.get("transcribe_hotkey") or i18n.t("common.not_set")

    # ---------- 开关 ----------
    def enabled(self):
        return bool(self.cfg["enabled"])

    def toggle_enabled(self):
        self.cfg["enabled"] = not self.enabled()
        config.save(self.cfg)
        if not self.enabled():
            self._reset_converters()
        debuglog.log("开关切换:", "启用" if self.enabled() else "停用")  # i18n: keep
        self._update_status()

    def _reset_converters(self):
        with self._lock:
            for conv in self.converters.values():
                conv.reset()

    def set_ime_pause(self, value):
        self.cfg["ime_auto_pause"] = bool(value)
        config.save(self.cfg)

    def ime_state_text(self):
        if not self.cfg.get("ime_auto_pause", False):
            return i18n.t("settings.ime.off")
        return {True: i18n.t("settings.ime.zh"),
                False: i18n.t("settings.ime.en"),
                None: i18n.t("settings.ime.unknown")}.get(
                    win_ime.is_chinese_mode(), i18n.t("settings.ime.unknown"))

    def _update_status(self):
        if self.tray:
            self.tray.refresh()
        if self.settings:
            self.settings.refresh_status()

    # ---------- 快捷键 ----------
    # 不使用 keyboard.add_hotkey：其 suppress=True 会扣住 Ctrl/Alt，
    # 导致 Ctrl+Click、Ctrl+Alt 组合失效。改为自行匹配 + 只拦热键主键。
    def _hotkey_defs(self):
        sig = (self.cfg.get("hotkey"), self.cfg.get("mode_hotkey"),
               self.cfg.get("transcribe_hotkey"))
        if sig != self._hotkey_sig:
            defs = []
            seen = set()
            for spec, command in ((sig[0], "toggle"),
                                  (sig[1], "mode:toggle"),
                                  (sig[2], "transcribe:toggle")):
                parsed = hotkey.parse(spec)
                if not parsed:
                    continue
                if parsed in seen:
                    debuglog.log("热键冲突（已忽略）:", command, spec)  # i18n: keep
                    continue
                seen.add(parsed)
                defs.append((parsed[0], parsed[1], command))
            self._hotkey_cache = defs
            self._hotkey_sig = sig
        return self._hotkey_cache

    def _current_mods(self):
        cur = set()
        for name in self._mods:
            if name.startswith("ctrl"):
                cur.add("ctrl")
            elif name == "alt gr":
                cur.add("alt gr")
            elif name.startswith("alt"):
                cur.add("alt")
            elif name.startswith("shift"):
                cur.add("shift")
            elif name.startswith("windows") or name.startswith("cmd"):
                cur.add("windows")
        return cur

    def _match_hotkey(self, name):
        cur = self._current_mods()
        for mods, main_key, command in self._hotkey_defs():
            if main_key == name and mods <= cur:
                return command
        return None

    def _hotkey_blocker(self, event):
        """只拦下“热键主键”这一个按键；修饰键照常送给前台软件。

        这样本软件的热键不会触发别的软件的快捷键，同时 Ctrl+Click、
        Ctrl+滚轮、Ctrl+Alt 组合等日常操作不受影响。
        """
        try:
            if self._track_modifier(event):
                return True
            if event.event_type != "down":
                return True
            name = event.name
            if not name:
                return True
            command = self._match_hotkey(name)
            if command is None:
                return True
            # 按住不放会重复触发：0.4 秒内只算一次
            now = time.monotonic()
            if now - self._last_hotkey_time < 0.4:
                return not self.cfg.get("hotkey_suppress", True)
            self._last_hotkey_time = now
            debuglog.log("热键触发:", command)  # i18n: keep
            self.events.put(command)
            return not self.cfg.get("hotkey_suppress", True)
        except Exception:
            return True

    def apply_hotkey(self, hk):
        parsed = hotkey.parse(hk)
        if parsed is None:
            raise ValueError(i18n.t("msg.hotkey.invalid", hotkey=hk))
        if not parsed[0]:
            raise ValueError(i18n.t("msg.hotkey.modifier", hotkey=hk))
        debuglog.log("快捷键(启停):", hk)  # i18n: keep
        self.cfg["hotkey"] = hk
        config.save(self.cfg)
        if self.tray:
            self.tray.hotkey_label = hk
            self.tray.refresh()

    def apply_mode_hotkey(self, hk):
        """设置“切换输出模式”快捷键；空值或与启停快捷键相同时跳过。"""
        if not hk or hk == self.cfg.get("hotkey"):
            return None
        parsed = hotkey.parse(hk)
        if parsed is None:
            raise ValueError(i18n.t("msg.hotkey.invalid", hotkey=hk))
        if not parsed[0]:
            raise ValueError(i18n.t("msg.hotkey.modifier", hotkey=hk))
        debuglog.log("快捷键(模式):", hk)  # i18n: keep
        self.cfg["mode_hotkey"] = hk
        config.save(self.cfg)
        return hk

    def set_hotkey_suppress(self, value):
        """切换“热键命中时拦截按键”（立即生效，无需重注册）。"""
        self.cfg["hotkey_suppress"] = bool(value)
        config.save(self.cfg)
        debuglog.log("热键拦截:", self.cfg["hotkey_suppress"])  # i18n: keep
        self._update_status()

    def apply_transcribe_hotkey(self, hk):
        """设置“选中文本自动转写”快捷键；空值或与已有热键重复时抛错。"""
        parsed = hotkey.parse(hk)
        if parsed is None:
            raise ValueError(i18n.t("msg.hotkey.invalid", hotkey=hk))
        if not parsed[0]:
            raise ValueError(i18n.t("msg.hotkey.modifier", hotkey=hk))
        for key, label in (("hotkey", i18n.t("hotkey.label.toggle")),
                          ("mode_hotkey", i18n.t("hotkey.label.mode"))):
            if hk and hk == self.cfg.get(key):
                raise ValueError(i18n.t("msg.hotkey.duplicate", label=label, hotkey=hk))
        debuglog.log("快捷键(自动转写):", hk)  # i18n: keep
        self.cfg["transcribe_hotkey"] = hk
        config.save(self.cfg)
        return hk

    # ---------- 键盘钩子 ----------
    def _track_modifier(self, event):
        """自行维护修饰键按下集合。

        keyboard 库在独立线程里按队列派发事件，回调执行时实时查询
        GetKeyState / is_pressed 可能已经被后续事件改写；而事件流本身有序，
        所以自己记账最可靠。
        """
        name = event.name
        if name not in _MOD_TRACK:
            return False
        if event.event_type == "up":
            self._mods.discard(name)
        else:
            self._mods.add(name)
        return True

    def _command_modifier_down(self):
        if not (self._mods & _COMMAND_MODS):
            return False
        # 安全网：抑制模式会“重放”被拦下的修饰键，事件流偶有错位；
        # 用系统实时状态核对一次，避免集合卡住后吞掉所有按键。
        physical = {name for name in self._mods if _vk_down(_MOD_VK.get(name))}
        if not physical:
            self._mods = set()
            return False
        self._mods = physical
        return bool(self._mods & _COMMAND_MODS)

    def _on_key(self, event):
        try:
            if self._track_modifier(event):
                return
            if event.event_type != "down":
                return
            if self.guard.take(event.name):
                debuglog.log("吞回波:", event.name)  # i18n: keep
                return
            if not self.enabled():
                return
            if self._command_modifier_down():
                # 组合键（含本软件的启停/切换模式热键）不参与转换：
                # 否则热键里的字母会被当成 IAST 输入而写进目标窗口
                debuglog.log("组合键跳过:", event.name)  # i18n: keep
                self._reset_converters()
                return
            key = self._normalize(event)
            if key is None:
                return
            conv = self.converter
            with self._lock:
                action = conv.feed(key)
            # 日志参数先算好、等注入完成后再落盘：文件写入在钩子回调里会拖延注入，
            # 用户打字很快时更容易让下一个真实按键抢在注入事件之前。
            key_log = ("键:", key, "| 模式:", self.output_mode(),  # i18n: keep
                       "| 缓冲:", repr(conv.buffer), "| 动作:", action)  # i18n: keep
            if action is None:
                debuglog.log(*key_log)  # i18n: keep
                return
            if self.cfg.get("ime_auto_pause", False):
                ime = win_ime.is_chinese_mode()
            else:
                ime = False
            if ime is True:
                with self._lock:
                    conv.reset()
                debuglog.log(*key_log)  # i18n: keep
                debuglog.log("IME 中文模式，跳过转换:", action)  # i18n: keep
                return
            if self._own_window_active():
                # 目标是我们自己的窗口（设置面板 / 规则编辑器）：直接写入控件，
                # 不做按键注入。Tk 会丢弃 U+00A0–U+00F9 范围内的注入字符
                # （例如 ñ），在试打测试区里表现为“打不出来”。
                debuglog.log(*key_log)  # i18n: keep
                self.events.put(("self_insert", action.delete_n, action.text))
                return
            # 实验证实：VK_PACKET（Unicode 注入）的回波不会进入键盘钩子，
            # 因此只按回删次数吞回波（按“backspace”这个键名记账，不会误吞真实按键）。
            self.guard.arm({"backspace": action.delete_n})
            downs_sent, sent_ok = inserter.replace(action.delete_n, action.text)
            debuglog.log(*key_log)  # i18n: keep
            debuglog.log("注入:", action, "| 预期回波:", action.delete_n,  # i18n: keep
                         "| 注入按下:", downs_sent, "| SendInput成功:", sent_ok)  # i18n: keep
        except Exception as e:
            debuglog.log("回调异常:", repr(e))  # i18n: keep
            try:
                self._reset_converters()
            except Exception:
                pass

    def _shift_down(self):
        if any(name.startswith("shift") for name in self._mods):
            return True
        return bool(user32.GetKeyState(VK_SHIFT) & 0x8000)

    def _normalize(self, event):
        """把 keyboard 库事件名规整为真实键入的字符。

        - 字母：结合 Shift/CapsLock 还原大小写（rules.txt 第 6 条）
        - 标点/数字：结合 Shift 还原为实际字符（Shift+句读 → ``>`` ``<``，
          Shift+``-`` → ``_``（天城文显式 virama），Shift+``\\`` → ``|``（।））
        - 其余具名键（space / enter / backspace…）原样返回
        """
        name = event.name
        if not name:
            return None
        if len(name) == 1 and name.isascii() and name.isalpha():
            shift = self._shift_down()
            caps = bool(user32.GetKeyState(VK_CAPITAL) & 0x0001)
            return name.upper() if (shift != caps) else name
        if len(name) == 1 and name.isascii():
            if self._shift_down():
                return _SHIFT_MAP.get(name, name)
            return name
        return name

    # ---------- 主线程轮询：前台窗口变化 + 托盘/热键命令 ----------
    def _poll(self):
        try:
            hwnd = user32.GetForegroundWindow()
            if hwnd and hwnd != self._fg_hwnd:
                self._fg_hwnd = hwnd
                self._reset_converters()
            while True:
                self._handle(self.events.get_nowait())
        except queue.Empty:
            pass
        except Exception:
            pass
        self.root.after(120, self._poll)

    def _handle(self, cmd):
        if isinstance(cmd, tuple):
            if cmd and cmd[0] == "self_insert":
                self._self_insert(cmd[1], cmd[2])
            return
        if cmd == "toggle":
            self.toggle_enabled()
        elif cmd == "mode:toggle":
            self.toggle_output_mode()
        elif cmd.startswith("mode:"):
            self.set_output_mode(cmd[5:])
        elif cmd == "transcribe:toggle":
            self.toggle_auto_transcribe()
        elif cmd.startswith("transcribe:direction:"):
            self.set_transcribe_direction(cmd[len("transcribe:direction:"):])
        elif cmd.startswith("transcribe:style:"):
            self.set_transcribe_style(cmd[len("transcribe:style:"):])
        elif cmd.startswith("transcribe:writeback:"):
            self.set_transcribe_writeback(cmd[len("transcribe:writeback:"):])
        elif cmd.startswith("language:"):
            self.set_language(cmd[len("language:"):])
        elif cmd == "rules_editor":
            try:
                self.open_rules_editor()
            except Exception:                              # noqa: BLE001
                pass
        elif cmd == "settings":
            self._open_settings()
        elif cmd == "reload":
            try:
                n = self.reload_rules()
                note = i18n.t("settings.note.reloaded", n=n)
            except Exception as e:                         # noqa: BLE001
                note = i18n.t("settings.note.reload_failed", error=e)
            if self.settings:
                self.settings.refresh_status(note)
        elif cmd == "quit":
            self.quit()

    # ---------- 自己的窗口：直接写入控件 ----------
    @staticmethod
    def _own_window_active(hwnd=None):
        """前台窗口是否属于本进程。"""
        try:
            hwnd = hwnd or user32.GetForegroundWindow()
            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            return pid.value == _SELF_PID
        except Exception:                                 # noqa: BLE001
            return False

    def _self_insert(self, delete_n, text):
        """把一次转换直接写进当前获得焦点的控件（Tk 主线程调用）。"""
        try:
            widget = self.root.focus_get()
        except Exception:                                  # noqa: BLE001
            widget = None
        if widget is None:
            return
        if widget.winfo_class() not in ("Text", "Entry", "TEntry", "TCombobox"):
            return
        try:
            index = widget.index("insert")
            if delete_n:
                widget.delete(widget.index(f"insert-{delete_n}c"), index)
            widget.insert("insert", text)
        except Exception as e:                             # noqa: BLE001
            debuglog.log("直接写入控件失败:", repr(e))  # i18n: keep

    def set_language(self, code):
        """切换界面语言：写配置 → 刷新托盘 → 重建设置面板与规则编辑器。

        两个窗口都是“销毁并按新语言重建”：设置面板回填规则路径与试打框内容，
        规则编辑器保留内存中的 ``Document`` 与未保存修改（不重载文件）。
        """
        if code not in config.LANGUAGES:
            code = "auto"
        if code == str(self.cfg.get("language")):
            return                      # 与当前选择相同，不必重建窗口
        previous = i18n.language()
        self.cfg["language"] = code
        config.save(self.cfg)
        i18n.set_language(code)
        debuglog.log("界面语言", code)  # i18n: keep
        self._update_status()
        if i18n.language() == previous:
            # 解析后的语言没变（例如系统本就是中文时把“自动”改成“中文”）：
            # 只刷新下拉显示与状态，不重建窗口
            if self.settings is not None:
                self.settings.refresh_status()
            return
        if self.settings is not None:
            state = None
            try:
                state = self.settings.text_state()
            except Exception:                              # noqa: BLE001
                pass
            try:
                self.settings.destroy()
            except Exception:                              # noqa: BLE001
                pass
            self.settings = None
            self._open_settings(state)
        if self.rules_editor is not None:
            editor = self.rules_editor
            try:
                alive = bool(editor.win.winfo_exists())
            except Exception:                              # noqa: BLE001
                alive = False
            if not alive:
                self.rules_editor = None    # 用户已关闭该窗口，不再重建
            else:
                try:
                    editor.rebuild()
                except Exception as e:                     # noqa: BLE001
                    debuglog.log("规则编辑器重建失败:", repr(e))  # i18n: keep

    def _open_settings(self, initial=None):
        if self.settings is None:
            from iast.settings_ui import SettingsWindow
            try:
                self.settings = SettingsWindow(self.root, self, initial=initial)
            except Exception as e:                         # noqa: BLE001
                debuglog.log("设置面板创建失败:", repr(e))  # i18n: keep
                return
        else:
            self.settings.show()

    def open_rules_editor(self):
        """打开规则图形化编辑器；同一时刻只保留一个窗口实例。"""
        if self.rules_editor is not None:
            try:
                if self.rules_editor.win.winfo_exists():
                    self.rules_editor.win.deiconify()
                    self.rules_editor.win.lift()
                    self.rules_editor.win.focus_force()
                    return
            except Exception:
                pass
        from iast.rules_ui import RulesEditor
        try:
            self.rules_editor = RulesEditor(self.root, self)
        except Exception as e:
            debuglog.log("规则编辑器创建失败:", repr(e))  # i18n: keep
            raise

    def quit(self):
        try:
            if self.tray:
                self.tray.stop()
        finally:
            try:
                self.watcher.stop()
            except Exception:
                pass
            keyboard.unhook_all()
            self.root.destroy()


def main():
    if sys.platform != "win32":
        print(i18n.both("console.windows_only"))
        return
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    i18n.load_from_config(config.load())
    print(i18n.banner())
    if not _acquire_single_instance():
        print(i18n.both("console.already_running", name=i18n.name()))
        return
    try:
        app = App()
    except Exception as exc:                               # noqa: BLE001
        print("=" * 50)
        print(i18n.both("console.startup_failed", error=exc))
        print(i18n.both("console.startup_hint1"))
        print(i18n.both("console.startup_hint2"))
        print("=" * 50)
        raise
    try:
        app.apply_hotkey(app.cfg["hotkey"])
    except Exception as e:                                 # noqa: BLE001
        print(i18n.both("console.warn", message=e))
    try:
        app.apply_mode_hotkey(app.cfg.get("mode_hotkey"))
    except Exception as e:                                 # noqa: BLE001
        print(i18n.both("console.warn", message=e))
    try:
        app.apply_transcribe_hotkey(app.cfg.get("transcribe_hotkey"))
    except Exception as e:                                 # noqa: BLE001
        print(i18n.both("console.warn", message=e))
    app.tray = TrayApp(app.enabled, app.events, app.cfg["hotkey"],
                       mode_getter=app.output_mode,
                       auto_getter=app.auto_transcribe,
                       transcribe_hotkey=app.cfg.get("transcribe_hotkey") or "",
                       direction_getter=app.transcribe_direction,
                       style_getter=app.transcribe_style,
                       writeback_getter=app.transcribe_writeback,
                       language_getter=i18n.setting)
    keyboard.hook(app._on_key)
    # 阻断型钩子：只拦下本软件热键的主键，其余按键一律放行
    keyboard.hook(app._hotkey_blocker, suppress=True)
    app.hook_alive = app._probe_hook()
    if not app.hook_alive:
        app.tray.status_note = i18n.t("tray.hook_note")
        print("=" * 50)
        print(i18n.both("console.hook_broken_title"))
        print(i18n.both("console.hook_broken_cause"))
        print(i18n.both("console.hook_broken_log"))
        print("=" * 50)
    debuglog.log("启动:", "钩子自检",  # i18n: keep
                 "正常" if app.hook_alive else "失败（收不到任何按键）")  # i18n: keep
    app.sync_auto_transcribe()
    app.tray.start()
    # 启动后直接把设置面板弹出来（不再只留一个托盘图标），
    # 窗口在 Tk 主线程里创建，进入 mainloop 后立即显示并获得焦点。
    if app.cfg.get("open_settings_on_start", True):
        try:
            app._open_settings()
        except Exception as e:                             # noqa: BLE001
            debuglog.log("启动时打开设置面板失败:", repr(e))  # i18n: keep
    print(i18n.both("console.started", name=i18n.name()))
    print(i18n.both("console.hotkey_toggle", hotkey=app.cfg["hotkey"]))
    print(i18n.both("console.hotkey_mode",
                 hotkey=app.cfg.get("mode_hotkey") or i18n.not_set_both()))
    print(i18n.both("console.hotkey_transcribe_on" if app.auto_transcribe()
                 else "console.hotkey_transcribe_off",
                 hotkey=app.cfg.get("transcribe_hotkey") or i18n.not_set_both()))
    mode_key = app.output_mode()
    print(i18n.both("console.mode_now",
                    mode=(i18n.mode_label(mode_key, "zh"),
                          i18n.mode_label(mode_key, "en"))))
    print(i18n.both("console.tray_hint"))
    print(i18n.both("console.rules_line", path=app.cfg["rule_file"],
                 n=app.rule_count()))
    if not app.hook_alive:
        print(i18n.both("console.hook_warn_hint"))
    app._poll()
    app.root.mainloop()


if __name__ == "__main__":
    main()
