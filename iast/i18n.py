# -*- coding: utf-8 -*-
"""界面文案的中英双语表与解析（纯标准库，单文件、可 grep）。

设计要点：
- ``STRINGS`` 里 ``zh`` / ``en`` 两份键集合**完全一致**（自检保证），值都是
  ``str.format`` 模板；缺键时回退到另一种语言，再缺则返回键名本身，绝不抛异常。
- 语言解析：``language()`` 只返回 ``"zh"`` / ``"en"``；``config.json`` 的
  ``language`` 可以是 ``auto`` / ``zh`` / ``en``，``auto`` 时按系统 UI 语言判定。
- ``name()`` 恒返回 ``梵桥 Setu``（与界面语言无关），窗口标题、托盘、控制台横幅、
  README 标题、关于信息都用它开头，后接本地化修饰词。
- 显示名映射（输出模式 / 转写方向 / 罗马字风格 / 写回方式）放在这里，
  ``iast/config.py`` 只保留键，因此切换语言不影响逻辑。
"""
import re
import sys

from . import config, debuglog

LANGS = ("zh", "en")
SETTINGS = ("auto", "zh", "en")

# 名称与双语横幅：恒定双语，与界面语言无关（因此允许含中文）
NAME = "梵桥 Setu"
BANNER = "梵桥 Setu —— 梵语输入助手 · Sanskrit input assistant"

_FAMILIES = {"zh": "Microsoft YaHei UI", "en": "Segoe UI"}

_LIMITS_ZH = (
    "已知限制：\n"
    "· 管理员权限窗口无法接收注入，如需使用请以管理员身份运行本软件\n"
    "· Word 自动更正 / 浏览器语法扩展类工具可能干扰替换\n"
    "· 少数新式应用无法识别 IME 模式（将照常转换，可手动停用开关）\n"
    "· 部分终端对组合字符（如 r̥、r̥̄）与天城文连字的显示因宿主而异\n"
    "· 天城文模式下 Word 等会自动整理字形，可能与逐字回删相互影响；\n"
    "  建议先在记事本 / 浏览器中验证\n"
    "· 选中自动转写只在拖选后触发；剪贴板含图片/文件等非文本内容时跳过本次"
)
_LIMITS_EN = (
    "Known limitations:\n"
    "· Windows running as administrator do not accept injected input — run this app "
    "as administrator to use them\n"
    "· AutoCorrect in Word or grammar extensions in browsers can interfere with the "
    "replacement\n"
    "· A few modern apps cannot be probed for IME mode (conversion continues; switch it "
    "off manually)\n"
    "· Rendering of combining characters (r̥, r̥̄) and Devanagari ligatures varies by "
    "host application\n"
    "· In Devanagari mode Word may re-shape glyphs and interfere with backspace-replace; "
    "verify in Notepad or a browser first\n"
    "· Auto-transcribe only triggers after a mouse drag; non-text clipboards "
    "(images/files) are skipped"
)

_MODE_NOTE_ZH = (
    "天城文模式：空格/标点/数字断词时自动补词尾 virama；下划线 _ 强制 virama，"
    "反斜杠 \\ 断开连字，撇号 ' → avagraha ऽ，| 与 || → । 与 ॥；"
    "0-9 → ०-९；<m → ँ，,h → ᳶ，,hh → ᳵ"
)
_MODE_NOTE_EN = (
    "Devanagari mode: a word-final virama is added at space/punctuation/digits; "
    "underscore _ forces a virama, backslash \\ breaks a ligature, apostrophe ' → "
    "avagraha ऽ, | and || → । and ॥; 0-9 → ०-९; <m → ँ, ,h → ᳶ, ,hh → ᳵ"
)

_TRANSCRIBE_NOTE_ZH = (
    "读取选区与写回都走剪贴板：先保存原内容，Ctrl+C 取字；写回为一次性纯文本粘贴，"
    "之后立即还原原来的剪贴板。剪贴板里若是图片/文件等非文本内容则本次跳过；"
    "一次 Ctrl+Z 即可撤销。"
)
_TRANSCRIBE_NOTE_EN = (
    "Reading the selection and writing back both use the clipboard: the old content is "
    "saved, Ctrl+C copies the text, then the result is pasted once as plain text and your "
    "clipboard is restored immediately. Images/files on the clipboard make it skip this "
    "time; a single Ctrl+Z undoes the whole change."
)

