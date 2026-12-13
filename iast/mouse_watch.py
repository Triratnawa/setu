# -*- coding: utf-8 -*-
"""左键拖选轮询（只在“选中文本自动转写”开启时存在）。

刻意不安装鼠标钩子：用 40ms 轮询 ``GetAsyncKeyState(VK_LBUTTON)`` +
``GetCursorPos``，位移 ≥4px 且按住 ≥80ms 才判定为“拖选”；释放后再等一个
轮询周期让目标程序落定选区。关闭功能时线程立即退出，不留轮询。
"""
import ctypes
import os
import threading
import time
from ctypes import wintypes

user32 = ctypes.windll.user32

user32.GetAsyncKeyState.argtypes = [wintypes.INT]
user32.GetAsyncKeyState.restype = wintypes.SHORT
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int


class _POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


user32.GetCursorPos.argtypes = [ctypes.POINTER(_POINT)]
user32.GetCursorPos.restype = wintypes.BOOL

VK_LBUTTON = 0x01
# 桌面/托盘/任务栏：拖这些地方不是“选文本”
_IGNORED_CLASSES = {
    "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW",
    "NotifyIconOverflowWindow", "SysShadow",
}


def _cursor_pos():
    pos = _POINT()
    if not user32.GetCursorPos(ctypes.byref(pos)):
        return (0, 0)
    return (int(pos.x), int(pos.y))


def _window_pid(hwnd):
    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value)


def _window_class(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _eligible(hwnd):
    """前台窗口是否值得处理：不是本进程、不是桌面/任务栏。"""
    if not hwnd:
        return False
    if _window_pid(hwnd) == os.getpid():
        return False
    return _window_class(hwnd) not in _IGNORED_CLASSES


class MouseWatcher:
    def __init__(self, on_drag, interval=0.04, min_dist=4, min_ms=80):
        self._on_drag = on_drag
        self._interval = interval
        self._min_dist_sq = min_dist * min_dist
        self._min_ms = min_ms
        self._stop = threading.Event()
        self._thread = None

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.running:
            return False
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="iast-mouse-watch", daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=0.6)
        self._thread = None

    def _run(self):
        pressed = False
        start = (0, 0)
        started_at = 0.0
        hwnd0 = 0
        while not self._stop.is_set():
            down = bool(user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000)
            if down and not pressed:
                pressed = True
                started_at = time.monotonic()
                start = _cursor_pos()
                hwnd0 = user32.GetForegroundWindow()
            elif not down and pressed:
                pressed = False
                end = _cursor_pos()
                dx, dy = end[0] - start[0], end[1] - start[1]
                long_enough = (time.monotonic() - started_at) * 1000 >= self._min_ms
                moved = (dx * dx + dy * dy) >= self._min_dist_sq
                if moved and long_enough:
                    # 等目标程序把选区落定（也顺便等拖拽手势结束）
                    if self._stop.wait(self._interval):
                        break
                    hwnd = user32.GetForegroundWindow()
                    if hwnd == hwnd0 and _eligible(hwnd0) and _eligible(hwnd):
                        try:
                            self._on_drag()
                        except Exception:
                            pass
            if self._stop.wait(self._interval):
                break
