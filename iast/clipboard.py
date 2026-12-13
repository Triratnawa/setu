# -*- coding: utf-8 -*-
"""剪贴板读写（ctypes 直调 Win32，无第三方依赖）。

只会接管**纯文本**剪贴板；一旦发现位图/文件列表/波形等非文本格式就判定
“不可占用”，调用方必须放弃本次转写——绝不覆盖用户的剪贴板内容。
"""
import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.CloseClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.restype = wintypes.BOOL
user32.EnumClipboardFormats.argtypes = [wintypes.UINT]
user32.EnumClipboardFormats.restype = wintypes.UINT
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.GetClipboardSequenceNumber.restype = wintypes.DWORD

kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.restype = wintypes.HANDLE

CF_TEXT, CF_BITMAP, CF_METAFILEPICT = 1, 2, 3
CF_OEMTEXT, CF_DIB, CF_PALETTE, CF_PENDATA = 7, 8, 9, 10
CF_RIFF, CF_WAVE, CF_UNICODETEXT = 11, 12, 13
CF_ENHMETAFILE, CF_HDROP, CF_LOCALE, CF_DIBV5 = 14, 15, 16, 17
CF_OWNERDISPLAY, CF_DSPBITMAP = 0x0080, 0x0082
GMEM_MOVEABLE = 0x0002

_TEXT_FORMATS = {CF_UNICODETEXT, CF_TEXT, CF_OEMTEXT}
# 出现任意一个即视为“非文本剪贴板”，本次放弃
_NON_TEXT_FORMATS = {
    CF_BITMAP, CF_METAFILEPICT, CF_DIB, CF_PALETTE, CF_PENDATA, CF_RIFF,
    CF_WAVE, CF_ENHMETAFILE, CF_HDROP, CF_DIBV5, CF_OWNERDISPLAY, CF_DSPBITMAP,
}


def sequence_number():
    return int(user32.GetClipboardSequenceNumber())


def _open(retries=10, delay=0.03):
    for _ in range(retries):
        if user32.OpenClipboard(None):
            return True
        time.sleep(delay)
    return False


def _formats():
    fmts = set()
    fmt = int(user32.EnumClipboardFormats(0))
    while fmt:
        fmts.add(fmt)
        fmt = int(user32.EnumClipboardFormats(fmt))
    return fmts


def _read_unicode_text():
    handle = user32.GetClipboardData(CF_UNICODETEXT)
    if not handle:
        return None
    ptr = kernel32.GlobalLock(handle)
    if not ptr:
        return None
    try:
        return ctypes.wstring_at(ptr)
    finally:
        kernel32.GlobalUnlock(handle)


class Snapshot:
    """剪贴板快照。ok=False 时不得写入剪贴板。"""

    __slots__ = ("ok", "text", "had_text", "seq", "reason")

    def __init__(self):
        self.ok = False
        self.text = None
        self.had_text = False
        self.seq = 0
        self.reason = ""

    def __repr__(self):
        return (f"Snapshot(ok={self.ok}, had_text={self.had_text}, "
                f"len={len(self.text) if self.text else 0}, reason={self.reason!r})")


def snapshot():
    snap = Snapshot()
    if not _open():
        snap.reason = "open_failed"
        return snap
    try:
        fmts = _formats()
        snap.seq = sequence_number()
        snap.had_text = bool(fmts & _TEXT_FORMATS)
        non_text = fmts & _NON_TEXT_FORMATS
        if non_text:
            snap.reason = "nontext:" + ",".join(str(f) for f in sorted(non_text))
            return snap
        snap.text = _read_unicode_text() if snap.had_text else None
        snap.ok = True
        return snap
    finally:
        user32.CloseClipboard()


def read_text():
    if not _open():
        return None
    try:
        return _read_unicode_text()
    finally:
        user32.CloseClipboard()


def set_text(text):
    data = text.encode("utf-16-le") + b"\x00\x00"
    if not _open():
        return False
    try:
        if not user32.EmptyClipboard():
            return False
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not handle:
            return False
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            kernel32.GlobalFree(handle)
            return False
        try:
            ctypes.memmove(ptr, data, len(data))
        finally:
            kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            kernel32.GlobalFree(handle)
            return False
        return True          # 成功后内存归系统所有，不能再 GlobalFree
    finally:
        user32.CloseClipboard()


def restore(snap):
    """尽力恢复原剪贴板；原内容无法读出时返回 False（不影响主流程）。"""
    if snap is None or not snap.ok:
        return False
    if snap.text is not None:
        return set_text(snap.text)
    if not snap.had_text:
        if not _open():
            return False
        try:
            return bool(user32.EmptyClipboard())
        finally:
            user32.CloseClipboard()
    return False