STRINGS = {
    "zh": {
        # ---- 应用 / 控制台 ----
        "app.name": NAME,
        "app.tagline": "梵语输入助手",
        "app.version": "1.0",
        "app.about": "{name} v{version} · {n} 条规则",
        "console.windows_only": "本软件当前仅支持 Windows。",
        "console.already_running": "{name} 已在运行中，请查看系统托盘图标，勿重复启动。",
        "console.startup_failed": "[严重] 启动失败：{error}",
        "console.startup_hint1": "请检查 config.json 中的 rule_file 是否指向存在的规则文件；",
        "console.startup_hint2": "删除 config.json 可恢复默认配置（自动加载程序目录的 rules.json）。",
        "console.warn": "[警告] {message}",
        "console.hook_broken_title": "[严重] 全局键盘监听未生效，转换功能无法工作！",
        "console.hook_broken_cause": "可能原因：安全软件/受控文件夹拦截、运行环境受限。",
        "console.hook_broken_log": "详见 iast_debug.log。",
        "console.started": "{name} 已启动。",
        "console.hotkey_toggle": "  切换转换：{hotkey}（可在设置面板修改）",
        "console.hotkey_mode": "  切换输出：{hotkey}",
        "console.hotkey_transcribe_on": "  选中自动转写：{hotkey}（已开启）",
        "console.hotkey_transcribe_off": "  选中自动转写：{hotkey}（已关闭）",
        "console.mode_now": "  当前输出模式：{mode}",
        "console.tray_hint": "  托盘图标：启用/停用、输出模式、自动转写、语言、打开设置、退出",
        "console.rules_line": "  规则：{path}（{n} 条）",
        "console.hook_warn_hint": "  警告：键盘监听不可用，详见上方说明。",
        "console.rules_fallback": "[警告] 配置中的规则文件不可用（{path}），已改用 {fallback}",
        "console.no_rules_file": "没有可用的规则文件",
        "console.rules_load_failed": "无法载入规则文件 {path}：{error}",
        "console.rules_migrated": "已把旧规则导入 rules.json（{n} 条），原文件留档为 {legacy}",
        # ---- 热键校验 ----
        "msg.hotkey.invalid": "无法识别快捷键：{hotkey}",
        "msg.hotkey.modifier": "快捷键需要包含 Ctrl/Alt/Shift 等修饰键：{hotkey}",
        "msg.hotkey.duplicate": "与「{label}」的快捷键重复：{hotkey}",
        "hotkey.label.toggle": "启用转换",
        "hotkey.label.mode": "切换输出模式",
        "hotkey.label.transcribe": "选中文本自动转写",
        # ---- 状态词 ----
        "state.enabled": "已启用",
        "state.disabled": "已停用",
        "state.on": "已开启",
        "state.off": "已关闭",
        "common.not_set": "（未设置）",
        "common.builtin": "内置",
        # ---- 显示名 ----
        "mode.iast": "罗马字",
        "mode.devanagari": "天城文（Devanagari）",
        "mode.menu.iast": "罗马字（āsana）",
        "mode.menu.devanagari": "天城文（आसन）",
        "direction.auto": "自动判定",
        "direction.to_deva": "罗马字 → 天城文",
        "direction.to_iast": "天城文 → 罗马字",
        "style.iast": "IAST",
        "style.iso": "ISO 15919",
        "writeback.paste": "一次性粘贴（单次撤销）",
        "writeback.type": "逐字输入（兜底）",
        # ---- 托盘 ----
        "tray.title": "{name}（{state} · {mode}{auto}）",
        "tray.auto_suffix": " · 自动转写开",
        "tray.hook_note": "（键盘监听不可用！）",
        "tray.toggle": "启用转换（{hotkey}）",
        "tray.mode": "输出模式",
        "tray.auto": "选中文本自动转写（{hotkey}）",
        "tray.direction": "自动转写方向",
        "tray.style": "罗马字风格",
        "tray.writeback": "写回方式",
        "tray.language": "界面语言",
        "tray.language.auto": "自动（跟随系统）",
        "tray.language.zh": "中文",
        "tray.language.en": "English",
        "tray.settings": "打开设置面板",
        "tray.rules_editor": "编辑规则…",
        "tray.reload": "重新加载规则",
        "tray.quit": "退出",
        # ---- 设置面板 ----
        "settings.title": "{name} · 设置",
        "settings.heading": "{name}",
        "settings.status": "当前状态：{state}    输出：{mode}    自动转写：{auto}    "
                           "快捷键：{hotkey}",
        "settings.btn.disable": "停用转换",
        "settings.btn.enable": "启用转换",
        "settings.rules_file": "规则文件：",
        "settings.reload": "重新加载规则",
        "settings.rules_edit": "编辑规则…",
        "settings.rules_count": "共 {n} 条规则",
        "settings.rules_note": "规则保存在 rules.json，由「转换规则编辑器」增删改；保存后立即生效（自动备份）。",
        "settings.group.mode": " 输出模式 ",
        "settings.mode.iast": "罗马字（输入 aa → ā）",
        "settings.mode.deva": "天城文（输入 aa → आ、k.sa → क्ष）",
        "settings.mode.note": _MODE_NOTE_ZH,
        "settings.hotkey_mode": "切换模式快捷键：",
        "settings.hotkey_toggle": "切换启停快捷键：",
        "settings.record": "录制…",
        "settings.recording": "请按下组合键…",
        "settings.group.transcribe": " 选中文本自动转写 ",
        "settings.transcribe.enable": "用鼠标拖选文本后自动原地转写（关 = 零开销、零干扰）",
        "settings.transcribe.hotkey": "快捷键：",
        "settings.transcribe.direction": "方向：",
        "settings.transcribe.style": "罗马字风格：",
        "settings.transcribe.note": _TRANSCRIBE_NOTE_ZH,
        "settings.test_label": "试打测试（罗马字模式试 aa、.r、<s；天城文模式试 "
                               "ka、k.sa、j<naana、raama|）：",
        "settings.suppress": "热键命中时拦截按键（不再触发其他软件的同名快捷键）",
        "settings.ime": "中文模式下自动暂停转换（IME 感知）",
        "settings.ime.off": "已关闭感知（总是转换）",
        "settings.ime.zh": "中文模式（转换自动暂停）",
        "settings.ime.en": "英文模式（正常转换）",
        "settings.ime.unknown": "未知（按英文处理）",
        "settings.warn.hook": "⚠ 全局键盘监听未生效，转换无法工作！\n"
                              "可能与安全软件/运行环境冲突，请查看 iast_debug.log，\n"
                              "或尝试以管理员身份运行。",
        "settings.limits": _LIMITS_ZH,
        "settings.language": "界面语言：",
        "settings.note.reloaded": "规则重载完成，共 {n} 条",
        "settings.note.reload_failed": "规则重载失败：{error}",
        "settings.note.record_cancelled": "录制取消",
        "settings.dialog.load_failed": "加载失败",
        "settings.dialog.load_body": "规则文件解析失败：\n{error}",
        "settings.dialog.open_failed": "无法打开",
        "settings.dialog.open_body": "规则编辑器打开失败：\n{error}",
        "settings.dialog.record_failed": "注册失败",
        # ---- 规则编辑器 ----
        "rules.title": "{name} · 转换规则编辑器 — {file}",
        "rules.dirty": " *",
        "rules.path": "规则文件：{path}",
        "rules.counts": "共 {total} 条规则 / 生效 {effective} 条",
        "rules.counts_filtered": " / 当前显示 {shown} 条",
        "rules.counts_duplicate": " / 其中 {n} 条重复（结果相同）",
        "rules.search": "搜索：",
        "rules.col.seq": "序列",
        "rules.col.result": "结果",
        "rules.col.deva": "天城文",
        "rules.col.status": "状态",
        "rules.btn.new": "新增规则…",
        "rules.btn.edit": "编辑…",
        "rules.btn.delete": "删除",
        "rules.btn.save": "保存并应用",
        "rules.btn.revert": "撤销更改",
        "rules.btn.reload": "重新载入",
        "rules.btn.default": "恢复默认",
        "rules.status.effective": "生效",
        "rules.status.new": "新增",
        "rules.status.overridden": "被覆盖（第 {line} 条优先）",
        "rules.status.duplicate_same": "重复（与第 {line} 条结果相同）",
        "rules.status.pending": "待定序列",
        "rules.status.unsaved": "未保存",
        "rules.msg.loaded": "已载入。双击某条可编辑；保存后立即生效。",
        "rules.msg.select_first": "请先在列表中选择一条规则",
        "rules.msg.added": "已新增 {seq} → {result}（尚未保存）",
        "rules.msg.modified": "已修改 {seq} → {result}（尚未保存）",
        "rules.msg.deleted": "已删除 {seq}（尚未保存）",
        "rules.msg.no_changes": "没有需要保存的改动",
        "rules.msg.no_dirty": "没有未保存的改动",
        "rules.msg.saved": "已保存并应用（{n} 条）。备份：{backup}；本次 增 {add} / "
                           "改 {modify} / 删 {delete}",
        "rules.msg.reloaded": "已重新载入磁盘内容",
        "rules.msg.default_missing": "还没有出厂基线（rules.default.json）。\n"
                                     "本次打开编辑器时会自动以当前规则建立基线。",
        "rules.msg.default_done": "已恢复出厂基线（备份：{backup}）",
        "rules.msg.default_count": "，当前 {n} 条",
        "rules.msg.delete_kept_note": "已删除该规则",
        "rules.msg.duplicate_note": "第 {line} 条那条先生效，本条不会生效",
        "rules.dialog.new": "新增规则",
        "rules.dialog.edit": "编辑规则",
        "rules.dialog.seq": "序列（1–8 个字符，可用字母 A-Z a-z 与 . , < >）：",
        "rules.dialog.result": "结果（IAST，不含空格）：",
        "rules.dialog.preview_iast": "IAST 输出：{value}",
        "rules.dialog.preview_deva": "天城文：{value}",
        "rules.dialog.empty": "（空）",
        "rules.dialog.ok_hint": "没有问题，可以保存。",
        "rules.dialog.ok": "确定",
        "rules.dialog.cancel": "取消",
        "rules.dialog.save_title": "保存",
        "rules.dialog.delete_title": "删除规则",
        "rules.dialog.delete_body": "确定删除这条规则？\n\n{seq} → {result}\n（第 {line} 条）",
        "rules.dialog.note_title": "提示",
        "rules.dialog.cannot_save": "无法保存",
        "rules.msg.save_failed": "保存失败",
        "rules.msg.save_body": "写入 {file} 失败（原文件已保留）：\n{error}",
        "rules.msg.reload_failed": "重载失败",
        "rules.msg.reload_body": "文件已保存，但重载规则失败：\n{error}",
        "rules.msg.load_failed": "载入失败",
        "rules.msg.load_body": "无法读取规则文件：\n{error}",
        "rules.msg.external_title": "文件已被外部修改",
        "rules.msg.external_body": "规则文件已被其他程序修改。是否重新载入？\n"
                                   "（选“否”可继续编辑，但保存时会覆盖对方的改动）",
        "rules.msg.invalid_title": "存在非法规则",
        "rules.msg.invalid_body": "有 {n} 条规则不合法（序列或结果含非法字符），"
                                  "请先修正再保存。",
        "rules.msg.revert_title": "撤销更改",
        "rules.msg.revert_body": "放弃所有未保存的改动，回到磁盘上的内容？",
        "rules.msg.reload_title": "重新载入",
        "rules.msg.reload_confirm": "有未保存的改动，确定放弃并重新载入？",
        "rules.msg.close_title": "关闭",
        "rules.msg.close_body": "有未保存的改动，确定关闭？",
        "rules.msg.default_title": "恢复默认",
        "rules.json.note": "梵桥 Setu 的转换规则。由图形界面「转换规则编辑器」维护，保存后立即生效。",
        "rules.msg.default_confirm1": "将用默认基线覆盖当前规则文件，并重新载入。\n继续？",
        "rules.msg.default_confirm2": "确实要用 {file} 覆盖当前规则吗？\n（会先备份当前规则）",
        "rules.msg.default_failed": "恢复失败",
        # ---- 规则校验（store 返回键名，UI 负责本地化） ----
        "rules.warn.seq_empty": "序列不能为空",
        "rules.warn.seq_long": "序列最多 {max} 个字符",
        "rules.warn.seq_chars": "序列只能使用字母 A-Z a-z 与句点、逗号、尖括号 < >",
        "rules.warn.uppercase": "匹配不区分大小写；首字母大写只决定结果的大小写",
        "rules.warn.result_empty": "结果不能为空",
        "rules.warn.result_space": "结果不能包含空格",
        "rules.warn.result_brackets": "结果不能包含【】",
        "rules.warn.prefix_pending": "{other} 以 {seq} 为前缀：{seq} 会成为待定序列"
                                     "（键入后需再按一键或空格消歧）",
        "rules.warn.prefix_makes_pending": "{seq} 以 {other} 为前缀："
                                          "{other} 会变成待定序列",
    },
    "en": {
        # ---- app / console ----
        "app.name": NAME,
        "app.tagline": "Sanskrit input assistant",
        "app.version": "1.0",
        "app.about": "{name} v{version} · {n} rules",
        "console.windows_only": "This program currently supports Windows only.",
        "console.already_running": "{name} is already running — see the tray icon "
                                   "instead of starting it twice.",
        "console.startup_failed": "[FATAL] Startup failed: {error}",
        "console.startup_hint1": "Check that rule_file in config.json points to an "
                                 "existing rules file.",
        "console.startup_hint2": "Deleting config.json restores the defaults (rules.json "
                                 "next to the program).",
        "console.warn": "[warning] {message}",
        "console.hook_broken_title": "[FATAL] The global keyboard hook is not working, so "
                                     "conversion cannot run!",
        "console.hook_broken_cause": "Possible causes: security software or protected "
                                     "folders blocking the hook; restricted environment.",
        "console.hook_broken_log": "See iast_debug.log for details.",
        "console.started": "{name} is running.",
        "console.hotkey_toggle": "  Toggle conversion: {hotkey} (change it in Settings)",
        "console.hotkey_mode": "  Switch output mode: {hotkey}",
        "console.hotkey_transcribe_on": "  Auto-transcribe selection: {hotkey} (On)",
        "console.hotkey_transcribe_off": "  Auto-transcribe selection: {hotkey} (Off)",
        "console.mode_now": "  Output mode: {mode}",
        "console.tray_hint": "  Tray icon: enable/disable, output mode, auto-transcribe, "
                             "language, settings, quit",
        "console.rules_line": "  Rules: {path} ({n} rules)",
        "console.hook_warn_hint": "  Warning: keyboard hook unavailable, see above.",
        "console.rules_fallback": "[warning] The configured rules file is unavailable "
                                  "({path}); using {fallback} instead",
        "console.no_rules_file": "No usable rules file",
        "console.rules_load_failed": "Could not load the rules file {path}: {error}",
        "console.rules_migrated": "Imported the old rules into rules.json ({n} entries); the original is kept as {legacy}",
        # ---- hotkey validation ----
        "msg.hotkey.invalid": "Unrecognised hotkey: {hotkey}",
        "msg.hotkey.modifier": "The hotkey needs a modifier such as Ctrl/Alt/Shift: "
                               "{hotkey}",
        "msg.hotkey.duplicate": "Already used by the “{label}” hotkey: {hotkey}",
        "hotkey.label.toggle": "Enable conversion",
        "hotkey.label.mode": "Switch output mode",
        "hotkey.label.transcribe": "Auto-transcribe selection",
        # ---- state words ----
        "state.enabled": "Enabled",
        "state.disabled": "Disabled",
        "state.on": "On",
        "state.off": "Off",
        "common.not_set": "(not set)",
        "common.builtin": "built-in",
        # ---- display names ----
        "mode.iast": "Roman",
        "mode.devanagari": "Devanagari",
        "mode.menu.iast": "Roman (āsana)",
        "mode.menu.devanagari": "Devanagari (आसन)",
        "direction.auto": "Auto-detect",
        "direction.to_deva": "Roman → Devanagari",
        "direction.to_iast": "Devanagari → Roman",
        "style.iast": "IAST",
        "style.iso": "ISO 15919",
        "writeback.paste": "Paste once (single undo)",
        "writeback.type": "Type character by character (fallback)",
        # ---- tray ----
        "tray.title": "{name} ({state} · {mode}{auto})",
        "tray.auto_suffix": " · auto-transcribe on",
        "tray.hook_note": " (keyboard hook unavailable!)",
        "tray.toggle": "Enable conversion ({hotkey})",
        "tray.mode": "Output mode",
        "tray.auto": "Auto-transcribe selection ({hotkey})",
        "tray.direction": "Transcribe direction",
        "tray.style": "Romanisation style",
        "tray.writeback": "Write-back",
        "tray.language": "Language",
        "tray.language.auto": "Auto (system)",
        "tray.language.zh": "Chinese",
        "tray.language.en": "English",
        "tray.settings": "Open settings panel",
        "tray.rules_editor": "Edit rules…",
        "tray.reload": "Reload rules",
        "tray.quit": "Quit",
        # ---- settings ----
        "settings.title": "{name} · Settings",
        "settings.heading": "{name}",
        "settings.status": "Status: {state}    Output: {mode}    Auto-transcribe: {auto}    "
                           "Hotkey: {hotkey}",
        "settings.btn.disable": "Disable conversion",
        "settings.btn.enable": "Enable conversion",
        "settings.rules_file": "Rules file:",
        "settings.reload": "Reload rules",
        "settings.rules_edit": "Edit rules…",
        "settings.rules_count": "{n} rules",
        "settings.rules_note": "Rules live in rules.json and are edited in the rule editor; saving applies immediately (with automatic backups).",
        "settings.group.mode": " Output mode ",
        "settings.mode.iast": "Roman (type aa → ā)",
        "settings.mode.deva": "Devanagari (type aa → आ, k.sa → क्ष)",
        "settings.mode.note": _MODE_NOTE_EN,
        "settings.hotkey_mode": "Mode hotkey:",
        "settings.hotkey_toggle": "Toggle hotkey:",
        "settings.record": "Record…",
        "settings.recording": "Press the key combination…",
        "settings.group.transcribe": " Auto-transcribe selection ",
        "settings.transcribe.enable": "Convert selected text in place after a mouse drag "
                                      "(off = zero cost, zero interference)",
        "settings.transcribe.hotkey": "Hotkey:",
        "settings.transcribe.direction": "Direction:",
        "settings.transcribe.style": "Romanisation style:",
        "settings.transcribe.note": _TRANSCRIBE_NOTE_EN,
        "settings.test_label": "Try it here (Roman: aa, .r, <s — Devanagari: ka, k.sa, "
                               "j<naana, raama|):",
        "settings.suppress": "Swallow the hotkey's own key (so other apps' identical "
                             "shortcut does not fire)",
        "settings.ime": "Pause conversion while the IME is in Chinese mode (IME-aware)",
        "settings.ime.off": "Detection off (always converts)",
        "settings.ime.zh": "Chinese mode (conversion paused)",
        "settings.ime.en": "English mode (converting)",
        "settings.ime.unknown": "Unknown (treated as English)",
        "settings.warn.hook": "⚠ The global keyboard hook is not working, so conversion "
                              "cannot run!\nIt may conflict with security software or this "
                              "environment; check iast_debug.log\nor try running as "
                              "administrator.",
        "settings.limits": _LIMITS_EN,
        "settings.language": "Language:",
        "settings.note.reloaded": "Rules reloaded: {n} rules",
        "settings.note.reload_failed": "Rule reload failed: {error}",
        "settings.note.record_cancelled": "Recording cancelled",
        "settings.dialog.load_failed": "Load failed",
        "settings.dialog.load_body": "Could not parse the rules file:\n{error}",
        "settings.dialog.open_failed": "Cannot open",
        "settings.dialog.open_body": "Could not open the rules editor:\n{error}",
        "settings.dialog.record_failed": "Registration failed",
        # ---- rules editor ----
        "rules.title": "{name} · Rule editor — {file}",
        "rules.dirty": " *",
        "rules.path": "Rules file: {path}",
        "rules.counts": "{total} rules / {effective} in effect",
        "rules.counts_filtered": " / {shown} shown",
        "rules.counts_duplicate": " / {n} duplicate(s) with the same result",
        "rules.search": "Search:",
        "rules.col.seq": "Sequence",
        "rules.col.result": "Result",
        "rules.col.deva": "Devanagari",
        "rules.col.status": "Status",
        "rules.btn.new": "New rule…",
        "rules.btn.edit": "Edit…",
        "rules.btn.delete": "Delete",
        "rules.btn.save": "Save & apply",
        "rules.btn.revert": "Revert changes",
        "rules.btn.reload": "Reload",
        "rules.btn.default": "Restore defaults",
        "rules.status.effective": "In effect",
        "rules.status.new": "New",
        "rules.status.overridden": "Overridden (item {line} wins)",
        "rules.status.duplicate_same": "Duplicate (same result as item {line})",
        "rules.status.pending": "Pending sequence",
        "rules.status.unsaved": "Unsaved",
        "rules.msg.loaded": "Loaded. Double-click an entry to edit; saving applies "
                            "immediately.",
        "rules.msg.select_first": "Select a rule in the list first",
        "rules.msg.added": "Added {seq} → {result} (not saved yet)",
        "rules.msg.modified": "Changed {seq} → {result} (not saved yet)",
        "rules.msg.deleted": "Deleted {seq} (not saved yet)",
        "rules.msg.no_changes": "Nothing to save",
        "rules.msg.no_dirty": "No unsaved changes",
        "rules.msg.saved": "Saved and applied ({n} rules). Backup: {backup}; this time "
                           "added {add} / changed {modify} / deleted {delete}",
        "rules.msg.reloaded": "Reloaded from disk",
        "rules.msg.default_missing": "There is no factory baseline yet (rules.default.json).\n"
                                     "One is created from the current rules when the "
                                     "editor opens.",
        "rules.msg.default_done": "Restored the factory rules (backup: {backup})",
        "rules.msg.default_count": ", {n} rules now",
        "rules.msg.delete_kept_note": "The rule was deleted",
        "rules.msg.duplicate_note": "Rule {line} comes first and wins; this one never "
                                    "applies",
        "rules.dialog.new": "New rule",
        "rules.dialog.edit": "Edit rule",
        "rules.dialog.seq": "Sequence (1–8 characters: letters A-Z a-z plus . , < >):",
        "rules.dialog.result": "Result (IAST, no spaces):",
        "rules.dialog.preview_iast": "IAST output: {value}",
        "rules.dialog.preview_deva": "Devanagari: {value}",
        "rules.dialog.empty": "(empty)",
        "rules.dialog.ok_hint": "No problems — you can save.",
        "rules.dialog.ok": "OK",
        "rules.dialog.cancel": "Cancel",
        "rules.dialog.save_title": "Save",
        "rules.dialog.delete_title": "Delete rule",
        "rules.dialog.delete_body": "Delete this rule?\n\n{seq} → {result}\n(item {line})",
        "rules.dialog.note_title": "Note",
        "rules.dialog.cannot_save": "Cannot save",
        "rules.msg.save_failed": "Save failed",
        "rules.msg.save_body": "Could not write {file} (the original file was kept):\n"
                               "{error}",
        "rules.msg.reload_failed": "Reload failed",
        "rules.msg.reload_body": "The file was saved, but reloading the rules failed:\n"
                                 "{error}",
        "rules.msg.load_failed": "Load failed",
        "rules.msg.load_body": "Could not read the rules file:\n{error}",
        "rules.msg.external_title": "File changed externally",
        "rules.msg.external_body": "The rules file was modified by another program. "
                                   "Reload it now?\n(Choose No to keep editing; saving "
                                   "will overwrite their change.)",
        "rules.msg.invalid_title": "Invalid rules",
        "rules.msg.invalid_body": "{n} rule(s) contain an invalid sequence or result. "
                                  "Fix them before saving.",
        "rules.msg.revert_title": "Revert changes",
        "rules.msg.revert_body": "Discard all unsaved changes and go back to the file on "
                                 "disk?",
        "rules.msg.reload_title": "Reload",
        "rules.msg.reload_confirm": "There are unsaved changes. Discard them and reload?",
        "rules.msg.close_title": "Close",
        "rules.msg.close_body": "There are unsaved changes. Close anyway?",
        "rules.msg.default_title": "Restore defaults",
        "rules.json.note": "Conversion rules maintained by the graphical rule "
                           "editor; saving applies immediately.",
        "rules.msg.default_confirm1": "The current rules file will be overwritten with the "
                                      "baseline and reloaded.\nContinue?",
        "rules.msg.default_confirm2": "Really overwrite the current rules with {file}?\n"
                                      "(The current rules are backed up first.)",
        "rules.msg.default_failed": "Restore failed",
        # ---- validation ----
        "rules.warn.seq_empty": "The sequence cannot be empty",
        "rules.warn.seq_long": "The sequence is limited to {max} characters",
        "rules.warn.seq_chars": "The sequence may only use letters A-Z a-z, the period, "
                                "the comma and the angle brackets < >",
        "rules.warn.uppercase": "Matching is case-insensitive; a capital first letter "
                                "only capitalises the result",
        "rules.warn.result_empty": "The result cannot be empty",
        "rules.warn.result_space": "The result cannot contain spaces",
        "rules.warn.result_brackets": "The result cannot contain the full-width brackets",
        "rules.warn.prefix_pending": "{other} starts with {seq}, so {seq} becomes a "
                                     "pending sequence (it waits for one more key or a "
                                     "space)",
        "rules.warn.prefix_makes_pending": "{seq} starts with {other}, so {other} becomes "
                                          "a pending sequence",
    },
}

