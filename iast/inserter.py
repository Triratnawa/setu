# -*- coding: utf-8 -*-
"""文本注入（Windows 专用）：SendInput 批量“回删 + Unicode 输入”。

不使用 keyboard.write：其 Unicode 注入（VK_PACKET 回波）无法在钩子中可靠过滤；
本模块一次性构造全部 INPUT 事件，返回“按下”事件总数供钩子计数吞除，防止转换回环。
"""
import ctypes
from ctypes import wintypes

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_BACK = 0x08

ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    """仅用于撑起联合体尺寸，保证 INPUT 与系统布局一致（x64 下 40 字节）。"""

    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


_user32 = ctypes.windll.user32
_user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
_user32.SendInput.restype = wintypes.UINT


def _kb(vk=0, scan=0, flags=0):
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.u.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    return inp


def replace(delete_n, text):
    """回删 delete_n 个字符后输入 text；返回 (按下事件数, SendInput是否成功)。"""
    seq = []
    for _ in range(delete_n):
        seq.append(_kb(vk=VK_BACK))
        seq.append(_kb(vk=VK_BACK, flags=KEYEVENTF_KEYUP))
    downs = delete_n
    for ch in text:
        cp = ord(ch)
        if cp > 0xFFFF:
            cp -= 0x10000
            units = (0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF))
        else:
            units = (cp,)
        for u in units:
            seq.append(_kb(scan=u, flags=KEYEVENTF_UNICODE))
            seq.append(_kb(scan=u, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
            downs += 1
    if not seq:
        return downs, True
    arr = (INPUT * len(seq))(*seq)
    ret = _user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))
    return downs, bool(ret)
