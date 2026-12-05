# -*- coding: utf-8 -*-
"""热键字符串解析。

本软件**不用** ``keyboard.add_hotkey`` 注册热键：它的 ``suppress=True`` 会扣住
Ctrl/Alt（实测 Ctrl+Click、Ctrl+Alt 组合都会被破坏）。现在的做法是：

- 自行按事件流跟踪修饰键状态（``main.App._mods``）；
- 用一个 blocking hook **只拦下“热键主键”这一个按键**，修饰键照常送给前台软件。

这里只负责把 ``ctrl+alt+i`` 这样的字符串解析成 ``(修饰键集合, 主键名)``。
"""
_MOD_ALIASES = {
    "ctrl": "ctrl", "control": "ctrl",
    "alt": "alt",
    "shift": "shift",
    "windows": "windows", "win": "windows", "cmd": "windows", "super": "windows",
}


def parse(text):
    """把 ``ctrl+alt+i`` 解析为 ``(frozenset({'ctrl', 'alt'}), 'i')``。

    无法解析时返回 None。主键取最后一段（小写，与 keyboard 库的事件名一致）。
    """
    if not text:
        return None
    parts = [part.strip().lower() for part in str(text).split("+")]
    if not parts or not parts[-1]:
        return None
    mods = set()
    for part in parts[:-1]:
        if part:
            mods.add(_MOD_ALIASES.get(part, part))
    return frozenset(mods), parts[-1]