_placeholder = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")

_requested = "auto"      # config.json 里的原值：auto / zh / en
_resolved = "zh"         # 实际生效的语言


def _system_language():
    """系统 UI 语言 → ``zh`` / ``en``；取不到时回退 ``zh``。"""
    if sys.platform != "win32":
        return "zh"
    try:
        import ctypes

        langid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xFFFF
        primary = langid & 0x3FF
        return "zh" if primary == 0x04 else "en"
    except Exception:                                      # noqa: BLE001
        return "zh"


def resolve(requested):
    """把 ``auto`` / ``zh`` / ``en`` 解析为实际语言代码。"""
    code = str(requested or "auto").lower()
    if code not in SETTINGS:
        code = "auto"
    return _system_language() if code == "auto" else code


def load_from_config(cfg):
    """按配置（重新）解析语言；切换语言后由 App 调用。"""
    global _requested, _resolved
    _requested = str(cfg.get("language", "auto")).lower()
    if _requested not in SETTINGS:
        _requested = "auto"
    _resolved = resolve(_requested)
    return _resolved


def set_language(code):
    """设置语言（不写配置文件，写盘由 App 负责）：``auto`` / ``zh`` / ``en``。"""
    global _requested, _resolved
    _requested = code if code in SETTINGS else "auto"
    _resolved = resolve(_requested)
    return _resolved


