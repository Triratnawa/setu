# -*- coding: utf-8 -*-
"""选中文本自动转写：读选区 → 判方向 → 转换 → 原地写回。

线程边界：只在工作线程里跑（Tk 主线程与键盘钩子回调都不阻塞）；同一时刻
只允许一条转写（单飞锁）。关闭功能时本模块不创建任何线程。

选区读取只走剪贴板通道（保存 → Ctrl+C → 读取 → 恢复），任何非文本剪贴板
一律放弃，保证不破坏用户的剪贴板内容。
"""
import ctypes
import threading
import time
from ctypes import wintypes

from . import clipboard, debuglog, inserter, win_ime
from .devanagari import to_devanagari_text
from .devanagari_reverse import count_devanagari, count_latin, to_iast

user32 = ctypes.windll.user32
user32.GetAsyncKeyState.argtypes = [wintypes.INT]
user32.GetAsyncKeyState.restype = wintypes.SHORT

VK_CONTROL, VK_MENU, VK_SHIFT, VK_LWIN, VK_RWIN = 0x11, 0x12, 0x10, 0x5B, 0x5C
VK_C = 0x43
VK_V = 0x56
_MODIFIERS = (VK_CONTROL, VK_MENU, VK_SHIFT, VK_LWIN, VK_RWIN)

_MAX_CHARS = 50000        # 超过直接放弃
_CHUNK = 2000             # 分批注入，避免单次 SendInput 过长
_COPY_WAIT = 0.4          # 等剪贴板序列号变化
_MOD_WAIT = 0.3           # 等修饰键松开


def _modifiers_down():
    return any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in _MODIFIERS)


def _wait_modifiers_released(timeout=_MOD_WAIT):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _modifiers_down():
            return True
        time.sleep(0.02)
    return not _modifiers_down()


def _send_ctrl_c():
    seq = (inserter.INPUT * 4)(
        inserter._kb(vk=VK_CONTROL),
        inserter._kb(vk=VK_C),
        inserter._kb(vk=VK_C, flags=inserter.KEYEVENTF_KEYUP),
        inserter._kb(vk=VK_CONTROL, flags=inserter.KEYEVENTF_KEYUP),
    )
    return bool(user32.SendInput(4, seq, ctypes.sizeof(inserter.INPUT)))


