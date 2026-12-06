# -*- coding: utf-8 -*-
"""把仓库 ``README.md`` 渲染成网页版 ``readme.html``（单文件，无第三方依赖）。

用法::

    python tools/build_readme_html.py                      # 写 ../setu-web/readme.html
    python tools/build_readme_html.py --out ../web/readme.html
    python tools/build_readme_html.py --check              # 只统计结构，不写文件

只实现 README 里真正用到的 Markdown 子集：ATX 标题、GFM 表格、围栏代码块、
引用块、无序/有序列表（含一级嵌套）、分隔线，以及行内 ``code``、**粗体**、
*斜体*、[链接](url)。不处理图片与 Markdown 直写 HTML（README 里都没有）。

页面的样式（``.readme-doc`` 一节）在 ``web/styles.css``；页头页脚与
``index.html``、``ai-log.html`` 保持同一套结构，改版时三处一起改。
"""
import argparse
import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1] if (HERE.parents[1] / "iast").is_dir() else HERE.parents[0]
DEFAULT_OUT = ROOT.parent / "setu-web" / "readme.html"

SITE = "https://triratnawa.github.io/setu-web/"
REPO_README = "https://github.com/Triratnawa/setu/blob/main/README.md"

# ---------------------------------------------------------------- 行内渲染

_CODE_RE = re.compile(r"`([^`\n]+)`")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")


