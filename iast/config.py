# -*- coding: utf-8 -*-
"""config.json 读写（随程序目录存放）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"

# 输出模式 / 自动转写方向、风格、写回方式：**只保存键**，显示名由 iast/i18n.py 提供
OUTPUT_MODES = ("iast", "devanagari")
TRANSCRIBE_DIRECTIONS = ("auto", "to_deva", "to_iast")
TRANSCRIBE_STYLES = ("iast", "iso")
TRANSCRIBE_WRITEBACKS = ("paste", "type")
LANGUAGES = ("auto", "zh", "en")

DEFAULTS = {
    "language": "auto",           # 界面语言：auto（跟随系统 UI 语言）/ zh / en
    "open_settings_on_start": True,  # 启动后自动弹出设置面板（false = 只留托盘图标）
    "rule_file": str(ROOT / "rules.json"),   # 规则由图形界面维护，存为 JSON
    "hotkey": "ctrl+alt+i",
    "mode_hotkey": "ctrl+alt+d",  # 切换输出模式（罗马字 / 天城文）
    "hotkey_suppress": True,      # 命中热键时拦截这些按键，避免触发前台软件自己的快捷键
    "output_mode": "iast",        # iast：输出 IAST 转写；devanagari：输出天城文
    "enabled": True,
    "ime_auto_pause": False,  # 检测到前台 IME 处于中文模式时暂停转换（WM_IME_CONTROL 检测对部分现代输入法不可靠，默认关闭以防误判）
    "debug": True,            # 记录 iast_debug.log 调试日志
    # 选中文本自动转写（鼠标拖选后自动替换选区）
    "auto_transcribe": False,         # 默认关闭：关闭时无线程、无轮询、无剪贴板访问
    "transcribe_hotkey": "ctrl+alt+t",
    "transcribe_style": "iast",       # iast | iso
    "transcribe_direction": "auto",   # auto | to_deva | to_iast
    "transcribe_writeback": "paste",  # paste：一次性粘贴（单次 Ctrl+Z 即可撤销）；type：逐字输入
}


def load():
    cfg = dict(DEFAULTS)
    try:
        # utf-8-sig：兼容记事本等编辑器写入的 BOM，否则 json 解析会静默失败
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            cfg.update(data)
    except Exception:
        pass
    return cfg


def save(cfg):
    try:
        CONFIG_PATH.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
