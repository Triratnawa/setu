# 梵桥 Setu

**梵桥 Setu —— 梵语输入助手**

**Setu —— Sanskrit input assistant**

[中文](#中文) · [English](#english)

<!-- 署名占位 / Attribution placeholder -->
> **（署名占位 · Attribution placeholder）**

> **本手册描述的是桌面版**（Windows 上的常驻小工具）。网页试用页 `web/index.html` 用同一套规则、同一套渲染算法复现了它的**大部分主要功能**（试打、换写、键位速查、改键位）；少数只能在桌面版成立的能力——写进任意程序、选中文本就地换写、读取输入法状态——在网页端不可用，试用页自己也会注明。
>
> **This manual describes the desktop app** (the small resident tool for Windows). The browser demo `web/index.html` reproduces **most of its main features** with the same rules and the same rendering algorithms (try typing, converting, the key reference, editing rules); a few desktop-only abilities — writing into any program, rewriting a selection in place, reading the IME state — are not available in the browser, and the demo page says so itself.
>
> **Repository layout** — the browser demo (`web/`) lives in its own repository, `setu-web`, and is hosted separately; this repository contains the desktop app only. Wherever this manual mentions `web/…` paths, it is describing files in that repository.

---

## 中文

### 一、这是什么

梵桥 Setu 是一个常驻 Windows 的轻量梵语输入助手。你把键盘留在英文（拉丁字母）状态，它就按你熟悉的转写习惯，把键入的字母序列即时换成**罗马字**（IAST 与 ISO 15919 两种规范）或**天城文**，直接写进当前正在使用的程序——Word、浏览器、VS Code、终端都可以。

它有两个基本取舍：

- **不接管输入法。** 程序不安装键盘布局、不装驱动，只被动监听按键：命中规则的序列就地替换，其余按键原样通过。所以 `hello` 仍然是 `hello`，中文输入法也照常工作。
- **规则在图形界面里维护。** 所有键位都存在 `rules.json` 里，由内置的「转换规则编辑器」增删改、保存即生效；不需要打开任何文本文件，也不需要手工编辑规则语法。

| 输出模式 | 键入 | 得到 |
|---|---|---|
| 罗马字（默认） | `aa` / `.r` / `,r` | `ā` / `ṛ` / `r̥` |
| 天城文 | `raama` / `k.sa` / `j,,naana` | राम / क्ष / ज्ञान |

两种模式共用同一套键位，按 `Ctrl+Alt+D` 随时切换。

> **网页试用**：不想先装软件？网页试用版单独托管在 `setu-web` 仓库（地址见该仓库主页），无需服务器，就能在同一套规则与渲染算法上试打、把已有文字换写法、改规则——见第十四章。

### 二、主要特性

- **零干扰**：不接管输入法，也不安装键盘布局。除热键命中的那一个主键外，所有按键都原样送达前台程序；只有命中转换规则的字母序列会被就地替换（例如 `hello` 这样没有命中规则的拼写不会被改动）。
- **双输出、双规范**：同一套键位既能写罗马字，也能写天城文；罗马字既支持 IAST，也支持 ISO 15919（含 `r̥` `l̥` `r̥̄` `l̥̄` 这类组合符号写法）。
- **连声细节可见**：能如实写出 upadhmanīya（`ḫ` / 天城文 `ᳶ`）与 jihvāmūlīya（`ẖ` / `ᳵ`）这类连声写法——它们分别是词末 visarga 出现在 p/ph 与 k/kh 之前的变体（键位 `,h` / `,hh`，见第七章第 6 节）；天城文模式还会逐键重排整词，让元音附标、隐式连字、半字母与词尾 virama 实时成形，ISO 的组合写法也与 IAST 各自区分。
- **写全 Unicode**：下加点、上加横线、上加点、下加圈、candrabindu、avagraha、daṇḍa、吠陀符号 `ᳶ` `ᳵ`、天城文数字 `०-९` 都在键位表里，不必查码位。
- **就地反向转写**：用鼠标拖选任意程序里的天城文或罗马字，松手后原地换成另一种书写系统（一次性粘贴，按一次 `Ctrl+Z` 即可撤销）。
- **规则可定制**：`rules.json` 是唯一数据源，`编辑规则…` 里可以新增、修改、删除规则并预览天城文，保存即时生效，且自动保留滚动备份（`backups/` 目录，最多 5 份，不落根目录）。
- **轻量离线**：纯 Python + Tkinter 实现，只依赖 `keyboard`、`pystray`、`Pillow` 三个库；不联网、不需要账户、不上传任何文本。
- **与中文输入法和谐共存**：可选的 IME 感知开启后，检测到输入法处于中文模式就自动暂停转换，避免打断你正在输入的内容（该开关位于设置面板，**默认关闭**，需要手动勾选）。

### 三、与同类工具的比较

下表按公开资料整理（2026 年 12 月检索），各工具都在持续演进，具体以官方文档为准：

| 工具 | 形态 | 输出 | 规则可改 | 反向转写 | 需安装 |
|---|---|---|---|---|---|
| **梵桥 Setu** | Windows 常驻小工具 | 罗马字（IAST / ISO 15919）+ 天城文，写进任意程序 | 是（图形界面编辑，存 `rules.json`） | 是（拖选即转） | 否（无需驱动、无需键盘布局） |
| [太清在线输入法 · IAST](https://abkai.net/en/online-keyboard/online-keyboard-iast/) | 网页 | 仅罗马字（IAST、ISO 15919 等），页面明确说明不输出天城文 | 否 | 否 | 免安装，但只能在浏览器页面里输入 |
| [Aksharamukha](https://www.aksharamukha.com/) | 网页 / Python 库 | 多脚本互转（天城文、IAST、ISO、泰文等） | 否（预设固定） | 是（以粘贴文本转换为主） | 免安装，但属转换工具，不是常驻输入法 |
| [Keyman · ITRANS / KaGaPa 语音键盘](https://help.keyman.com/keyboard/itrans_devanagari_sanskrit_vedic) | 系统级键盘 | 天城文 | 否 | 否 | 需安装 Keyman 引擎与键盘包 |
| [Google 输入工具](https://www.google.com/inputtools/) | 浏览器扩展 / 云端输入法 | 天城文（以词库联想为主，面向印地语） | 否 | 否 | 需安装扩展并联网 |

相比之下，梵桥 Setu 的侧重是**在任意程序里顺手打梵语**，而不是“打开一个网页做文本转换”：

- **轻量化**：一个 bat 启动，没有键盘驱动、没有系统级输入法注册，也不联网；资源占用只有一个托盘图标。
- **双输出合一**：同一套键位写罗马字或写天城文，按 `Ctrl+Alt+D` 现场切换，不必在两套工具间搬运文本。
- **灵活可改**：键位不是写死的表单，而是一份可编辑的规则文件；改名、加符号、换一套自己的转写习惯都可以，改完即时生效。
- **连声细节可见**：upadhmanīya（`ḫ` / `ᳶ`）、jihvāmūlīya（`ẖ` / `ᳵ`）这类通常被工具略去的连声写法都能如实写出；天城文模式还会逐键显示连字与半字母的成形过程。
- **反向就地转写**：选中已有天城文或罗马字直接换写，不必复制到别的工具再粘回来；且只产生一次编辑动作，撤销干净。
- **离线与私密**：全部本地运算，选中文本只经剪贴板短暂中转并立即还原，不发送任何内容。

### 四、默认规则的设计

默认键位不沿用任何现成工具的键表，而是按五条对应关系自己排的。规则存在 `rules.json`（由图形界面维护），出厂基线是同目录的 `rules.default.json`。

| 记号 | 引导键 | 覆盖的字母 |
|---|---|---|
| 下加点 | 前置单句点 `.` | ṛ ḷ ṭ ḍ ṇ ṣ ṃ ḥ |
| 上加点 | 前置双句点 `..` | ṅ ṁ |
| 下加其他符号 | 前置单逗号 `,` | r̥ l̥ ḫ ẖ |
| 上加其他符号 | 前置双逗号 `,,` | ñ ś m̐ |
| 长音 | 双写字母 | ā ī ū ē ō |

整套规则只用三层判断：**加的是点还是其他符号**，决定引导键用句点还是逗号；**加在下方还是上方**，决定写一个还是写两个；**同一个字母写两遍**，就是它的长音。

- 引导键可以继续“套”在长音上，前缀不变：`.rr` → ṝ、`.ll` → ḹ（下加点 + 双写），`,rr` → r̥̄、`,ll` → l̥̄（下加其他符号 + 双写）。
- 唯一的例外是这对连声变体：`h` 的加点位置已经被 visarga `ḥ`（`.h`）占掉，于是它们归到“下加其他符号”一组、改用逗号引导——`,h` → ḫ（upadhmanīya）、`,hh` → ẖ（jihvāmūlīya）；jihvāmūlīya 多写一个 `h` 与 upadhmanīya 区分。这层双写只表示“h 的变体”，**不属于长音**。

升级说明：旧版本的 `rules.txt` 会在首次启动时**自动导入** `rules.json`（按文件顺序、同名序列取首次出现），导入后原文件改名为 `rules.txt.legacy` 留档，程序此后不再读取任何 txt 规则文件。出厂基线 `rules.default.json` 供编辑器里的「恢复默认」使用。

本程序在此之上提供的功能：

| 功能 | 内容 |
|---|---|
| 第二种输出 | 同一套键位可直接输出天城文 |
| 吠陀符号 | `,h` → `ḫ`（upadhmanīya，天城文 `ᳶ`）、`,hh` → `ẖ`（jihvāmūlīya，天城文 `ᳵ`） |
| 标点与符号 | avagraha `'` → `ऽ`、daṇḍa `\|` `\|\|` → `।` `॥`、candrabindu `,,m` → `ँ`、天城文数字 `०-९` |
| ISO 15919 补齐 | 按 ISO 15919 的梵语字母表逐项核对（`python -m iast.iso15919_check`），组合符号与 IAST 的下加点写法分开处理 |
| 可编辑性 | 规则是可编辑、可版本管理的纯文本，并附带图形化编辑器与自动备份 |
| 前缀消歧 | `.r` / `.rr`、`,r` / `,rr`、`,h` / `,hh` 这类前缀重叠序列会自动等待下一键，避免误转 |

**前缀消歧不是写死给内置规则的**：引擎每次都按“当前规则集”重新计算谁有资格等待下一键，所以你自己新增或修改的规则同样参与——例如新增 `qq` 与 `qqq` 两条后，输入 `qq` 会先等待，再按第三个键决定走 `qqq`、按空格则冲账为 `qq` 的结果；把 `qqq` 删掉，`qq` 立刻变成立即转换。

唯一保留的边界项是 **ळ（ISO 的 `ḷ`）**：本程序按 IAST 习惯把 `ḷ` 用作 ऌ，而 `ळ` 不在古典梵语字母表内（见于部分吠陀文本与马拉地语），需要时补一条规则即可。

### 五、启动与退出

**启动**：双击项目目录下的 `Start-Setu.bat`。启动后会出现一个控制台窗口、系统托盘（屏幕右下角）中的红色「梵」字图标，并**自动弹出设置面板**，可以直接配置或试打。

- 关掉设置面板只是回到托盘运行状态；**保持控制台窗口开启（可最小化）程序就持续运行，关闭该窗口即终止程序。**
- 控制台每行都同时给出中文与英文：首行是双语定位语，其后的快捷键、输出模式、规则条数等也是中英各一行。
- 不想每次启动都弹窗，把 `config.json` 的 `open_settings_on_start` 设为 `false`。
- 程序有单实例保护：重复启动只提示“已在运行中”，不会叠加（互斥体名为 `Setu_SingleInstance`，同时占用旧名 `IAST_Assistant_SingleInstance`，因此升级期间新旧版本也不会双开）。

也可以用命令行启动（效果相同）：

```powershell
python main.py     # 显示控制台
pythonw main.py    # 静默后台，无控制台窗口（退出需通过托盘菜单）
```

**退出**：关闭控制台窗口、右键托盘图标选 **退出**、或在控制台按 `Ctrl+C`。

### 六、开启 / 停用转换、切换输出模式

转换默认开启，且**每次启动都会自动恢复到开启状态**（不沿用上次退出时的状态）。两种控制方式：

| 方式 | 操作 |
|---|---|
| 全局快捷键 | 按 **`Ctrl+Alt+I`** 在“启用 / 停用”间切换（快捷键可改） |
| 系统托盘菜单 | 右键托盘图标 → 勾选 / 取消 **启用转换** |

停用期间程序完全不碰键盘输入，托盘图标变灰，随时可以再启用。

输出模式（罗马字 / 天城文）是独立的第二个开关，默认罗马字：

| 方式 | 操作 |
|---|---|
| 全局快捷键 | 按 **`Ctrl+Alt+D`** 在“罗马字 / 天城文”间切换 |
| 系统托盘菜单 | 右键托盘图标 → **输出模式** → 选一项 |

模式选择会被记住，下次启动沿用。天城文模式见第九章。

默认情况下这两个热键都会**拦截命中的那个按键**：热键里的字母不会送到前台程序，因此不会触发别的软件的 `Ctrl+Alt+I` / `Ctrl+Alt+D`，也不会在文档里多出字符；`Ctrl`、`Alt` 本身照常传递，`Ctrl+Click`、`Ctrl+滚轮`、`Ctrl+C/V` 都不受影响。该行为可在设置面板关闭。

「选中文本自动转写」是第三个独立开关（默认关闭），默认热键 `Ctrl+Alt+T`，见第十章。

#### 快捷键对照

| 快捷键 Hotkey | 功能 Function | 可修改 Configurable |
|---|---|---|
| `Ctrl+Alt+I` | 启用 / 停用实时键盘转写 | 可（设置面板 → `录制…`） |
| `Ctrl+Alt+D` | 切换输出模式（罗马字 / 天城文） | 可 |
| `Ctrl+Alt+T` | 开关“选中文本自动转写” | 可 |

### 七、转换规则速查

规则来源：项目目录下的 `rules.json`（设计原则见第四章），全部通过设置面板的 **编辑规则…** 图形界面增删改（见第十一章）。**两种输出模式共用这套键位**：罗马字模式直接写出罗马字；天城文模式把解码出的 IAST 文本再转写为天城文（见第九章）。下面小节的顺序就是默认规则文件里的顺序。

#### 1. 下加点（前置句点 `.`）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output | 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|------|------|------|------|------|------|------|------|
| `.r` | ṛ | `.l` | ḷ | `.t` | ṭ | `.d` | ḍ |
| `.n` | ṇ | `.s` | ṣ | `.m` | ṃ | `.h` | ḥ |

#### 2. 下加点 + 长音（前置句点 + 双写）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|------|------|------|------|
| `.rr` | ṝ | `.ll` | ḹ |

#### 3. 上加点（两个前置句点 `..`）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|------|------|------|------|
| `..n` | ṅ | `..m` | ṁ |

#### 4. 下加其他符号（前置逗号 `,`）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|------|------|------|------|
| `,r` | r̥ | `,l` | l̥ |

#### 5. 下加其他符号 + 长音（前置逗号 + 双写）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|------|------|------|------|
| `,rr` | r̥̄ | `,ll` | l̥̄ |

#### 6. 吠陀 h 变体（前置逗号 + h / 双写 h）

`h` 的下加点位置已被 visarga `ḥ`（`.h`）占掉，两个连声变体因此归到“下加其他符号”一组、用逗号引导；jihvāmūlīya 多写一个 `h` 与 upadhmanīya 区分。这层双写**不代表长音**。

| 输入 Input | 输出 Output | 天城文 | 说明 |
|------|------|------|------|
| `,h` | ḫ | ᳶ | upadhmanīya（出现在 प / फ 前） |
| `,hh` | ẖ | ᳵ | jihvāmūlīya（出现在 क / ख 前） |

#### 7. 上加其他符号（两个前置逗号 `,,`）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|---|---|---|---|---|---|
| `,,n` | ñ | `,,s` | ś | `,,m` | m̐ |

#### 8. 长音（双写字母）

| 输入 Input | 输出 Output | 输入 Input | 输出 Output | 输入 Input | 输出 Output | 输入 Input | 输出 Output | 输入 Input | 输出 Output |
|------|------|------|------|------|------|------|------|------|------|
| `aa` | ā | `ii` | ī | `uu` | ū | `ee` | ē | `oo` | ō |

#### 9. 大小写规则

多字母序列中，**第一个字母的大小写决定输出的大小写**（序列中其余字母大小写不限）：

- `Aa` → **Ā**、`aA` → ā
- `.R` → **Ṛ**、`.RR` → **Ṝ**、`,R` → **R̥**
- `..N` → **Ṅ**、`,,S` → **Ś**、`,H` → **Ḫ**、`Aai` → **Ā**i

#### 10. 输入示例

| 键入 | 罗马字输出 | 天城文输出 | 说明 |
|---|---|---|---|
| `sa.mskaara` | saṃskāra | संस्कार | 长音与 anusvāra（`.m`） |
| `k.satriya` | kṣatriya | क्षत्रिय | 下加点 + 隐式连字 |
| `j,,naana` | jñāna | ज्ञान | 两个逗号 + 连字 |
| `.r.si` | ṛṣi | ऋषि | 下加点落在词首 |
| `sa.msk.rta` | saṃskṛta | संस्कृत | 一个词里既有下加点也有上加点 |
| `tapa,hphalam` | tapaḫphalam | तपᳶफलम् | upadhmanīya（`,h`） |
| `du,hhkha` | duẖkha | दुᳵख | jihvāmūlīya（`,hh`） |
| `raama` | rāma | राम | 最简单的词 |

#### 11. 吠陀符号与标点

| 键入 | 罗马字（IAST / ISO） | 天城文 | 说明 |
|---|---|---|---|
| `,h` | ḫ | ᳶ | upadhmanīya（见第 6 条） |
| `,hh` | ẖ | ᳵ | jihvāmūlīya（见第 6 条） |
| `'` | ' | ऽ | avagraha |
| `\|` / `\|\|` | \| / \|\| | । / ॥ | daṇḍa / 双 daṇḍa |
| `,,m` | m̐ | ँ | candrabindu |
| `0`–`9` | 0–9 | ०–९ | 天城文数字 |

#### 12. 天城文模式的显式控制键

输入过程中还可以用几个控制字符微调排版：

| 控制字符 | 作用 |
|---|---|
| `_` | 强制插入 virama（如 `k_s` → क् + ष 分开） |
| `\` | 断开隐式连字（插入 ZWNJ，如 `k\.sa`） |
| `'` | avagraha ऽ |
| `\|` / `\|\|` | daṇḍa । / ॥ |

### 八、ISO 15919 覆盖自检

`python -m iast.iso15919_check` 会逐项检查 ISO 15919 梵语部分的写法是否都能由键位产出，共 67 项字符检查与 18 项大小写检查。它同时是“两套规范是否被混淆”的回归测试：IAST 的 `ṛ ṝ ḷ ḹ ṃ` 与 ISO 的 `r̥ r̥̄ l̥ l̥̄ ṁ` 各自独立验证。

其他自检命令：`python -m iast.devanagari`、`python -m iast.rule_engine`、`python -m iast.rule_store`、`python -m iast.transcribe_check`、`python -m iast.i18n`、`python -m iast.win_ime`、`python -m iast.converter`、`python -m iast.deva_converter`、`python -m iast.inject_guard`。

### 九、天城文输出模式

这是本程序的第二个输出模式：**用罗马字直接打出天城文**。键位仍是 `rules.json` 里的那套方案（`aa`→ā、`.r`→ṛ、`,r`→r̥、`,,s`→ś 等），只是屏幕上写出的是天城文。

#### 1. 打开方式

按 `Ctrl+Alt+D`，或托盘菜单 → **输出模式** → **天城文**，或设置面板里选“天城文”。

#### 2. 排版机制（自动完成）

- **元音附标**：元音跟在辅音后自动变成附标（`ka` → क，`kaa` → का，`ki` → कि）。
- **隐式连字**：辅音簇自动组成连字（`k.sa` → क्ष，`tra` → त्र，`j,,naana` → ज्ञान）。
- **半字母**：需要半字形时自动选用（`sarva` → सर्व）。
- **词尾 virama**：遇到空格、标点、数字时给未接元音的辅音补 virama（`raam` → राम्）。
- **数字与标点**：`0-9` → ०-९，`|` / `||` → । / ॥，`'` → ऽ。

因为整词反复重排，输入过程中会短暂看到未转换的拉丁字符（例如打到 `k` 时显示 क，紧跟待定字母时显示 कa），下一个按键或空格后即变成最终形态。这是“回删替换”式输入法的固有现象，不是错误——也正是它让连字与半字母的成形过程可见。

#### 3. 显式控制键

见第七章第 8 节的表格（`_` 强制 virama、`\` 断开连字等）。

#### 4. 智能回删

在天城文模式下按退格，回退量按显示宽度计算（一个字形簇算一格），不会把连字拆坏。

#### 5. 输入示例

| 键入 | 天城文 |
|---|---|
| `raama` | राम |
| `k.sa` | क्ष |
| `j,,naana` | ज्ञान |
| `sa.mskaara` | संस्कार |
| `raama\|` | राम। |

#### 6. 关于 repha（रेफ）与字形显示

元音之后的 `r` 会自动转写成上标形式的 repha（`dharma` → धर्म），这是天城文排版规则，不需要额外操作。个别字体对 repha 与连字的显示略有差异，属字体问题而非字符错误。

#### 7. 已知限制（天城文模式）

- 词边界只按空格、标点、数字判定；按 Enter 直接换行不会补词尾 virama。
- 富文本编辑器（Word 等）可能把字形簇整体回删，导致替换位置偏移（见第十五章）。
- 吠陀符号 `ᳶ` `ᳵ` 属 Unicode Vedic Extensions 区，部分字体没有字形（显示为方框），字符本身是正确的。

### 十、选中文本自动转写

用鼠标拖选一段文字，松手后本程序把选区**原地换成另一种书写系统**：天城文 → 罗马字，罗马字 → 天城文。功能默认关闭，按 `Ctrl+Alt+T` 开关。

#### 1. 打开方式

`Ctrl+Alt+T`、托盘勾选 **选中文本自动转写**、或设置面板里的同名勾选框（三处状态互通）。

#### 2. 触发条件（防误触）

- 必须是**鼠标拖选**：按住左键拖动 ≥4px 且 ≥80ms；双击、三击、`Shift+方向键` 不算。
- 松手后若仍按着 `Ctrl` / `Alt` / `Shift` / `Win`，会等它们松开再处理。
- 忽略本程序自己的窗口、桌面与任务栏。
- 开启「中文模式下自动暂停转换」时，输入法处于中文模式的这段时间里不会触发（日志记一条“前台 IME 处于中文模式，跳过”），避免误转中文选区。

#### 3. 方向判定与风格

- 方向可选 **自动判定**（选区里天城文码位多于拉丁字母就转罗马字，否则转天城文）、**罗马字 → 天城文**、**天城文 → 罗马字**。
- 罗马字风格可选 **IAST** 或 **ISO 15919**（仅影响天城文 → 罗马字方向）。
- 自动判定不做语言识别：纯英文选区也会按罗马字转成天城文（需要时关掉功能即可）。

#### 4. 剪贴板保护策略

读取选区与写回都走剪贴板：先保存原内容与格式，再注入 `Ctrl+C` 取字，随后**立即还原**。若剪贴板里是图片、文件列表、波形等非文本内容，则本次直接跳过，绝不覆盖。

#### 5. 写回与撤销

写回是**一次性粘贴**（纯文本 → `Ctrl+V` → 立刻还原剪贴板），在目标程序里只产生一个编辑动作，因此**按一次 `Ctrl+Z` 就能整段撤销**。若某个程序禁用粘贴，可在 `config.json` 把 `transcribe_writeback` 改成 `"type"` 退回逐字输入（撤销粒度由目标程序决定）。

#### 6. 已知限制（自动转写）

- 选区必须能被 `Ctrl+C` 复制；只读页面（PDF、网页正文）复制不到就什么都不做。
- 极长选区（>5 万字符）会被拒绝。
- 极少数禁用粘贴的程序需要改用逐字输入模式。

### 十一、设置面板与规则编辑器

#### 1. 设置面板

右键托盘图标 → **打开设置面板**（启动时也会自动弹出），包含：

- **状态区**：显示当前启用状态、输出模式、自动转写状态与快捷键；按钮可启停转换。
- **界面语言**（位于状态区正下方）：`自动（跟随系统）` / `中文` / `English` 下拉。切换后界面**立即重建为所选语言、无需重启**；若所选语言与当前实际语言相同（例如系统本就是中文时选 `中文`），只记录选择、不重建窗口。托盘菜单里的 **界面语言** 子菜单效果相同。
- **规则**：显示当前规则文件 `rules.json` 的路径（只读），右侧 `重新加载规则` 从磁盘重读、`编辑规则…` 打开图形化编辑器。规则完全在界面里维护，不需要打开任何文本文件。
  - 规则同时作用于两种输出模式：规则命中的结果先作为 IAST 文本，在天城文模式下再继续转写为天城文。
- **输出模式**：罗马字 / 天城文 单选，并显示“切换模式快捷键”及其录制按钮。
- **选中文本自动转写**：勾选框、快捷键录制按钮、方向三选一、罗马字风格二选一，以及剪贴板保护策略说明。
- **热键拦截开关**：勾选后，按下启停 / 切模式快捷键时命中的那个按键不会送到前台软件。
- **切换启停 / 切换模式快捷键**：点 `录制…` 后按下想要的组合键（建议含 Ctrl / Alt 修饰）。
- **试打测试框**：开启转换后直接在其中输入，即时验证转换效果。
  - 在本程序自己的窗口里（试打框、规则编辑器对话框），按键不会被“注入”回控件，而是**直接写入当前焦点控件**——因此 `,,n` → `ñ`、`,r` → `r̥` 这类字符都能正常出现（Windows 的按键注入会丢失 U+00A0–U+00F9 区间的字符，`ñ` 正好在区间内）。
  - 试打框字体随输出模式切换：罗马字模式用拉丁字体（`Segoe UI`），天城文模式用天城文字体（`Nirmala UI`）。
- **IME 感知开关**：勾选“中文模式下自动暂停转换”（**默认关闭**）后，检测到前台输入法处于中文模式即**同时暂停实时转换与选中文本自动转写**。检测读的是输入法转换模式里的原生模式位（`IMC_GETCONVERSIONMODE`，取不到时退回 `ImmGetConversionStatus`），不依赖“IME 开启状态”——现代（TSF 系）输入法的开启状态恒报 0，旧逻辑会因此把中文模式误判成英文。
- **关于**：面板底部显示 `梵桥 Setu v1.0 · N 条规则`。
- **启动自检**：每次启动都会注入一个无副作用的探测键，确认全局键盘监听真正生效。若失败，控制台打印 `[严重]` 警告、托盘标题附“（键盘监听不可用！）”、面板顶部显示警告标签。

设置会自动保存到项目目录下的 `config.json`：

| 字段 Field | 默认值 Default | 含义 Meaning |
|---|---|---|
| `language` | `"auto"` | 界面语言：`auto` 跟随系统 UI 语言 / `zh` / `en` |
| `open_settings_on_start` | `true` | 启动后自动弹出设置面板；`false` 则只留托盘图标 |
| `rule_file` | `rules.json` | 当前规则文件路径（由界面维护） |
| `hotkey` / `mode_hotkey` / `transcribe_hotkey` | `ctrl+alt+i` / `ctrl+alt+d` / `ctrl+alt+t` | 三个热键 |
| `hotkey_suppress` | `true` | 命中热键时拦截该按键 |
| `output_mode` | `"iast"` | `iast`（罗马字）/ `devanagari`（天城文） |
| `ime_auto_pause` | `false`（本项目配置里常置 `true`） | 中文模式下暂停转换与自动转写 |
| `auto_transcribe` | `false` | 选中文本自动转写总开关 |
| `transcribe_direction` / `transcribe_style` | `"auto"` / `"iast"` | 转写方向 / 罗马字风格 |
| `transcribe_writeback` | `"paste"` | `paste`：一次性粘贴（单次撤销）；`type`：逐字输入（兜底） |
| `debug` | `true` | 记录 `iast_debug.log` |

#### 2. 转换规则编辑器

在设置面板点 **编辑规则…** 打开「转换规则编辑器」。它直接读写当前生效的那个规则文件，**规则文件仍是唯一数据来源**——编辑器不引入数据库或隐藏状态。

- **列表**：每行一条规则，列为 `序列`、`结果`、`天城文`（结果的预览写法）、`状态`。表格使用拉丁字体（`Segoe UI`）渲染、天城文由系统字体链接补全，这样 ISO 15919 的 `r̥ / l̥ / r̥̄ / l̥̄` 会画出真正的**下加圈**，不会和 IAST 的 `ṛ / ḷ / ṝ / ḹ`（下加点）混淆。
  - `生效`：真正参与转换的那一条（同一序列以**首次出现**者为准）。
  - `重复（与第 N 行结果相同）`：同一序列与结果又写了一遍，两者完全等价。
  - `被覆盖（第 N 行优先）`：同一序列又定义了一次且**结果不同**，第 N 行那条接管，本条不生效。
  - `待定序列`：该序列是另一条更长规则的前缀（如 `.r` 之于 `.rr`），输入后会等待下一按键消歧。
  - 双击某行（或选中后点 **编辑…**）即可修改。
- **按钮**：`新增规则…`、`编辑…`、`删除`、`保存并应用`（写回并立即生效）、`撤销更改`、`重新载入`、`恢复默认`（用出厂基线 `rules.default.json` 覆盖）。
- **搜索框**：按序列或结果过滤列表。
- **待定序列按当前规则实时计算**：新增或删改规则后，“待定序列”标记与消歧行为立刻跟着变，不需要额外设置。
- **安全措施**：保存前自动备份到 `backups/` 目录（`backups/rules.json.bak-年月日-时分秒`，滚动保留 5 份，旧版本散落在根目录的备份会在打开编辑器时自动收进去）；写入用“临时文件 + 原子替换”；若文件被别的程序改过，保存前会提示先重新载入。

### 十二、工作原理

程序被动监听全局键盘（不拦截、不改动未命中的按键），维护一个最近按键缓冲区，每次按键做“后缀最长匹配”。

- **罗马字模式**：命中规则后瞬间发回退键删除原序列并注入罗马字。形如 `.r` 与 `.rr` 的前缀重叠规则会自动等待下一个按键消歧：输入 `.r` 后接着输 `r` 得到 `ṝ`，输空格则得到 `ṛ `。
- **天城文模式**：命中的 IAST 字符合并成“当前词”，每次按键都重新计算整词的天城文写法，并只替换与上一版不同的尾部（最小回删替换），因此元音附标、连字与半字母都是实时成形的；词末遇到空格 / 标点 / 数字时再“定稿”（补词尾 virama）。
- **注入方式**：用 `SendInput` 一次性发出“回删 + Unicode 字符”事件；这些回波会被自己的键盘钩子看见，因此按**键名 + 1.5 秒时间窗**记账吞掉（只吞 `backspace` 这类确实由本程序注入的键），既避免转换回环，又不会误吞用户真实按键。目标若是本程序自己的窗口，则改为直接写入控件。

### 十三、常见问题（FAQ）

**Q1：输入 `aa` 没有转换？**
依次检查：① 是否被停用了（按 `Ctrl+Alt+I`，或看托盘图标是否变灰）；② 打开 `iast_debug.log` 看有没有按键记录——完全没有说明全局钩子没生效（启动时控制台应有 `[严重]` 警告），可尝试以管理员身份运行；③ 日志里若出现“IME 中文模式，跳过转换”，说明输入法在中文模式，切到英文模式即可；④ 目标程序是否以管理员权限运行（管理员窗口收不到模拟按键）。

**Q2：在 Word / 浏览器里替换时位置错乱？**
Word 的自动更正、浏览器语法扩展可能在替换瞬间改写文本，形成竞争。建议在被影响的软件里关掉自动更正，或先在记事本里验证。天城文模式对 Word 的“字形簇整体回删”尤其敏感（见第十五章）。

**Q3：终端里 `r̥` 显示成两个符号？**
这是终端对组合字符（U+0325 下加圈、U+0304 上加横线）的渲染差异，字符本身是正确的，粘到 Word / 浏览器里就正常。

**Q4：`Ctrl+Alt+I` / `Ctrl+Alt+D` 与别的软件冲突？**
在设置面板点对应的 `录制…` 换一个组合键。

**Q5：想修改或扩充规则？**
托盘 → **打开设置面板** → **编辑规则…**：`新增规则…` 填序列与结果（右侧字母按钮可插入特殊字符），双击某条即可修改，`删除` 移除条目，最后点 **保存并应用** 立刻生效（自动备份）。规则全部通过界面维护，不需要、也不建议手工编辑 `rules.json`。

**Q6：配置文件和规则文件丢了怎么办？**
`config.json` 删除后会自动按默认值重建（默认加载项目目录的 `rules.json`、三个热键、罗马字输出）。`rules.json` 丢失时，启动会用随程序附带的 `rules.default.json` 重新建立一份；若连基线也不存在，则生成一个空规则文件并在编辑器里继续添加。旧版本留下的 `rules.txt` 会在首启时自动导入并改名留档。

**Q7：天城文模式下打出的字母“跳来跳去”？**
这是“回删替换”式输入法的固有现象（见第九章）。下一个按键或空格后即变成最终形态。

**Q8：天城文模式下英文单词为什么变成了天城文？**
该模式把任何拉丁字母都视为梵语转写，所以 `hello` 会写成 हेल्लो。需要输入英文时按 `Ctrl+Alt+D` 切回罗马字模式。

**Q9：`k.sa` 写出了 क्ष，但我想让 क् 和 ष 分开显示？**
在两者之间加反斜杠：`k\.sa`（插入 ZWNJ 连字分隔符）。

**Q10：热键会不会影响别的软件？**
默认不会。程序只拦下热键里的那个字母键，所以别的软件收不到该按键；`Ctrl`、`Alt` 照常传递，`Ctrl+Click`、`Ctrl+C/V` 不受影响。若关闭“热键命中时拦截按键”，按键会同时送到前台软件。

**Q11：热键没反应怎么办？**
① 确认其他软件没有用驱动级 / 全局热键 API 抢占同一组合，可换一个组合键（推荐带 `Shift` 或功能键）；② 确认 `iast_debug.log` 里有 `热键触发:` 记录——没有说明按键没到本程序；③ 若日志里没有任何按键记录，见 Q1 的钩子排查步骤。

**Q12：选中文本后没有自动转写？**
① 功能是否开启（`Ctrl+Alt+T` / 托盘勾选 / 设置面板勾选框）；② 是否**拖选**；③ 松手后是否还按着修饰键；④ 输入法是否处于中文模式（此时会主动跳过）；⑤ 打开 `iast_debug.log` 看最后几行定位原因。

**Q13：为什么日志说“剪贴板不可占用”？**
剪贴板里是图片、文件列表等非文本内容时，程序跳过本次转写以免覆盖你的剪贴板。清空剪贴板或复制一段文字后再试。

**Q14：纯英文选区也被转成了天城文？**
这是设计如此：拉丁字母一律按罗马字处理（`hello world` → `हेल्लो wओर्ल्द्`），因为“这是不是梵语”无法可靠判断。需要处理英文时按 `Ctrl+Alt+T` 临时关掉功能。

**Q15：自动转写能撤销吗？**
可以，**按一次 `Ctrl+Z` 就能整段还原**。写回是一次性粘贴，完成后立刻还原你的剪贴板。若某个程序禁用 `Ctrl+V`，把 `transcribe_writeback` 改成 `"type"`。

**Q16：怎么把界面换成英文？**
托盘右键 → **界面语言** → `English`，或在设置面板状态区下方的「界面语言」下拉里选 `English`。切换立即生效并写入 `config.json`；选 `自动（跟随系统）` 时按 Windows 显示语言决定。

**Q17：打字很快时，偶尔有序列没有转换，或者字符顺序被打乱？**
两件事叠在一起：

① **已修复的缺陷**：注入的回删回波原本是“按次数”吞掉的，不看键名。打字很快时，你的下一个真实按键可能先于回波到达，把配额吃掉——于是这个按键被丢弃（该序列就不再转换），而注入的回删反而被当成真实按键。旧日志里确实留下了这类证据（`吞回波: 1`、`吞回波: left ctrl`）。现在改为**按“键名 + 1.5 秒时间窗”记账**，只吞 `backspace` 这类自己注入的键，配额过期自动作废；顺带把 `left ctrl` 这类修饰键别名也认全了。

② **键序的固有限制**：注入的按键只能排在系统输入队列末尾。若你在回调执行的那几毫秒里已经敲下下一个键，系统会先处理你的按键、再处理注入的回删与字符，极端情况下字符顺序会颠倒。本程序已把回调里最耗时的日志写盘挪到注入之后，并把日志开销从每行约 427µs 降到约 10µs（41 倍），窗口因此小了很多；但“已排队的物理按键永远排在注入事件之前”这一点无法在用户态改变。经验上：正常手速（实测中位间隔 166ms，约 17% 的按键快于 50ms）不会遇到，只有连续极快输入时偶见。若追求极致稳定，可把 `config.json` 的 `debug` 设为 `false` 进一步减负。这一条的来龙去脉（现象 / 原因 / 处理 / 仍未解决的边界）见 **第十六章第 1 条**。



### 十四、文件清单

| 文件 File | 说明 Description |
|------|------|
| `Start-Setu.bat` | 双击启动（纯英文 ASCII，避免 cmd 代码页乱码）；关闭其窗口即退出 |
| `README.md` | 本手册（中文 + English 双语对照） |
| `main.py` | 程序入口（装配、键盘钩子、输出模式调度、自动转写接线、语言切换、单实例保护） |
| `rules.json` | 规则文件（两种模式共用，由图形界面维护） |
| `rules.default.json` | 规则文件的出厂基线（供「恢复默认」与首次建立使用） |
| `backups/rules.json.bak-时间戳` | 规则编辑器每次保存前自动生成的备份，滚动保留 5 份（独立目录，不散落在根目录） |
| `rules.txt.legacy` | 旧版本的 txt 规则文件，升级时自动改名留档（程序不再读取） |
| `config.json` | 用户配置（首次运行自动生成） |
| `.gitignore` | 忽略运行时文件（`config.json`、日志、备份与临时文件） |
| `iast_debug.log` | 调试日志（记录每次按键、匹配与注入动作，用于排查问题） |
| `requirements.txt` | Python 依赖清单（keyboard / pystray / Pillow） |
| `iast/i18n.py` | 中英双语文案表与语言解析（含自检 `python -m iast.i18n`） |
| `iast/devanagari.py` | 罗马字 → 天城文渲染引擎（元音附标、连字、数字、标点；含 `to_devanagari_text`） |
| `iast/devanagari_reverse.py` | 天城文 → 罗马字（可选 IAST / ISO 15919 风格） |
| `iast/deva_converter.py` | 天城文模式的按键状态机（整词重排版 + 最小回删 + 智能退格） |
| `iast/converter.py` | 罗马字模式的按键状态机 |
| `iast/rule_engine.py` | 规则解析与后缀匹配引擎 |
| `iast/rule_store.py` | 规则文件的文档模型（解析 / 校验 / 增删改 / 备份 / 原子写回） |
| `iast/rules_ui.py` | 「转换规则编辑器」图形界面 |
| `iast/settings_ui.py` | 设置面板 |
| `iast/transcribe.py` | 选中文本自动转写编排（读选区 → 判方向 → 转换 → 写回） |
| `iast/mouse_watch.py` | 左键拖选轮询线程（仅功能开启时存在） |
| `iast/clipboard.py` | 剪贴板读写 + 非文本格式保护 |
| `iast/inserter.py` | SendInput 回删 + Unicode 注入 |
| `iast/inject_guard.py` | 注入回波守卫（按键名 + 时间窗记账，含自检） |
| `iast/win_ime.py` | 前台输入法中 / 英模式检测（含自检） |
| `iast/hotkey.py` | 热键字符串解析与匹配规则 |
| `iast/tray.py` | 系统托盘（启停、输出模式、自动转写、方向、风格、写回、语言、设置、规则编辑器、退出） |
| `iast/config.py` | `config.json` 读写 |
| `iast/iso15919_check.py` | ISO 15919（梵语部分）覆盖自检 |
| `iast/transcribe_check.py` | 自动转写纯函数自检 |
| `web/index.html` | 网页试用页（古印度风格扁平化设计，中英双语切换） |
| `web/ai-log.html` | AI 协作日志页：五轮主要功能的迭代记录——要解决的问题、怎么做的、人工判断与验收（中英双语） |
| `web/styles.css` | 试用页样式 |
| `web/js/devanagari.js`、`reverse.js`、`engine.js` | 前端引擎：罗马字 ↔ 天城文双向转换、规则引擎与两套按键状态机（桌面版算法的 JS 移植） |
| `web/js/rules-data.js`、`i18n.js`、`app.js` | 默认规则数据、中英文案、页面交互 |
| `web/test/` | 前端测试：与桌面版逐字符比对的一致性向量（含双向转换，`parity.test.js`）、无浏览器冒烟测试、页面静态检查；改动规则后跑 `python web/test/gen_vectors.py` 即可重生成 `rules-data.js` 与向量 |

### 十五、已知限制

- 仅适配 Windows；以管理员权限运行的程序（部分 IDE、任务管理器）收不到注入，需以管理员身份运行本程序。
- 少数新式应用（如 Win11 新版记事本）可能探测不到输入法模式，此时会照常转换，可手动停用。
- 部分终端对组合字符显示不佳（见 Q3）。
- 天城文模式依赖编辑器“逐字回删”的行为：若目标程序把字形簇整体回删（Word 等富文本编辑器常见），替换位置可能偏移；出现错位时按一次 `Ctrl+Z` 撤销后重新输入即可。
- 吠陀符号 `ᳵ` / `ᳶ` 需要支持 Vedic Extensions 的字体才能显示。
- 热键默认只拦截命中的那个按键；若某个软件用驱动级热键抢占同一组合，仍需换组合键。用 AltGr（右 Alt）输入欧洲字符时，含 `Ctrl+Alt` 的组合可能被判为热键。
- 自动转写依赖剪贴板读取选区：非文本剪贴板会跳过，只读页面复制不到就什么都不做；只认拖选，且不做语言识别。
- 界面语言只有中文 / English；`auto` 只看 Windows 显示语言，不看输入法或区域格式。
- 连续极快输入时，注入的按键只能排在系统输入队列末尾，个别字符的顺序可能颠倒；正常手速下不会遇到（详见 Q16）。

### 十六、真实用户反馈及改进

下面三条是反馈最多的问题。每条按“现象 → 查到的原因 → 现在的处理 → 仍未解决的边界”写，方便对照自己遇到的情况；技术细节另见第十一章、第十五章与 FAQ 的 Q17。

#### 1. 组合快捷键与其他软件冲突

**现象**：`Ctrl+Alt+I` 这类组合被别的软件占用，按下后两边同时响应；或者反过来，本程序抢走了其他软件的同名快捷键。

**原因**：用 `keyboard.add_hotkey(suppress=True)` 这类方式注册热键时，抑制粒度太粗——它只能把整个组合一起抑制，既容易与别的软件的同名组合互相干扰，也会让热键里的字母漏进前台程序。

**处理**：现在用自己实现的热键匹配 + 单一 `suppress=True` 阻断钩子，**只拦截命中的那一个按键**：`Ctrl`、`Alt` 本身照常传递，`Ctrl+Click`、`Ctrl+滚轮`、`Ctrl+C` / `Ctrl+V` 都不受影响。三个热键（`Ctrl+Alt+I` 启停、`Ctrl+Alt+D` 输出模式、`Ctrl+Alt+T` 自动转写）都能在设置面板里用 `录制…` 换成别的组合；若别的软件更需要这个组合，也可以在设置面板关掉 `热键命中时拦截按键`，让两边同时收到。

**仍未解决**：以管理员权限运行的程序收不到注入（需要对等权限运行本程序）；少数独占键盘钩子或全屏独占的程序（部分游戏、远程桌面）可能先一步吃掉按键，此时改用托盘菜单或改键更稳妥。

#### 2. 快速输入时不总是转写

**现象**：手速快的时候（尤其是连着敲一个长词），个别序列没有转换，或者已经转出来的字符顺序乱了。

**原因**：两件事叠在一起。① 旧版本吞掉“自己注入的回删”时是**按次数**记账、不看键名：你紧接的真实按键可能先于回波到达并把配额吃掉，于是这个按键被丢弃、该序列不再转换，注入的回删反而被当成真实按键（旧日志里留下了 `吞回波: 1`、`吞回波: left ctrl` 这类证据）。② 注入的按键只能排到系统输入队列末尾：在回调执行的那几毫秒里你已经按下的键，一定先于注入的“回删 + 字符”被处理。

**处理**：回环保护改成**按键名 + 1.5 秒时效**记账（`iast/inject_guard.py`，只吞 `backspace` 这类确实由本程序注入的键，配额过期自动作废），并把 `left ctrl` 这类修饰键别名认全；同时把回调里最耗时的日志写盘挪到注入之后，日志开销从每行约 427 µs 降到约 10 µs（41 倍），竞争窗口因此小了很多。

**仍未解决**：注入事件排不到队列前面，这一点在用户态无法改变。实测正常手速（中位间隔 166 ms，约 17% 的按键快于 50 ms）不会遇到，只有持续极快输入时偶见；追求极致稳定可把 `config.json` 的 `debug` 设为 `false`。另外，`.r` 与 `.rr`、`,h` 与 `,hh` 这类“可能还有更长规则”的序列本来就会主动等下一键再决定，属于设计行为，不是漏转。

#### 3. 与中文输入法冲突

**现象**：中文输入法处于中文状态时，正在组字的拼音被打断、候选词消失，或者转换把组字内容切碎。

**原因**：程序只看按键序列、不看输入法状态；中文输入法组字时那几个字母本是拼音，却被当成转写序列处理。

**处理**：新增 IME 感知开关（设置面板 → `中文模式下自动暂停转换（IME 感知）`，**默认关闭**）：通过 `IMC_GETCONVERSIONMODE` 的原生位读取输入法状态，取不到时退回 `ImmGetConversionStatus`；该状态同时作用于实时转换与「选中文本自动转写」。开发中还纠正过一次误判——`IMC_GETOPENMODE` 对 TSF 输入法永远返回 0，早先拿它做否决条件会漏判，现已不再采用。

**仍未解决**：少数新式应用无法被探测输入法状态，此时仍会照常转换，需要手动用 `Ctrl+Alt+I` 停用（或打开上面的开关）。

### 十七、致谢与来源

- **编写协助**：本程序的代码与文档在 **DeepSeek-V41-Flash** 模型与 **DeepSeek Harness** 的协助下编写与迭代；需求取舍、规则内容与验收标准由作者人工确认。
- **第三方库**：`keyboard`、`pystray`、`Pillow`；界面仅使用 Python 标准库 Tkinter。
- **字体**：`Nirmala UI`（天城文渲染与预览）、`Segoe UI`（罗马字 / ISO 文本）、`Microsoft YaHei UI`（中文界面）。

---

## English

### 1. What this is

梵桥 Setu is a lightweight Sanskrit input assistant that stays out of the way on Windows. You keep your keyboard in English (Latin) mode; it converts the letter sequences you type into **Roman transliteration** (either the IAST or the ISO 15919 convention) or **Devanagari**, straight into whatever program you are using — Word, a browser, VS Code, a terminal.

Two design choices define it:

- **It never takes over your input method.** No keyboard layout, no driver: the program listens passively and replaces only the sequences that match a rule. Everything else passes through untouched, so `hello` stays `hello` and your Chinese IME keeps working.
- **The rules are maintained in the GUI.** Every key combination lives in `rules.json` and is edited with the built-in **rule editor**; saving applies immediately, and no text file or rule syntax has to be touched by hand.

| Output mode | You type | You get |
|---|---|---|
| Roman (default) | `aa` / `.r` / `,r` | `ā` / `ṛ` / `r̥` |
| Devanagari | `raama` / `k.sa` / `j,,naana` | राम / क्ष / ज्ञान |

Both modes share the same key layout; press `Ctrl+Alt+D` to switch at any time.

> **Try it on the web**: no install needed — the browser demo is hosted separately from the `setu-web` repository (the address is on that repository's page), where you can type, convert existing text and edit rules on the very same rules and rendering algorithms (see chapter 14).

### 2. Highlights

- **Zero interference**: no input-method takeover and no keyboard layout. Apart from the single hotkey key that is swallowed, every keystroke reaches your app untouched; only sequences that match a conversion rule are rewritten in place (a spelling such as `hello`, which matches no rule, is left alone).
- **Two outputs, two conventions**: the same key layout writes Roman transliteration or Devanagari, and Roman output comes in both IAST and ISO 15919 (including the combining forms `r̥` `l̥` `r̥̄` `l̥̄`).
- **Sandhi detail visible**: fine sandhi spellings such as upadhmanīya (`ḫ` / Devanagari `ᳶ`) and jihvāmūlīya (`ẖ` / `ᳵ`) — the word-final visarga variants before p/ph and k/kh, on the keys `,h` / `,hh` (chapter 7, section 6) — are written exactly as they are; Devanagari mode also re-lays out the whole word on every key press, so dependent vowel signs, conjuncts, half letters and the word-final virama take shape live, and the ISO combining forms stay distinct from the IAST spellings.
- **Complete Unicode cover**: dots below, macrons, dots above, rings below, candrabindu, avagraha, daṇḍa, the Vedic signs `ᳶ` `ᳵ` and Devanagari digits `०-९` are all on the key map — no code points to memorise.
- **In-place reverse transliteration**: drag-select Devanagari or Roman text in any program and it is rewritten in the other writing system on release (one paste, so a single `Ctrl+Z` undoes it).
- **Rules you can change**: `rules.json` is the single source of truth; the built-in **rule editor** adds, changes and deletes rules, previews the Devanagari, applies the change immediately and keeps rolling backups (in `backups/`, five copies, so the project folder stays tidy).
- **Lightweight and offline**: pure Python + Tkinter, with only `keyboard`, `pystray` and `Pillow`; no network, no account, no text ever leaves the machine.
- **Coexists with Chinese IMEs**: with the optional IME awareness enabled, conversion pauses automatically whenever the foreground input method is in Chinese mode, so your typing is never disturbed (**this switch is off by default** and has to be ticked in the settings panel).

### 3. How it compares with similar tools

The table below is compiled from public documentation (checked December 2026); all of these tools keep evolving, so consult their own docs for the current state:

| Tool | Form | Output | Editable rules | Reverse transliteration | Installation |
|---|---|---|---|---|---|
| **梵桥 Setu** | A small resident Windows helper | Roman (IAST / ISO 15919) + Devanagari, into any program | Yes (graphical editor, stored in `rules.json`) | Yes (drag-select) | None (no driver, no keyboard layout) |
| [Abkai's Online Keyboard: IAST](https://abkai.net/en/online-keyboard/online-keyboard-iast/) | Web page | Roman only (IAST, ISO 15919 …); the page states explicitly that it does not produce Devanagari | No | No | None, but you can only type inside the browser page |
| [Aksharamukha](https://www.aksharamukha.com/) | Web app / Python library | Many scripts interconverted (Devanagari, IAST, ISO, Thai …) | No (fixed presets) | Yes (primarily paste-and-convert) | None, but a converter rather than a resident input method |
| [Keyman · ITRANS / KaGaPa phonetic keyboards](https://help.keyman.com/keyboard/itrans_devanagari_sanskrit_vedic) | System-level keyboard | Devanagari | No | No | Keyman engine plus the keyboard package |
| [Google Input Tools](https://www.google.com/inputtools/) | Browser extension / cloud IME | Devanagari, suggestion-driven and aimed mainly at Hindi | No | No | Extension plus a network connection |

梵桥 Setu therefore aims at a different job: **typing Sanskrit wherever you already work**, rather than opening a web page to convert text.

- **Lightweight**: one bat file to start; no keyboard driver, no system IME registration, no network — the only footprint is a tray icon.
- **Both outputs in one**: the same keys write Roman or Devanagari, switched live with `Ctrl+Alt+D`, so nothing has to be shuttled between two tools.
- **Flexible**: the key map is not a hard-coded table but an editable text file; rename keys, add symbols or adopt your own transliteration habits, and the change applies at once.
- **Sandhi detail visible**: sandhi spellings that other tools usually drop — upadhmanīya (`ḫ` / `ᳶ`), jihvāmūlīya (`ẖ` / `ᳵ`) — are written faithfully; Devanagari mode also shows how a conjunct or a half letter forms as you type.
- **Reverse transliteration in place**: select existing Devanagari or Roman text and rewrite it directly — no copy, no second tool, and only one editing action, so undo stays clean.
- **Offline and private**: everything runs locally; a selection passes through the clipboard only briefly and is restored immediately, and nothing is ever transmitted.

### 4. How the default rules are designed

The default key map does not reproduce any existing tool's key table: it is laid out from five correspondences of its own. The rules live in `rules.json` (maintained through the GUI); the factory baseline is `rules.default.json` beside it.

| Mark | Leading key | Letters |
|---|---|---|
| dot below | one leading period `.` | ṛ ḷ ṭ ḍ ṇ ṣ ṃ ḥ |
| dot above | two leading periods `..` | ṅ ṁ |
| other mark below | one leading comma `,` | r̥ l̥ ḫ ẖ |
| other mark above | two leading commas `,,` | ñ ś m̐ |
| length | the letter written twice | ā ī ū ē ō |

Three judgements do all the work: **a dot or some other mark** decides period versus comma; **below or above** decides one key versus two; and **a letter written twice** gives its long form.

- The leading keys stack on top of length with the prefix unchanged: `.rr` → ṝ, `.ll` → ḹ (dot below + doubling) and `,rr` → r̥̄, `,ll` → l̥̄ (other mark below + doubling).
- The one exception is this pair of sandhi variants: `h` already spends its dot-below slot on the visarga ḥ (`.h`), so they join the “other mark below” group and take a comma — `,h` → ḫ (upadhmanīya) and `,hh` → ẖ (jihvāmūlīya), where jihvāmūlīya doubles the `h` to keep the two apart. There the doubling marks an h-variant and **has nothing to do with length**.

Upgrading: an old `rules.txt` is **imported automatically** into `rules.json` on the first start (in file order, first occurrence of a sequence winning); the original is then renamed to `rules.txt.legacy` for the record, and no txt rule file is read after that. The factory baseline ships as `rules.default.json` and is what “Restore defaults” uses.

On top of this design the program adds:

| Addition | What it is |
|---|---|
| A second output | The same keys can emit Devanagari |
| Vedic signs | `,h` → `ḫ` (upadhmanīya, Devanagari `ᳶ`), `,hh` → `ẖ` (jihvāmūlīya, Devanagari `ᳵ`) |
| Punctuation and signs | avagraha `'` → `ऽ`, daṇḍa `\|` `\|\|` → `।` `॥`, candrabindu `,,m` → `ँ`, Devanagari digits `०-९` |
| ISO 15919 coverage | The Sanskrit subset of ISO 15919 is checked item by item (`python -m iast.iso15919_check`); combining forms are handled separately from the IAST dot-below spellings |
| Editability | The rules became an editable, version-controllable text file with a graphical editor and automatic backups |
| Prefix disambiguation | Overlapping prefixes such as `.r` / `.rr`, `,r` / `,rr` and `,h` / `,hh` wait for one more key instead of converting too early |

**Prefix disambiguation is computed from the current rule set**, not hard-coded for the built-in rules: any rule you add or edit takes part at once. Add `qq` and `qqq` and typing `qq` waits for one more key (a third `q` uses `qqq`, a space flushes `qq`'s result); delete `qqq` and `qq` converts immediately again.

One boundary case is documented deliberately: **ळ (ISO `ḷ`)**. Following IAST custom this program uses `ḷ` for ऌ, while `ळ` is outside the classical Sanskrit alphabet (it occurs in some Vedic texts and in Marathi), so add a rule if you need it.

### 5. Starting and quitting

**Starting**: double-click `Start-Setu.bat`. A console window appears, a red 梵 icon appears in the system tray, and the **settings panel opens automatically** so you can configure the program or try it out right away.

- Closing the settings panel only returns the program to the tray; **the console window must stay open (it may be minimised) for the program to keep running, and closing it quits the program.**
- Every console line is bilingual: the first line is the bilingual tagline, and the hotkeys, output mode and rule count that follow each appear once in Chinese and once in English.
- To suppress the popup, set `open_settings_on_start` to `false` in `config.json`.
- The program is single-instance protected: a second start only reports “already running”. The mutex is `Setu_SingleInstance`, and the legacy name `IAST_Assistant_SingleInstance` is held as well, so an old and a new version cannot run side by side during an upgrade.

You can also start it from the command line (same result):

```powershell
python main.py     # shows the console
pythonw main.py    # silent background, no console window (quit via the tray menu)
```

**Quitting**: close the console window, right-click the tray icon and choose **Quit**, or press `Ctrl+C` in the console.

### 6. Enabling / pausing conversion, switching output mode

Conversion is on by default and **every start restores it to the enabled state** (the paused state from the previous exit is not carried over). Two ways to control it:

| Method | Action |
|---|---|
| Global hotkey | Press **`Ctrl+Alt+I`** to toggle enabled / paused (rebindable) |
| Tray menu | Right-click the tray icon → check / uncheck **Enable conversion** |

While paused the program does not touch keyboard input at all, the tray icon turns grey, and you can re-enable it at any time.

The output mode (Roman / Devanagari) is a second, independent switch; the default is Roman:

| Method | Action |
|---|---|
| Global hotkey | Press **`Ctrl+Alt+D`** to toggle Roman / Devanagari |
| Tray menu | Right-click the tray icon → **Output mode** → pick an entry |

The choice is remembered for the next start. Devanagari mode is described in chapter 9.

By default both hotkeys **intercept the key that fires them**: the letter never reaches the foreground application, so it cannot trigger another program's `Ctrl+Alt+I` / `Ctrl+Alt+D` and no stray character is left in the document. `Ctrl` and `Alt` themselves still pass through, so `Ctrl+Click`, `Ctrl+mouse wheel` and `Ctrl+C/V` are unaffected. This behaviour can be switched off in the settings panel.

“Auto-transcribe selection” is a third, independent switch (off by default) with the default hotkey `Ctrl+Alt+T`; see chapter 10.

#### Hotkey reference

| Hotkey | Function | Configurable |
|---|---|---|
| `Ctrl+Alt+I` | Enable / pause real-time keyboard transliteration | Yes (settings panel → `Record…`) |
| `Ctrl+Alt+D` | Switch output mode (Roman / Devanagari) | Yes |
| `Ctrl+Alt+T` | Turn “Auto-transcribe selection” on / off | Yes |

### 7. Conversion rules at a glance

The rules live in `rules.json` in the project directory (design: chapter 4) and are added, changed and deleted through **Edit rules…** in the settings panel (chapter 11). **Both output modes share this key layout**: Roman mode writes the Roman letters directly, while Devanagari mode takes the decoded IAST text and transliterates it further into Devanagari (chapter 9). The sections below follow the order of the default rule file.

#### 1. Dots below (leading period `.`)

| Input | Output | Input | Output | Input | Output | Input | Output |
|------|------|------|------|------|------|------|------|
| `.r` | ṛ | `.l` | ḷ | `.t` | ṭ | `.d` | ḍ |
| `.n` | ṇ | `.s` | ṣ | `.m` | ṃ | `.h` | ḥ |

#### 2. Dots below plus length (leading period + doubling)

| Input | Output | Input | Output |
|------|------|------|------|
| `.rr` | ṝ | `.ll` | ḹ |

#### 3. Dots above (two leading periods `..`)

| Input | Output | Input | Output |
|------|------|------|------|
| `..n` | ṅ | `..m` | ṁ |

#### 4. Other marks below (leading comma `,`)

| Input | Output | Input | Output |
|------|------|------|------|
| `,r` | r̥ | `,l` | l̥ |

#### 5. Other marks below plus length (leading comma + doubling)

| Input | Output | Input | Output |
|------|------|------|------|
| `,rr` | r̥̄ | `,ll` | l̥̄ |

#### 6. Vedic h-variants (leading comma + h / doubled h)

`h` already spends its dot-below slot on the visarga ḥ (`.h`), so the two sandhi variants join the “other mark below” group and take a comma; jihvāmūlīya doubles the `h` to keep the two apart. This doubling is **not** length.

| Input | Output | Devanagari | Notes |
|------|------|------|------|
| `,h` | ḫ | ᳶ | upadhmanīya (before प / फ) |
| `,hh` | ẖ | ᳵ | jihvāmūlīya (before क / ख) |

#### 7. Other marks above (two leading commas `,,`)

| Input | Output | Input | Output | Input | Output |
|------|------|------|------|------|------|
| `,,n` | ñ | `,,s` | ś | `,,m` | m̐ |

#### 8. Long vowels (doubled letters)

| Input | Output | Input | Output | Input | Output | Input | Output | Input | Output |
|------|------|------|------|------|------|------|------|------|------|
| `aa` | ā | `ii` | ī | `uu` | ū | `ee` | ē | `oo` | ō |

#### 9. Capitalisation

In a multi-letter sequence, **the case of the first letter decides the case of the result** (the remaining letters may be in any case):

- `Aa` → **Ā**, `aA` → ā
- `.R` → **Ṛ**, `.RR` → **Ṝ**, `,R` → **R̥**
- `..N` → **Ṅ**, `,,S` → **Ś**, `,H` → **Ḫ**, `Aai` → **Ā**i

#### 10. Worked examples

| You type | Roman output | Devanagari output | What it shows |
|---|---|---|---|
| `sa.mskaara` | saṃskāra | संस्कार | long vowels and anusvāra (`.m`) |
| `k.satriya` | kṣatriya | क्षत्रिय | dot below plus an implicit conjunct |
| `j,,naana` | jñāna | ज्ञान | two commas plus a conjunct |
| `.r.si` | ṛṣi | ऋषि | a dot-below letter at the start of a word |
| `sa.msk.rta` | saṃskṛta | संस्कृत | both mark groups inside one word |
| `tapa,hphalam` | tapaḫphalam | तपᳶफलम् | upadhmanīya (`,h`) |
| `du,hhkha` | duẖkha | दुᳵख | jihvāmūlīya (`,hh`) |
| `raama` | rāma | राम | the simplest word |

#### 11. Vedic signs and punctuation

| You type | Roman (IAST / ISO) | Devanagari | Notes |
|---|---|---|---|
| `,h` | ḫ | ᳶ | upadhmanīya (see 6) |
| `,hh` | ẖ | ᳵ | jihvāmūlīya (see 6) |
| `'` | ' | ऽ | avagraha |
| `\|` / `\|\|` | \| / \|\| | । / ॥ | daṇḍa / double daṇḍa |
| `,,m` | m̐ | ँ | candrabindu |
| `0`–`9` | 0–9 | ०–९ | Devanagari digits |

#### 12. Explicit control keys in Devanagari mode

A few control characters let you fine-tune the layout while typing:

| Control character | Effect |
|---|---|
| `_` | force a virama (`k_s` → क् + ष separately) |
| `\` | break an implicit conjunct (inserts a ZWNJ, e.g. `k\.sa`) |
| `'` | avagraha ऽ |
| `\|` / `\|\|` | daṇḍa । / ॥ |

### 8. ISO 15919 coverage self-check

`python -m iast.iso15919_check` verifies item by item that every Sanskrit letter of ISO 15919 can be produced from the key map — 67 character checks plus 18 capitalisation checks. It doubles as the regression test that keeps the two conventions apart: the IAST forms `ṛ ṝ ḷ ḹ ṃ` and the ISO forms `r̥ r̥̄ l̥ l̥̄ ṁ` are validated independently.

Other self-checks: `python -m iast.devanagari`, `python -m iast.rule_engine`, `python -m iast.rule_store`, `python -m iast.transcribe_check`, `python -m iast.i18n`, `python -m iast.win_ime`, `python -m iast.converter`, `python -m iast.deva_converter`, `python -m iast.inject_guard`.

### 9. Devanagari output mode

This is the program's second output mode: **type Devanagari directly with the Roman keys**. The key layout is still the one in `rules.json` (`aa`→ā, `.r`→ṛ, `,r`→r̥, `,,s`→ś and so on); only what appears on screen is Devanagari.

#### 1. Switching

Press `Ctrl+Alt+D`, or use the tray menu → **Output mode** → **Devanagari**, or pick “Devanagari” in the settings panel.

#### 2. Layout (handled for you)

- **Dependent vowel signs**: a vowel after a consonant becomes a sign (`ka` → क, `kaa` → का, `ki` → कि).
- **Implicit conjuncts**: consonant clusters form ligatures (`k.sa` → क्ष, `tra` → त्र, `j,,naana` → ज्ञान).
- **Half letters**: half forms are chosen automatically when needed (`sarva` → सर्व).
- **Word-final virama**: at a space, punctuation mark or digit, consonants without a vowel receive a virama (`raam` → राम्).
- **Digits and punctuation**: `0-9` → ०-९, `|` / `||` → । / ॥, `'` → ऽ.

Because the whole word is re-laid out repeatedly, you briefly see unconverted Latin characters while typing (for example क while you have typed `k`, or कa while a pending letter waits); the next key press or space turns it into the final form. This is inherent to delete-and-replace input methods — and it is exactly what makes the formation of conjuncts visible.

#### 3. Explicit control keys

See the table in chapter 7, section 8 (`_` forces a virama, `\` breaks a conjunct, and so on).

#### 4. Smart backspace

In Devanagari mode, Backspace steps back by displayed width — one glyph cluster counts as one character — so a ligature is never broken apart.

#### 5. Examples

| You type | Devanagari |
|---|---|
| `raama` | राम |
| `k.sa` | क्ष |
| `j,,naana` | ज्ञान |
| `sa.mskaara` | संस्कार |
| `raama\|` | राम। |

#### 6. About repha and glyph rendering

An `r` after a vowel is automatically written as the superscript repha (`dharma` → धर्म), which is simply the Devanagari layout rule and needs no special action. Individual fonts differ slightly in how they draw repha and conjuncts; that is a font matter, not a wrong character.

#### 7. Known limitations (Devanagari mode)

- Word boundaries are decided by spaces, punctuation and digits only; pressing Enter to break the line adds no word-final virama.
- Rich-text editors (Word and others) may delete a whole glyph cluster at once, which can shift the replacement position (chapter 15).
- The Vedic signs `ᳶ` `ᳵ` belong to Unicode's Vedic Extensions block; some fonts have no glyphs for them (they show as boxes) although the characters themselves are correct.

### 10. Auto-transcribe the selection

Drag-select a piece of text, and on release the program **rewrites the selection in the other writing system**: Devanagari → Roman, or Roman → Devanagari. The feature is off by default; toggle it with `Ctrl+Alt+T`.

#### 1. Turning it on

`Ctrl+Alt+T`, the tray item **Auto-transcribe selection**, or the checkbox of the same name in the settings panel (the three stay in sync).

#### 2. When it triggers (mis-fire protection)

- It must be a **mouse drag**: the left button held for at least 4 px and 80 ms; double clicks, triple clicks and `Shift+arrow` selections do not count.
- If `Ctrl` / `Alt` / `Shift` / `Win` is still held after release, the program waits for it to be let go.
- The program's own windows, the desktop and the taskbar are ignored.
- With “pause conversion in Chinese mode” enabled, nothing is triggered while the IME is in Chinese mode (the log records “前台 IME 处于中文模式，跳过”), so Chinese selections are not converted by accident.

#### 3. Direction and style

- Direction can be **Auto-detect** (more Devanagari code points → Roman, otherwise → Devanagari), **Roman → Devanagari** or **Devanagari → Roman**.
- Roman style can be **IAST** or **ISO 15919** (this only affects the Devanagari → Roman direction).
- Auto-detection does no language detection: a purely English selection is also converted to Devanagari as Roman (turn the feature off when you need to work in English).

#### 4. Clipboard protection

Reading the selection and writing back both use the clipboard: the previous content and formats are saved, `Ctrl+C` is injected, the text is read, and the clipboard is **restored immediately**. If the clipboard holds an image, a file list or a waveform, this run is skipped so that nothing is ever overwritten.

#### 5. Writing back, and undo

Write-back is a **single paste** (plain text → `Ctrl+V` → the clipboard is restored right away), so the target program records one editing action and **one `Ctrl+Z` undoes the whole change**. If some program forbids pasting, set `transcribe_writeback` to `"type"` in `config.json` to fall back to character-by-character typing (the undo granularity then depends on the target program).

#### 6. Known limitations (auto-transcribe)

- The selection must be copyable with `Ctrl+C`; on read-only pages (PDFs, web page body text) nothing happens because the copy fails.
- Very long selections (over 50,000 characters) are rejected.
- The few programs that forbid pasting need the typing fallback.

### 11. Settings panel and rule editor

#### 1. Settings panel

Right-click the tray icon → **Open settings panel** (it also opens automatically at startup). It contains:

- **Status area**: the current enabled state, output mode, auto-transcribe state and hotkeys; the button toggles conversion.
- **Language** (directly under the status area): the `Auto (system)` / `中文` / `English` drop-down. The interface is **rebuilt in the chosen language immediately, with no restart**; if the chosen language resolves to the one already in use (for example picking `中文` on a Chinese system), the choice is only recorded and no window is rebuilt. The **Language** submenu in the tray does the same.
- **Rules**: shows the path of the current `rules.json` (read-only), with **Reload rules** to re-read it from disk and **Edit rules…** to open the graphical editor. Rules are maintained entirely in the GUI; there is no text file to open.
  - Rules affect both output modes: the matched result is first treated as IAST text and, in Devanagari mode, transliterated onward.
- **Output mode**: Roman / Devanagari radio buttons, plus the “switch-mode hotkey” and its record button.
- **Auto-transcribe selection**: checkbox, hotkey record button, the three-way direction choice, the two-way style choice, and a note on the clipboard policy.
- **Hotkey interception switch**: when checked, the key that fires the enable/disable or switch-mode hotkey is not delivered to the foreground application.
- **Enable/disable hotkey and switch-mode hotkey**: click `Record…` and press the combination you want (including Ctrl/Alt modifiers is recommended).
- **Trial typing box**: with conversion enabled, type in it to see the result immediately.
  - In the program's own windows (the trial box, rule-editor dialogs) the keys are not “injected” back into the widget — the conversion is **written straight into the focused widget**, so characters such as `,,n` → `ñ` and `,r` → `r̥` always appear (Windows key injection silently drops U+00A0–U+00F9, which includes `ñ`).
  - The trial box font follows the output mode: a Latin font (`Segoe UI`) in Roman mode, a Devanagari font (`Nirmala UI`) in Devanagari mode.
- **IME awareness switch**: with “pause conversion in Chinese mode” checked (**off by default**), the program **pauses both real-time conversion and auto-transcription** as soon as the foreground IME is detected to be in Chinese mode. Detection reads the native-mode bit of the IME conversion mode (`IMC_GETCONVERSIONMODE`, falling back to `ImmGetConversionStatus`) instead of the IME “open state” — modern TSF input methods always report that as 0, which used to make the program mistake Chinese mode for English.
- **About**: the bottom of the panel shows `梵桥 Setu v1.0 · N rules`.
- **Startup self-check**: every start injects a harmless probe key to confirm that the global keyboard listener really works. If it fails, the console prints a `[FATAL]` warning, the tray title gains “(keyboard hook unavailable!)” and a warning label appears at the top of the panel.

Settings are saved automatically to `config.json` in the project directory:

| Field | Default | Meaning |
|---|---|---|
| `language` | `"auto"` | UI language: `auto` follows the system UI language / `zh` / `en` |
| `open_settings_on_start` | `true` | Open the settings panel automatically on startup; `false` keeps just the tray icon |
| `rule_file` | `rules.json` | Path of the current rules file (maintained by the GUI) |
| `hotkey` / `mode_hotkey` / `transcribe_hotkey` | `ctrl+alt+i` / `ctrl+alt+d` / `ctrl+alt+t` | The three hotkeys |
| `hotkey_suppress` | `true` | Swallow the key that fires a hotkey |
| `output_mode` | `"iast"` | `iast` (Roman) / `devanagari` |
| `ime_auto_pause` | `false` (`true` in this project's config) | Pause conversion and auto-transcription in Chinese mode |
| `auto_transcribe` | `false` | Master switch for auto-transcribing the selection |
| `transcribe_direction` / `transcribe_style` | `"auto"` / `"iast"` | Direction / Roman style |
| `transcribe_writeback` | `"paste"` | `paste`: single paste (one undo); `type`: character-by-character fallback |
| `debug` | `true` | Write `iast_debug.log` |

#### 2. The rule editor

Click **Edit rules…** in the settings panel to open the “Rule Editor”. It reads and writes the rule file that is currently in effect, and **the rule file remains the single source of truth** — no database, no hidden state.

- **List**: one rule per row, with the columns `Sequence`, `Result`, `Devanagari` (a preview of the result) and `Status`. The grid uses a Latin font (`Segoe UI`, with Devanagari supplied through system font linking), so the ISO 15919 spellings `r̥ / l̥ / r̥̄ / l̥̄` show a real **ring below** instead of looking like the IAST `ṛ / ḷ / ṝ / ḹ` with a dot below.
  - `In effect`: the rule that actually takes part in conversion (for a given sequence, the **first occurrence** wins).
  - `Duplicate (same result as line N)`: the same sequence and result written twice; both are equivalent.
  - `Overridden (line N wins)`: the same sequence defined again with a **different result**; the rule on line N takes over and this row never applies.
  - `Pending sequence`: this sequence is a prefix of another, longer rule (such as `.r` versus `.rr`); after typing it the program waits for the next key.
  - Double-click a row (or select it and click **Edit…**) to change it.
- **Buttons**: `New rule…`, `Edit…`, `Delete`, `Save & apply` (writes back and takes effect immediately), `Revert changes`, `Reload`, `Restore defaults` (overwrites with the factory baseline `rules.default.json`).
- **Search box**: filters the list by sequence or result.
- **Pending sequences follow the current rules live**: add, change or delete a rule and both the “Pending sequence” marks and the waiting behaviour update immediately — nothing else to configure.
- **Safety measures**: before saving, the file is backed up into `backups/` (`backups/rules.json.bak-YYYYMMDD-HHMMSS`, five rolling copies; backups left in the project root by older versions are moved in when the editor opens); writing uses a temp file plus an atomic replace; if another program changed the file in the meantime, you are asked to reload first.

### 12. How it works

The program listens to the global keyboard passively (it never intercepts keys and never touches keys that do not match), keeps a buffer of the most recent keystrokes, and performs a “longest suffix match” on every key press.

- **Roman mode**: when a rule matches, it instantly sends backspaces to delete the original sequence and injects the Roman character. Rules whose prefixes overlap, such as `.r` and `.rr`, wait for the next key to disambiguate: after `.r`, typing `r` gives `ṝ`, while typing Space gives `ṛ `.
- **Devanagari mode**: the matched IAST characters are merged into the “current word”; every key press recomputes the Devanagari spelling of the whole word and replaces only the tail that differs from the previous version (minimal delete-and-replace), so dependent vowel signs, conjuncts and half letters take shape in real time; a word is “finalised” (word-final virama added) at a space, punctuation mark or digit.
- **Injection**: `SendInput` is used to emit “backspaces + Unicode characters” in one batch. Those echoes come back through the program's own keyboard hook, so they are swallowed by **key name within a 1.5-second window** (only keys the program itself injected, such as `backspace`) — this prevents a conversion loop without ever eating a real keystroke. When the target is one of the program's own windows, the text is written straight into the widget instead.

### 13. FAQ

**Q1: Typing `aa` does not convert?**
Check in order: (1) is conversion paused (press `Ctrl+Alt+I`, or see whether the tray icon is grey); (2) open `iast_debug.log` — if there are no key records at all, the global hook is not working (the console should have printed a `[FATAL]` warning at startup), so try running the program as administrator; (3) if the log shows “IME 中文模式，跳过转换”, the IME is in Chinese mode — switch it to English; (4) is the target program running as administrator? Administrator windows cannot receive simulated keystrokes.

**Q2: Replacement behaves strangely in Word or a browser?**
Word's AutoCorrect and grammar-style browser extensions may rewrite the text at the very moment of replacement, creating a race. Turn AutoCorrect off in the affected software, or verify in Notepad first. Devanagari mode is especially sensitive to Word's whole-glyph-cluster deletion (chapter 15).

**Q3: In a terminal, `r̥` shows as two separate symbols?**
That is a difference in how the terminal renders combining characters (U+0325 ring below, U+0304 macron). The characters themselves are correct and display properly when pasted into Word or a browser.

**Q4: `Ctrl+Alt+I` / `Ctrl+Alt+D` clash with other software?**
Click the corresponding `Record…` in the settings panel and use a different combination.

**Q5: How do I change or extend the rules?**
Tray → **Open settings panel** → **Edit rules…**: `New rule…` takes a sequence and a result (the letter buttons insert special characters), double-clicking an entry edits it, `Delete` removes it, and **Save & apply** takes effect at once (with automatic backups). Rules are maintained only through the GUI; hand-editing `rules.json` is neither needed nor recommended.

**Q6: What if the config file or the rules file is lost?**
Deleting `config.json` rebuilds it with the defaults (loading `rules.json` from the project directory, the three hotkeys, Roman output). If `rules.json` is missing, the program rebuilds it from the shipped `rules.default.json`; if even that baseline is gone, it starts with an empty rule file and you can add rules in the editor. An old `rules.txt` is imported once at first start and then renamed for the record.

**Q7: In Devanagari mode the letters “jump around” as I type?**
That is inherent to delete-and-replace input methods (see chapter 9). The next key press or space produces the final form.

**Q8: Why do English words turn into Devanagari in Devanagari mode?**
That mode treats every Latin letter as Sanskrit transliteration, so `hello` is written हेल्लो. Press `Ctrl+Alt+D` to switch back to Roman mode when you need English.

**Q9: `k.sa` produces क्ष, but I want क् and ष displayed separately?**
Put a backslash between them: `k\.sa` (which inserts a ZWNJ conjunct separator).

**Q10: Do the hotkeys affect other software?**
By default, no. The program only intercepts the letter key of the hotkey, so other software never receives it; `Ctrl` and `Alt` pass through as usual and `Ctrl+Click`, `Ctrl+C/V` are unaffected. If you turn off “Swallow the hotkey's own key”, the key is also delivered to the foreground application.

**Q11: The hotkey does not respond?**
(1) Make sure no other software has claimed the combination with a driver-level or global hotkey API, and pick another one (one with `Shift` or a function key is recommended); (2) check that `iast_debug.log` contains a `热键触发:` record — if not, the key never reached this program; (3) if the log has no key records at all, follow the hook troubleshooting in Q1.

**Q12: Selecting text does not auto-transcribe?**
(1) Is the feature on (`Ctrl+Alt+T` / the tray checkmark / the settings checkbox); (2) was it a **drag** selection; (3) were you still holding a modifier key after release; (4) is the IME in Chinese mode (it is skipped then); (5) open the last lines of `iast_debug.log` to find the reason.

**Q13: Why does the log say “clipboard busy”?**
When the clipboard holds non-text content such as an image or a file list, the program skips this run so that your clipboard is not overwritten. Clear the clipboard or copy some text and try again.

**Q14: A purely English selection is converted to Devanagari too?**
That is by design: Latin letters are always treated as Roman transliteration (`hello world` → `हेल्लो wओर्ल्द्`), because “is this Sanskrit?” cannot be decided reliably. Press `Ctrl+Alt+T` to turn the feature off while you work in English.

**Q15: Can auto-transcription be undone?**
Yes — **one `Ctrl+Z` restores the whole block**. Write-back is a single paste, and your clipboard is restored right afterwards. If some program forbids `Ctrl+V`, set `transcribe_writeback` to `"type"` in `config.json`.

**Q16: How do I switch the interface to English?**
Right-click the tray icon → **Language** → `English`, or pick `English` in the “Language” drop-down in the settings panel. The switch takes effect immediately and is written to `config.json`; with `Auto (system)` the choice follows the Windows display language.

**Q17: When I type very fast, a sequence sometimes is not converted, or characters end up out of order?**
Two things were at play:

① **A fixed defect**: the echoes of the injected backspaces used to be swallowed purely by count, ignoring the key name. When you type fast, your next real keystroke can arrive before those echoes, consume the allowance — that keystroke is dropped (so its sequence never converts) while the injected backspace is treated as a real key. The old log contained exactly that evidence (`吞回波: 1`, `吞回波: left ctrl`). Echoes are now accounted **by key name within a 1.5-second window** (only keys the program injected, such as `backspace`), the allowance expires on its own, and modifier aliases such as `left ctrl` are recognised.

② **An inherent ordering limit**: injected keys can only join the end of the system input queue. If you press the next key during the few milliseconds of the callback, the system processes your key first and the injected delete-and-type afterwards, so at extreme speed the order can invert. The most expensive work (log writing) has been moved after the injection and made 41× cheaper (≈427µs → ≈10µs per line), which shrinks the window a lot, but a physical key already queued cannot be reordered from user mode. In practice normal typing (median gap measured at 166 ms; about 17% of keys faster than 50 ms) never hits this; only sustained very fast input occasionally does. For maximum stability set `debug` to `false` in `config.json`. The full story of this item — symptom, cause, what we did, what is still open — is in **chapter 16, item 1**.



### 14. File list

| File | Description |
|------|-------------|
| `Start-Setu.bat` | Double-click to start (plain ASCII English, so a changing cmd code page can never garble it); close its window to quit |
| `README.md` | This manual (Chinese + English side by side) |
| `main.py` | Program entry point (wiring, keyboard hook, output-mode dispatch, auto-transcription wiring, language switching, single-instance protection) |
| `rules.json` | Rule file (shared by both modes, maintained through the GUI) |
| `rules.default.json` | Factory baseline of the rule file (used by “Restore defaults” and on first start) |
| `backups/rules.json.bak-<timestamp>` | Backups created automatically before each save in the rule editor, five rolling copies in their own folder |
| `rules.txt.legacy` | The old txt rule file, renamed on upgrade for the record (never read again) |
| `config.json` | User configuration (created automatically on first run) |
| `.gitignore` | Ignores runtime files (`config.json`, logs, backups, temporary files) |
| `iast_debug.log` | Debug log (records every keystroke, match and injection for troubleshooting) |
| `requirements.txt` | Python dependencies (keyboard / pystray / Pillow) |
| `iast/i18n.py` | Chinese/English string tables and language resolution (self-check `python -m iast.i18n`) |
| `iast/devanagari.py` | Roman → Devanagari rendering engine (dependent vowel signs, conjuncts, digits, punctuation; includes `to_devanagari_text`) |
| `iast/devanagari_reverse.py` | Devanagari → Roman (IAST or ISO 15919 style) |
| `iast/deva_converter.py` | Key state machine for Devanagari mode (whole-word re-layout + minimal delete-and-replace + smart backspace) |
| `iast/converter.py` | Key state machine for Roman mode |
| `iast/rule_engine.py` | Rule parsing and suffix-matching engine |
| `iast/rule_store.py` | Document model of the rule file (parse / validate / edit / backup / atomic write-back) |
| `iast/rules_ui.py` | The “Rule Editor” graphical interface |
| `iast/settings_ui.py` | Settings panel |
| `iast/transcribe.py` | Auto-transcription orchestration (read selection → detect direction → convert → write back) |
| `iast/mouse_watch.py` | Left-button drag polling thread (exists only while the feature is enabled) |
| `iast/clipboard.py` | Clipboard read/write plus non-text format protection |
| `iast/inserter.py` | SendInput backspaces + Unicode injection |
| `iast/inject_guard.py` | Echo guard for injected keys (accounted by key name and time window; with self-check) |
| `iast/win_ime.py` | Foreground IME Chinese/English mode detection (with self-check) |
| `iast/hotkey.py` | Hotkey string parsing and matching rules |
| `iast/tray.py` | System tray (enable/disable, output mode, auto-transcription, direction, style, write-back, language, settings, rule editor, quit) |
| `iast/config.py` | `config.json` reading and writing |
| `iast/iso15919_check.py` | ISO 15919 (Sanskrit subset) coverage self-check |
| `iast/transcribe_check.py` | Pure-function self-check for auto-transcription |
| `web/index.html` | Browser demo page (flat, ancient-Indian styling; Chinese/English switch) |
| `web/ai-log.html` | AI collaboration log: five iterations on the main features — what had to be solved, how it was built, the human judgment and the verification, in both languages |
| `web/styles.css` | Stylesheet for the demo page |
| `web/js/devanagari.js`, `reverse.js`, `engine.js` | Front-end engine: two-way Roman ↔ Devanagari conversion, rule engine and both key state machines (a JS port of the desktop algorithms) |
| `web/js/rules-data.js`, `i18n.js`, `app.js` | Default rule data, bilingual strings, page interaction |
| `web/test/` | Front-end tests: parity vectors checked character by character against the desktop build (`parity.test.js`), a headless smoke test and static page checks; after changing the rules run `python web/test/gen_vectors.py` to regenerate `rules-data.js` and the vectors |

### 15. Known limitations

- Windows only. Programs running with administrator privileges (some IDEs, Task Manager) cannot receive injected input — run this program as administrator for those.
- A few modern applications (such as the new Notepad in Windows 11) may not expose the IME mode; conversion then simply continues, and you can pause it manually.
- Some terminals render combining characters poorly (see Q3).
- Devanagari mode relies on the editor's “delete one character at a time” behaviour: if the target program deletes a glyph cluster as a whole (common in rich-text editors such as Word), the replacement position may shift — press `Ctrl+Z` once and retype.
- The Vedic signs `ᳵ` / `ᳶ` need a font that covers Vedic Extensions to be visible.
- By default the hotkeys intercept only the key that fires them; if some software claims the same combination with a driver-level hotkey, pick another one. When AltGr (right Alt) is used for European characters, combinations containing `Ctrl+Alt` may be mistaken for hotkeys.
- Auto-transcription reads the selection through the clipboard: non-text clipboards are skipped and read-only pages cannot be copied at all; it only recognises drag selections and does no language detection.
- The interface offers Chinese and English only; `auto` looks at the Windows display language, not at the IME or the regional settings.
- During sustained very fast input, injected keys can only join the end of the system input queue, so the odd character may end up out of order; normal typing does not hit this (see Q16).

### 16. Real user feedback and what we changed

These three come up most often. Each is written as symptom → cause we found → what we did → what is still left, so you can match it against your own case; technical details are in chapters 11 and 15 and FAQ Q17.

#### 1. Hotkey combinations colliding with other software

**Symptom**: something else already owns `Ctrl+Alt+I`, so both react at once; or the other way round — this program takes a shortcut another tool wanted.

**Cause**: registering hotkeys with `keyboard.add_hotkey(suppress=True)` suppresses a combination as a whole — too coarse: it interferes with other software owning the same combination, and the letter inside the hotkey leaks into the foreground program.

**What we did**: the program uses its own hotkey matcher plus a single `suppress=True` blocker hook, so **only the matching key is swallowed**: `Ctrl` and `Alt` themselves pass through, and `Ctrl+Click`, `Ctrl+wheel`, `Ctrl+C` / `Ctrl+V` are unaffected. All three hotkeys (`Ctrl+Alt+I` on/off, `Ctrl+Alt+D` output mode, `Ctrl+Alt+T` auto-transcribe) can be changed with `Record…` in the settings panel; if the other program needs the combination more, switch off `热键命中时拦截按键` there and both will receive it.

**Still open**: windows running as administrator do not accept injected input (run this program at the same privilege level); a few programs that take an exclusive keyboard hook or run exclusive full screen (some games, remote desktop) may grab the keys first — the tray menu or a different hotkey is the safer route there.

#### 2. Fast typing does not always transliterate

**Symptom**: at speed — especially when typing a long word in one burst — the odd sequence is not converted, or the characters come out in the wrong order.

**Cause**: two things at once. ① The old version swallowed the echoes of its own injected backspaces **by count**, ignoring the key name: your next real keystroke could arrive before the echo and consume the allowance, so that keystroke was dropped (and its sequence never converted) while the injected backspace was treated as a real key — the old log still showed the evidence (`吞回波: 1`, `吞回波: left ctrl`). ② Injected keys can only join the end of the system input queue: keys you pressed during the few milliseconds of the callback are always processed before the injected delete-and-type.

**What we did**: echoes are now accounted **by key name with a 1.5-second time window** (`iast/inject_guard.py`, swallowing only keys the program really injected, such as `backspace`, with the allowance expiring on its own), and modifier aliases such as `left ctrl` are recognised. The most expensive work in the callback — writing the log — was moved after the injection and made 41× cheaper (≈427 µs → ≈10 µs per line), which shrinks the race window a lot.

**Still open**: user-mode code cannot put injected events ahead of keys already queued. Normal typing (median gap measured at 166 ms; about 17% of keys faster than 50 ms) never hits this, but sustained very fast input occasionally does; for maximum stability set `debug` to `false` in `config.json`. Separately, sequences that might still grow into a longer rule — `.r` versus `.rr`, `,h` versus `,hh` — deliberately wait for one more key: that is the design, not a missed conversion.

#### 3. Conflicts with Chinese input methods

**Symptom**: while the Chinese IME is in Chinese mode, the pinyin being composed is interrupted, the candidate window disappears, or the composition is chopped up by conversions.

**Cause**: the program looked only at the key sequence, not at the IME state, so letters that were really pinyin got treated as transliteration sequences.

**What we did**: an IME-aware switch (settings panel → `中文模式下自动暂停转换（IME 感知）`, **off by default**) reads the IME state through the native `IMC_GETCONVERSIONMODE` bit and falls back to `ImmGetConversionStatus`; the same state gates both live conversion and auto-transcribe. One misjudgement was corrected along the way: `IMC_GETOPENMODE` always returns 0 for TSF input methods, so using it as a veto silently missed cases; it is no longer consulted.

**Still open**: a few modern apps cannot be probed for the IME state; conversion continues there, so pause it with `Ctrl+Alt+I` (or turn the switch on).

### 17. Credits and sources

- **Writing assistance**: the code and documentation of this program were written and iterated with the help of the **DeepSeek-V41-Flash** model and **DeepSeek Harness**; requirements, rule content and acceptance criteria were reviewed by the author.
- **Third-party libraries**: `keyboard`, `pystray`, `Pillow`; the interface uses only the Python standard library Tkinter.
- **Fonts**: `Nirmala UI` (Devanagari rendering and previews), `Segoe UI` (Roman / ISO text), `Microsoft YaHei UI` (Chinese interface).