def setting():
    """用户在配置里选择的语言：``auto`` / ``zh`` / ``en``。"""
    return _requested


def language():
    """当前实际生效的语言：``zh`` / ``en``。"""
    return _resolved


def name():
    return NAME


def not_set_both():
    """控制台双语输出时用的“未设置”占位（两种语言并列）。"""
    return "（未设置） / (not set)"


def banner():
    """控制台首行：恒定双语。"""
    return BANNER


def _lookup(code, key):
    """按语言取原始模板；缺键回退另一种语言，仍缺返回 None。"""
    table = STRINGS.get(code) or STRINGS["zh"]
    text = table.get(key)
    if text is None:
        text = STRINGS["en" if code == "zh" else "zh"].get(key)
    return text


def _render(text, key, kwargs):
    if text is None:
        return None
    if not kwargs:
        return text
    try:
        return text.format(**kwargs)
    except Exception as exc:                               # noqa: BLE001
        debuglog.log("i18n 格式化失败", key, repr(exc))
        return text


def t(key, **kwargs):
    """取当前语言文案并格式化；缺键回退另一种语言，仍缺则返回键名本身。"""
    text = _lookup(_resolved, key)
    if text is None:
        debuglog.log("i18n 缺键", key)
        return key
    return _render(text, key, kwargs)