class Transcriber:
    def __init__(self, app):
        self.app = app
        self._busy = threading.Lock()

    # ---------- 对外 ----------
    def trigger(self):
        """拖选完成时调用；返回是否真的启动了转写。"""
        if not self.app.cfg.get("auto_transcribe", False):
            return False
        if not self._busy.acquire(blocking=False):
            debuglog.log("自动转写: 上一条仍在处理，忽略本次触发")
            return False
        threading.Thread(target=self._work, name="iast-transcribe",
                         daemon=True).start()
        return True

    def _ime_paused(self):
        """中文模式下是否应跳过（与实时转换共用 ime_auto_pause 开关）。"""
        if not self.app.cfg.get("ime_auto_pause", False):
            return False
        return win_ime.is_chinese_mode() is True

    # ---------- 内部 ----------
    def _work(self):
        try:
            self._run()
        except Exception as exc:                       # noqa: BLE001
            debuglog.log("自动转写: 异常", repr(exc))
        finally:
            self._busy.release()

    def _run(self):
        started = time.monotonic()
        if self._ime_paused():
            debuglog.log("自动转写: 前台 IME 处于中文模式，跳过")  # i18n: keep
            return
        if not _wait_modifiers_released():
            debuglog.log("自动转写: 修饰键一直按住，跳过")
            return
        snap = clipboard.snapshot()
        if not snap.ok:
            debuglog.log("自动转写: 剪贴板不可占用，跳过", snap.reason)
            return
        text = self._grab(snap)
        if not text:
            debuglog.log("自动转写: 未取到选区文本")
            return
        text = text.replace("\x00", "")
        # 剪贴板里的换行通常是 CRLF，注入时只保留 \n（否则会多出一个 \r 字符）
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if not text.strip():
            debuglog.log("自动转写: 选区为空，跳过")
            return
        if len(text) > _MAX_CHARS:
            debuglog.log("自动转写: 选区过长跳过", len(text))
            return
        to_deva, style = self._decide(text)
        if to_deva is None:
            debuglog.log("自动转写: 选区既无天城文也无拉丁字母，跳过")
            return
        result = to_devanagari_text(text) if to_deva else to_iast(text, style)
        if not result or result == text:
            debuglog.log("自动转写: 结果与原文相同，跳过")
            return
        how = self._write_back(result, snap)
        debuglog.log(
            "自动转写:",
            "罗马字→天城文" if to_deva else f"天城文→罗马字({style})",
            f"长度={len(text)}",
            f"写回={how}",
            f"耗时={int((time.monotonic() - started) * 1000)}ms",
            f"样本={text[:60]!r}")

    def _grab(self, snap):
        """Ctrl+C 取选区，并尽力恢复原剪贴板。"""
        seq0 = clipboard.sequence_number()
        try:
            self.app.guard.arm({"c": 1})   # 只吞注入的 Ctrl+C 里那个 c 键
            if not _send_ctrl_c():
                debuglog.log("自动转写: 注入 Ctrl+C 失败")
                return None
            deadline = time.monotonic() + _COPY_WAIT
            while time.monotonic() < deadline:
                if clipboard.sequence_number() != seq0:
                    return clipboard.read_text()
                time.sleep(0.02)
            debuglog.log("自动转写: 复制超时（选区可能不可复制）")
            return None
        finally:
            self.app.guard.clear()
            if not clipboard.restore(snap):
                debuglog.log("自动转写: 剪贴板未能还原")

    def _decide(self, text):
        """返回 (是否转天城文, 风格)；方向不可判定时返回 (None, style)。"""
        direction = str(self.app.cfg.get("transcribe_direction", "auto"))
        style = str(self.app.cfg.get("transcribe_style", "iast"))
        if direction == "to_deva":
            return True, style
        if direction == "to_iast":
            return False, style
        deva, latin = count_devanagari(text), count_latin(text)
        if deva == 0 and latin == 0:
            return None, style
        return (deva < latin), style

    def _write_back(self, result, snap=None):
        """把转换结果写回选区，保证目标程序里**一次 Ctrl+Z 就能整段撤销**。

        逐字输入会被目标程序拆成「第一个字替换选区」+「其余字符输入」两个撤销单元
        （实测 Tk/Windows 编辑控件都是如此），于是一次撤销只回到剩一个字的状态。
        所以默认改成**一次性粘贴**（单次编辑 = 单个撤销单元）：只把纯文本临时放进
        剪贴板 → Ctrl+V → 立刻还原用户剪贴板。需要时可用
        ``config.json`` 的 ``transcribe_writeback: "type"`` 退回逐字输入。
        """
        self.app._reset_converters()
        try:
            mode = str(self.app.cfg.get("transcribe_writeback", "paste")).lower()
            if mode != "type" and self._paste_text(result, snap):
                return "paste"
            self._type_text(result)
            return "type"
        finally:
            self.app._reset_converters()

    def _paste_text(self, result, snap):
        """纯文本一次性粘贴（单次编辑）；成功后还原用户剪贴板。"""
        if not clipboard.set_text(result):
            debuglog.log("自动转写: 写剪贴板失败，退回逐字输入")
            return False
        try:
            self.app.guard.arm({"v": 1})   # 只吞注入的 Ctrl+V 里那个 v 键
            seq = (inserter.INPUT * 4)(
                inserter._kb(vk=VK_CONTROL),
                inserter._kb(vk=VK_V),
                inserter._kb(vk=VK_V, flags=inserter.KEYEVENTF_KEYUP),
                inserter._kb(vk=VK_CONTROL, flags=inserter.KEYEVENTF_KEYUP),
            )
            if not user32.SendInput(4, seq, ctypes.sizeof(inserter.INPUT)):
                return False
            # 等目标程序真正取走剪贴板内容，再还原，避免它读到旧内容
            time.sleep(min(1.0, 0.15 + len(result) / 20000.0))
            return True
        finally:
            self.app.guard.clear()
            if snap is not None and not clipboard.restore(snap):
                debuglog.log("自动转写: 剪贴板未能还原")

    def _type_text(self, result):
        """逐字输入（兜底）：不碰剪贴板，但撤销粒度由目标程序决定。"""
        for i in range(0, len(result), _CHUNK):
            inserter.replace(0, result[i:i + _CHUNK])
            time.sleep(0.01)
