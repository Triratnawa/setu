# -*- coding: utf-8 -*-
"""轻量调试日志（iast_debug.log），由 config.json 的 debug 项控制开关。

日志是在**键盘钩子回调**里写的，所以必须足够便宜：旧实现每条都
``open`` → ``write`` → ``close``，在钩子线程里每次都做三次系统调用，
打字快时会明显拖慢回调、扩大“下一个真实按键抢在注入之前”的窗口。
现在改为**复用文件句柄 + 每行 flush**，并把写盘失败吞掉、不影响转换。
"""
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "iast_debug.log"
MAX_BYTES = 8 * 1024 * 1024      # 超过 8 MB 自动滚存一次（保留上一份 .1）

_enabled = False
_handle = None
_lock = threading.Lock()


def _open_locked():
    """在已持锁的前提下打开日志句柄（必要时滚存）。"""
    global _handle
    try:
        if LOG_PATH.exists() and LOG_PATH.stat().st_size > MAX_BYTES:
            backup = LOG_PATH.with_suffix(LOG_PATH.suffix + ".1")
            try:
                if backup.exists():
                    backup.unlink()
                LOG_PATH.rename(backup)
            except OSError:
                pass
        _handle = open(LOG_PATH, "a", encoding="utf-8")
    except Exception:
        _handle = None


def setup(enabled):
    global _enabled
    _enabled = bool(enabled)
    with _lock:
        if not _enabled and _handle is not None:
            try:
                _handle.close()
            except Exception:
                pass
            _handle = None


def close():
    """显式关闭句柄（退出时调用，便于日志立刻落盘）。"""
    global _handle
    with _lock:
        if _handle is not None:
            try:
                _handle.close()
            except Exception:
                pass
            _handle = None


def log(*parts):
    if not _enabled:
        return
    try:
        now = time.time()
        stamp = time.strftime("%H:%M:%S") + f".{int(now * 1000) % 1000:03d}"
        line = f"[{stamp}] " + " ".join(str(p) for p in parts) + "\n"
    except Exception:
        return
    with _lock:
        if _handle is None:
            _open_locked()
        if _handle is None:
            return
        try:
            _handle.write(line)
            _handle.flush()
        except Exception:
            # 写失败（磁盘满 / 文件被占用）：放弃后续日志，绝不影响转换
            try:
                _handle_close = _handle
                _handle_close.close()
            except Exception:
                pass
            globals()['_handle'] = None