def t_lang(code, key, **kwargs):
    """按指定语言取文案（用于双语控制台等“非当前语言”的场景）。"""
    text = _lookup(code, key)
    if text is None:
        return key
    return _render(text, key, kwargs)


def both(key, **kwargs):
    """控制台用：同时给出中文与英文两行，缺任一侧时只给可用的那行。

    ``kwargs`` 的值可以是 ``(中文值, 英文值)`` 二元组，用于本身带本地化
    文本的参数（例如输出模式的显示名），这样两行各自使用对应语言的词。
    """
    def one(code):
        params = {}
        for name, value in kwargs.items():
            if isinstance(value, (tuple, list)) and len(value) == 2:
                params[name] = value[0] if code == "zh" else value[1]
            else:
                params[name] = value
        return t_lang(code, key, **params) or key

    zh, en = one("zh"), one("en")
    return zh if zh == en else f"{zh}\n{en}"


def family():
    return _FAMILIES.get(_resolved, _FAMILIES["zh"])


# 拉丁字母（IAST / ISO 15919）必须由同一套拉丁字体渲染，否则组合符号
# （U+0325 下加圈 vs U+0323 下加点）在印地字体里会被画得几乎一样，r̥ 与 ṛ 分不清。
LATIN_FAMILY = "Segoe UI"