def render_inline(text):
    """行内 Markdown → HTML。先把行内代码取出，避免其中的 **、*、[ 被误解析。"""
    codes = []

    def stash(match):
        codes.append(match.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    text = _CODE_RE.sub(stash, text)
    text = html.escape(text, quote=False)
    text = _LINK_RE.sub(
        lambda m: '<a href="%s">%s</a>'
        % (html.escape(m.group(2), quote=True), m.group(1)),
        text)
    text = _BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = _ITALIC_RE.sub(r"<em>\1</em>", text)

    def restore(match):
        return "<code>%s</code>" % html.escape(codes[int(match.group(1))], quote=False)

    return re.sub(r"\x00(\d+)\x00", restore, text)


# ---------------------------------------------------------------- 标题锚点

_SLUG_DROP = re.compile(r"[^\w\u3400-\u4dbf\u4e00-\u9fff\s-]", re.UNICODE)


def slug(text):
    """GitHub 风格的标题锚点：小写、去标点、空格转连字符，保留中文。"""
    plain = re.sub(r"<[^>]+>", "", text)
    plain = _SLUG_DROP.sub("", plain).strip().lower()
    plain = re.sub(r"\s+", "-", plain)
    return plain or "section"


# ---------------------------------------------------------------- 块级渲染

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^\s*```\s*([\w+-]*)")
_HR_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
_BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
_ORDERED_RE = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")
_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")

_SEEN_IDS = {}


def _unique_id(text):
    base = slug(text)
    n = _SEEN_IDS.get(base, 0) + 1
    _SEEN_IDS[base] = n
    return base if n == 1 else "%s-%d" % (base, n)


def _is_table_start(lines, i):
    if "|" not in lines[i]:
        return False
    if i + 1 >= len(lines):
        return False
    nxt = lines[i + 1]
    return bool(_TABLE_SEP_RE.match(nxt)) and "-" in nxt


def _split_cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    cells = re.split(r"(?<!\\)\|", row)
    return [c.strip().replace("\\|", "|") for c in cells]


def _table_align(sep_row):
    out = []
    for cell in _split_cells(sep_row):
        cell = cell.strip()
        if cell.startswith(":") and cell.endswith(":"):
            out.append("center")
        elif cell.endswith(":"):
            out.append("right")
        else:
            out.append("left")
    return out


def _list_block(lines, i, ordered):
    """收集一整个列表（含一级嵌套），返回 (html, next_index)。"""
    pattern = _ORDERED_RE if ordered else _BULLET_RE
    items = []            # [(indent, text)]
    while i < len(lines):
        line = lines[i]
        m = pattern.match(line)
        if m:
            items.append((len(m.group(1).expandtabs(2)), m.group(2).strip(), ordered))
            i += 1
            continue
        if not line.strip():
            # 列表后的空行：若下一行仍是同类列表项则继续，否则结束
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and pattern.match(lines[j]):
                i = j
                continue
            break
        if line.startswith(("  ", "\t")) and items:
            indent, text, kind = items[-1]
            items[-1] = (indent, text + " " + line.strip(), kind)
            i += 1
            continue
        break

    base = min(indent for indent, _, _ in items) if items else 0
    out = []
    stack = []            # 打开中的 <ul>/<ol>
    for indent, text, kind in items:
        level = base + (2 if indent >= base + 2 else 0)
        tag = "ol" if kind else "ul"
        while stack and stack[-1][0] > level:
            out.append("</%s>" % stack.pop()[1])
        if not stack or stack[-1][0] < level:
            out.append("<%s>" % tag)
            stack.append((level, tag))
        out.append("<li>%s</li>" % render_inline(text))
    while stack:
        out.append("</%s>" % stack.pop()[1])
    return "\n".join(out), i


def render_blocks(lines):
    out = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        # 围栏代码块
        m = _FENCE_RE.match(line)
        if m:
            lang = m.group(1)
            body = []
            i += 1
            while i < n and not lines[i].lstrip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1                      # 跳过结尾的 ```
            cls = ' class="language-%s"' % lang if lang else ""
            out.append("<pre><code%s>%s</code></pre>"
                       % (cls, html.escape("\n".join(body), quote=False)))
            continue

        # 标题
        m = _HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            text = m.group(2)
            out.append('<h%d id="%s">%s</h%d>'
                       % (level, _unique_id(text), render_inline(text), level))
            i += 1
            continue

        # 分隔线
        if _HR_RE.match(line):
            out.append("<hr>")
            i += 1
            continue

        # 表格
        if _is_table_start(lines, i):
            header = _split_cells(lines[i])
            aligns = _table_align(lines[i + 1])
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(_split_cells(lines[i]))
                i += 1
            parts = ['<div class="doc-table"><table>', "<thead><tr>"]
            for idx, cell in enumerate(header):
                align = aligns[idx] if idx < len(aligns) else "left"
                parts.append('<th style="text-align:%s">%s</th>'
                             % (align, render_inline(cell)))
            parts.append("</tr></thead><tbody>")
            for row in rows:
                parts.append("<tr>")
                for idx in range(len(header)):
                    cell = row[idx] if idx < len(row) else ""
                    align = aligns[idx] if idx < len(aligns) else "left"
                    parts.append('<td style="text-align:%s">%s</td>'
                                 % (align, render_inline(cell)))
                parts.append("</tr>")
            parts.append("</tbody></table></div>")
            out.append("".join(parts))
            continue

        # 引用块
        if line.lstrip().startswith(">"):
            quote = []
            while i < n and lines[i].lstrip().startswith(">"):
                inner = lines[i].lstrip()[1:]
                quote.append(inner[1:] if inner.startswith(" ") else inner)
                i += 1
            out.append("<blockquote>\n%s\n</blockquote>" % render_blocks(quote))
            continue

        # 列表
        if _BULLET_RE.match(line):
            block, i = _list_block(lines, i, ordered=False)
            out.append(block)
            continue
        if _ORDERED_RE.match(line):
            block, i = _list_block(lines, i, ordered=True)
            out.append(block)
            continue

        # 段落：累积到空行或下一个块级结构
        para = [line.strip()]
        i += 1
        while i < n:
            nxt = lines[i]
            if (not nxt.strip() or _HEADING_RE.match(nxt) or _FENCE_RE.match(nxt)
                    or _HR_RE.match(nxt) or nxt.lstrip().startswith(">")
                    or _BULLET_RE.match(nxt) or _ORDERED_RE.match(nxt)
                    or _is_table_start(lines, i)):
                break
            para.append(nxt.strip())
            i += 1
        out.append("<p>%s</p>" % render_inline(" ".join(para)))

    return "\n".join(out)


# ---------------------------------------------------------------- 页面外壳

PAGE = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>梵桥 Setu —— README</title>
<meta name="description" content="梵桥 Setu 的完整 README（中英双语）：这是什么、主要特性、规则设计、使用方法、快捷键、FAQ、文件清单、已知限制与用户反馈。">
<link rel="canonical" href="{site}readme.html">
<link rel="stylesheet" href="styles.css">
</head>
<body>

<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="index.html">
      <svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true">
        <circle cx="32" cy="32" r="30" fill="#22335c"/>
        <circle cx="32" cy="32" r="23" fill="none" stroke="#bf9b30" stroke-width="1.4"/>
        <circle cx="32" cy="32" r="16" fill="none" stroke="#d98324" stroke-width="1.2"/>
        <g fill="#f7ecd6">
          <ellipse cx="32" cy="19" rx="4.2" ry="7.4"/>
          <ellipse cx="45" cy="32" rx="7.4" ry="4.2"/>
          <ellipse cx="32" cy="45" rx="4.2" ry="7.4"/>
          <ellipse cx="19" cy="32" rx="7.4" ry="4.2"/>
        </g>
        <circle cx="32" cy="32" r="3.4" fill="#a8432a"/>
      </svg>
      <span>
        <span class="brand-name">梵桥 Setu</span><br>
        <span class="brand-tag">README</span>
      </span>
    </a>
    <nav class="nav" aria-label="sections">
      <a href="index.html">在线试用 · Try it</a>
      <a href="ai-log.html">协作日志 · Log</a>
    </nav>
    <div class="lang-switch" role="group" aria-label="language">
      <a href="#{zh_id}" style="padding:6px 12px;font-size:13px;color:var(--indigo);text-decoration:none;">中文</a>
      <a href="#{en_id}" style="padding:6px 12px;font-size:13px;color:var(--indigo);text-decoration:none;border-left:1px solid var(--line-strong);">English</a>
    </div>
  </div>
</header>

<main>

  <section class="readme-hero wrap">
    <span class="kicker">README</span>
    <p class="readme-meta">
      本页与仓库的 <a href="{repo_readme}">README.md</a> 同源（由 <code>tools/build_readme_html.py</code> 从该文件生成），
      内容为完整版手册；需要原文、提交修改或查看历史时，请到仓库里的 README.md。
    </p>
    <p class="readme-meta" style="margin-top:10px;">
      This page is generated from <a href="{repo_readme}">README.md</a> in the repository by
      <code>tools/build_readme_html.py</code> and carries the complete manual; the source of truth
      is that README.md — edit there, then regenerate this page.
    </p>
    <div class="readme-jump">
      <span>直达 · Jump to</span>
      <a class="btn btn-ghost btn-small" href="#{zh_id}">中文</a>
      <a class="btn btn-ghost btn-small" href="#{en_id}">English</a>
      <a class="btn btn-primary btn-small" href="index.html">在线试用 · Try it</a>
      <a class="btn btn-ghost btn-small" href="{repo_readme}">仓库 README.md · Repo</a>
    </div>
  </section>

  <section class="section wrap">
    <article class="readme-doc">
{body}
    </article>
  </section>

</main>

<footer>
  <div class="wrap">
    <p class="log-foot-note" style="margin-bottom:10px;">
      梵桥 Setu · 本页由仓库 README.md 生成，样式随站点一起离线可用，不含追踪脚本。
    </p>
    <p class="link-row" style="margin:0;">
      <a class="btn btn-ghost btn-small" href="index.html">在线试用 · Try it</a>
      <a class="btn btn-ghost btn-small" href="ai-log.html">协作日志 · Log</a>
      <a class="btn btn-ghost btn-small" href="{repo_readme}">仓库 README.md · Repo</a>
      <a class="btn btn-ghost btn-small" href="https://github.com/Triratnawa/setu">桌面版仓库 · Repo</a>
    </p>
  </div>
</footer>

</body>
</html>
"""


def build_page(markdown):
    _SEEN_IDS.clear()
    text = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    body = render_blocks(text.splitlines())
    return PAGE.format(
        site=SITE,
        repo_readme=REPO_README,
        zh_id="中文",
        en_id="english",
        body=body,
    ), body


def stats(body):
    return {
        "h1": len(re.findall(r"<h1\b", body)),
        "h2": len(re.findall(r"<h2\b", body)),
        "h3": len(re.findall(r"<h3\b", body)),
        "h4": len(re.findall(r"<h4\b", body)),
        "tables": len(re.findall(r"<table>", body)),
        "code_blocks": len(re.findall(r"<pre>", body)),
        "quotes": len(re.findall(r"<blockquote>", body)),
        "lists": len(re.findall(r"<ul>|<ol>", body)),
        "links": len(re.findall(r"<a ", body)),
    }


def check_clean(page_html):
    """粗查遗漏的 Markdown 标记；返回可疑片段。"""
    problems = []
    for pattern, label in ((r"\*\*", "粗体 **"), (r"`", "反引号 `"),
                           (r"\]\(", "链接 ]("), (r"^\s*\|", "表格管道 |")):
        hits = [ln for ln in page_html.splitlines() if re.search(pattern, ln)]
        if hits:
            problems.append((label, len(hits), hits[0][:120]))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="README.md → readme.html")
    parser.add_argument("--readme", default=str(ROOT / "README.md"))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--check", action="store_true", help="只统计，不写文件")
    args = parser.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    src = Path(args.readme)
    markdown = src.read_text(encoding="utf-8")
    page, body = build_page(markdown)

    print("源文件 : %s（%d 行）" % (src, markdown.count("\n") + 1))
    print("结构   : " + ", ".join("%s=%d" % kv for kv in stats(body).items()))
    problems = check_clean(page)
    if problems:
        for label, count, sample in problems:
            print("[WARN] 疑似未解析的 %s：%d 行，例：%s" % (label, count, sample))
    else:
        print("标记   : 未见残留的 Markdown 标记")

    if args.check:
        return 0

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print("已写入 : %s（%d 字节）" % (out, len(page.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
