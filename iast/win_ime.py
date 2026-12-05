# -*- coding: utf-8 -*-
"""前台窗口 IME 状态检测（Windows 专用，best-effort）。

返回值含义：
  True  —— 前台输入法处于中文/原生模式（应暂停转换，避免打断中文输入）
  False —— 英文/字母模式（正常转换）
  None  —— 未知（视为英文状态，照常转换）

路径：GetForegroundWindow → GetKeyboardLayout 初筛（非中日韩布局直接判英文），
再查“原生模式位”（IME_CMODE_NATIVE）：
  1. ImmGetDefaultIMEWnd + SendMessageTimeout(WM_IME_CONTROL, IMC_GETCONVERSIONMODE)
  2. 上一步查不到时退回 ImmGetContext + ImmGetConversionStatus
**判定只看原生模式位**：现代 TSF 系输入法的 ``IMC_GETOPENMODE`` 恒返回 0，
若拿它当“IME 已关闭”就会把中文模式误判成英文（曾导致中文模式下仍继续转换）。
结果缓存 300ms，仅应在规则命中时调用（钩子回调须快速返回）。
"""
import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
imm32 = ctypes.windll.imm32

user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, wintypes.LPDWORD]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
user32.GetKeyboardLayout.restype = wintypes.HKL
user32.SendMessageTimeoutW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    wintypes.UINT, wintypes.UINT, ctypes.POINTER(wintypes.DWORD),
]
user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
imm32.ImmGetDefaultIMEWnd.argtypes = [wintypes.HWND]
imm32.ImmGetDefaultIMEWnd.restype = wintypes.HWND
imm32.ImmGetContext.argtypes = [wintypes.HWND]
imm32.ImmGetContext.restype = wintypes.HANDLE
imm32.ImmGetConversionStatus.argtypes = [wintypes.HANDLE,
                                         ctypes.POINTER(wintypes.DWORD),
                                         ctypes.POINTER(wintypes.DWORD)]
imm32.ImmGetConversionStatus.restype = wintypes.BOOL
imm32.ImmReleaseContext.argtypes = [wintypes.HWND, wintypes.HANDLE]
imm32.ImmReleaseContext.restype = wintypes.BOOL

WM_IME_CONTROL = 0x0283
IMC_GETOPENMODE = 0x0004
IMC_GETCONVERSIONMODE = 0x0005
IME_CMODE_NATIVE = 0x0001
SMTO_ABORTIFHUNG = 0x0002

# 中/日/韩键盘布局语言码：只有这些布局才可能存在 IME 模式
_CJK_LANGS = {0x0804, 0x0404, 0x0C04, 0x1004, 0x0411, 0x0412}

_CACHE_TTL = 0.3
_cache_value = None
_cache_until = 0.0


def _native_from_ime_wnd(ime_wnd):
    """路径一：向 IME 默认窗口查转换模式；查不到返回 None。"""
    try:
        conv = wintypes.DWORD(0)
        ok = user32.SendMessageTimeoutW(
            ime_wnd, WM_IME_CONTROL, IMC_GETCONVERSIONMODE, 0,
            SMTO_ABORTIFHUNG, 15, ctypes.byref(conv))
        if not ok:
            return None
        return bool(conv.value & IME_CMODE_NATIVE)
    except Exception:                                      # noqa: BLE001
        return None


def _native_from_context(hwnd):
    """路径二：用 IMM 上下文查转换状态（对 TSF 系输入法更可靠）。"""
    try:
        himc = imm32.ImmGetContext(hwnd)
        if not himc:
            return None
        try:
            conv = wintypes.DWORD(0)
            sentence = wintypes.DWORD(0)
            ok = imm32.ImmGetConversionStatus(
                himc, ctypes.byref(conv), ctypes.byref(sentence))
            if not ok:
                return None
            return bool(conv.value & IME_CMODE_NATIVE)
        finally:
            imm32.ImmReleaseContext(hwnd, himc)
    except Exception:                                      # noqa: BLE001
        return None


def decide(native_results):
    """把各路径的结果合成为 True / False / None。

    只要有一条路径明确报告“原生（中文）模式”就是 True；全部明确为假才是 False；
    其余（全查不到）返回 None。**不再使用 IMC_GETOPENMODE 否决**：TSF 输入法
    该值恒为 0，会与真实的转换模式矛盾。
    """
    known = [r for r in native_results if r is not None]
    if any(known):
        return True
    if known:
        return False
    return None


def _query():
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        tid = user32.GetWindowThreadProcessId(hwnd, None)
        hkl = user32.GetKeyboardLayout(tid)
        if (int(hkl or 0) & 0xFFFF) not in _CJK_LANGS:
            return False  # 纯英文键盘布局
        ime_wnd = imm32.ImmGetDefaultIMEWnd(hwnd)
        results = [_native_from_ime_wnd(ime_wnd) if ime_wnd else None,
                   _native_from_context(hwnd)]
        return decide(results)
    except Exception:                                      # noqa: BLE001
        return None


def is_chinese_mode():
    """带 300ms 缓存地查询前台 IME 是否处于中文模式。"""
    global _cache_value, _cache_until
    now = time.monotonic()
    if now >= _cache_until:
        _cache_value = _query()
        _cache_until = now + _CACHE_TTL
    return _cache_value


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    failed = total = 0

    def check(name, ok, extra=""):
        global failed, total
        total += 1
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {name}{('  ' + str(extra)) if extra else ''}")

    # 判定逻辑（纯函数）：中文模式不能被 open_mode / 单条路径缺失否决
    check("原生位为真 → 中文模式", decide([True]) is True)
    check("原生位为假 → 英文模式", decide([False]) is False)
    check("一条路径为真、另一条查不到 → 中文模式", decide([None, True]) is True)
    check("一条路径为假、另一条查不到 → 英文模式", decide([None, False]) is False)
    check("两条路径都查不到 → 未知", decide([None, None]) is None)
    check("两条路径结论冲突时按中文模式处理（宁可暂停）",
          decide([True, False]) is True)
    live = is_chinese_mode()
    check("实时查询返回三态之一", live in (True, False, None), live)
    print("\n前台 IME 状态（True=中文模式 / False=英文 / None=未知）：", live)
    print(f"\n{total - failed}/{total} 通过")
    sys.exit(1 if failed else 0)