def latin_font(size=11, weight=None):
    """语言无关的拉丁字体：用于展示 IAST / ISO 15919 文本。"""
    return (LATIN_FAMILY, size, weight) if weight else (LATIN_FAMILY, size)


def font(size=10, weight=None):
    """界面字体（随语言切换中/英文字体族）。"""
    return (family(), size, weight) if weight else (family(), size)


def fonts():
    """常用字体集合，供各窗口按当前语言取用。"""
    return {
        "font": font(10),
        "small": font(9),
        "bold": font(10, "bold"),
        "title": font(15, "bold"),
        "big": font(13, "bold"),
    }


def _label(group, key, allowed, code=None):
    """组内键 → 显示名；``code`` 给出时按该语言取（默认按当前语言）。"""
    if str(key) not in allowed:
        return str(key)
    name = f"{group}.{key}"
    return t_lang(code, name) if code else t(name)


def mode_label(key, code=None):
    return _label("mode", key, config.OUTPUT_MODES, code)


def mode_menu_label(key, code=None):
    return _label("mode.menu", key, config.OUTPUT_MODES, code)


def direction_label(key, code=None):
    return _label("direction", key, config.TRANSCRIBE_DIRECTIONS, code)


def style_label(key, code=None):
    return _label("style", key, config.TRANSCRIBE_STYLES, code)


def writeback_label(key, code=None):
    return _label("writeback", key, config.TRANSCRIBE_WRITEBACKS, code)


def language_label(code):
    return t("tray.language." + str(code)) if str(code) in SETTINGS else str(code)


# --------------------------------------------------------------------------
if __name__ == "__main__":
    import ast
    from pathlib import Path

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    ROOT = Path(__file__).resolve().parents[1]
    CJK = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")
    WHITELIST = {"app.name"}          # 品牌名允许含中文
    failed = 0
    total = 0

    def check(name_, ok, extra=""):
        global failed, total
        total += 1
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {name_}{('  ' + str(extra)) if extra else ''}")

    zh, en = STRINGS["zh"], STRINGS["en"]

    # 1) 键集合一致、无空值
    missing_en = sorted(set(zh) - set(en))
    missing_zh = sorted(set(en) - set(zh))
    check("zh / en 键集合完全相同", not missing_en and not missing_zh,
          missing_en or missing_zh)
    empty = sorted(k for k, v in list(zh.items()) + list(en.items()) if not str(v).strip())
    check("没有空文案", not empty, empty)
    check("键数量一致", len(zh) == len(en), f"{len(zh)} 键")

    # 2) en 不含 CJK（白名单 app.name）
    bad = sorted(k for k, v in en.items() if k not in WHITELIST and CJK.search(str(v)))
    check("en 表中无 CJK（白名单 app.name）", not bad, bad)

    # 3) 占位符集合一致
    mismatched = []
    for key in zh:
        a = set(_placeholder.findall(str(zh[key])))
        b = set(_placeholder.findall(str(en[key])))
        if a != b:
            mismatched.append((key, sorted(a), sorted(b)))
    check("两语言占位符一致", not mismatched, mismatched[:3])

    # 4) 扫描 UI 源码里仍未本地化的中文字面量
    def docstring_ids(tree):
        ids = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
                body = getattr(node, "body", None)
                if body and isinstance(body[0], ast.Expr) \
                        and isinstance(body[0].value, ast.Constant) \
                        and isinstance(body[0].value.value, str):
                    ids.add(id(body[0].value))
        return ids

    left = []
    for rel in ("main.py", "iast/tray.py", "iast/settings_ui.py", "iast/rules_ui.py"):
        path = ROOT / rel
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        tree = ast.parse(source)
        skip = docstring_ids(tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            if id(node) in skip or not CJK.search(node.value):
                continue
            line = lines[node.lineno - 1] if node.lineno <= len(lines) else ""
            if "t(" in line or "# i18n: keep" in line:
                continue
            left.append(f"{rel}:{node.lineno}: {node.value[:40]!r}")
    check("UI 源码中无未本地化的中文字面量（目标 0 项）", not left, left[:5])

    # 5) 每个键都能被 t() 取到（含占位符），缺键不抛异常
    problems = []
    for code in LANGS:
        set_language(code)
        for key in zh:
            params = {p: "x" for p in _placeholder.findall(str(zh[key]))}
            try:
                value = t(key, **params)
            except Exception as exc:                       # noqa: BLE001
                problems.append((code, key, repr(exc)))
                continue
            if not value.strip() or value == key:
                problems.append((code, key, "空或原样返回键名"))
    check("所有键均可通过 t() 取到", not problems, problems[:3])
    set_language("zh")
    check("缺键返回键名且不抛异常", t("no.such.key") == "no.such.key")
    pair = both("console.hotkey_toggle", hotkey="ctrl+alt+i")
    check("both() 同时给出中英两行",
          pair.count("\n") == 1 and "切换转换" in pair and "Toggle conversion" in pair
          and "ctrl+alt+i" in pair, repr(pair))
    check("both() 缺键不抛异常", both("no.such.key") == "no.such.key")
    check("both() 英文行不含 CJK（品牌名除外）",
          not CJK.search(pair.split("\n")[1].replace("梵桥", "")), repr(pair))
    check("占位符缺失时原样返回模板不抛异常",
          "{n}" in t("rules.msg.saved") and True)
    check("语言解析：auto 只会得到 zh / en", resolve("auto") in LANGS)
    check("语言解析：非法值按 auto 处理", resolve("fr") in LANGS)
    check("name() 恒定", name() == "梵桥 Setu" and (set_language("en"), name())[1] == "梵桥 Setu")
    set_language("zh")
    zh_latin = latin_font(12)
    set_language("en")
    en_latin = latin_font(12)
    check("latin_font() 与界面语言无关（拉丁文本始终用同一字体）",
          zh_latin == en_latin == ("Segoe UI", 12), (zh_latin, en_latin))
    set_language("zh")
    check("fonts() 随语言切换", (set_language("zh"), font(10))[1][0] == "Microsoft YaHei UI"
          and (set_language("en"), font(10))[1][0] == "Segoe UI")
    set_language("zh")
    check("显示名封装：mode/direction/style/writeback",
          mode_label("devanagari") == "天城文（Devanagari）"
          and direction_label("to_deva") == "罗马字 → 天城文"
          and style_label("iso") == "ISO 15919"
          and writeback_label("paste").startswith("一次性粘贴"))
    check("未知键的显示名原样返回", mode_label("bogus") == "bogus")
    load_from_config({"language": "en"})
    check("load_from_config 生效", language() == "en" and setting() == "en")
    set_language("zh")

    print(f"\n{total - failed}/{total} 通过")
    sys.exit(1 if failed else 0)
