# -*- coding: utf-8 -*-
"""把 Markdown 笔记渲染成单文件 HTML 阅读页（零外部依赖）。

支持：h1-h4、段落、无序/有序列表、表格、引用、分隔线、代码块、粗体、行内代码。
输出：report.html（左侧目录 + 右侧正文，锚点可跳转）。
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NOTES = [
    ("overview", "00-总览与知识框架.md", "总览 · 知识框架"),
    ("l03", "03-A股市场回顾2009-2026-涅槃之路.md", "01｜A 股回顾（上）"),
    ("l08", "08-A股市场回顾下-潮起潮落研鉴时代.md", "02｜A 股回顾（下）"),
    ("l13", "13-投资行为决策解析-四类心理偏差.md", "03｜四类心理偏差"),
    ("l18", "18-知易行难-四类心理偏好.md", "04｜四类心理偏好"),
    ("l23", "23-那些非理性时刻-市场异象与因子模型.md", "05｜市场异象与因子"),
    ("l28", "28-神奇的日历效应-市场的时间密码.md", "06｜日历效应"),
    ("l33", "33-指数化投资的逻辑-从选股到资产配置.md", "07｜指数化投资"),
    ("actions", "行动清单-汇总.md", "行动清单"),
    ("coverage", "来源覆盖报告.md", "覆盖与证据"),
]


TC = re.compile(r"\[(\d{1,2}:\d{2}(?::\d{2})?)(?:\s*[–\-~]\s*(\d{1,2}:\d{2}(?::\d{2})?))?\]")


def inline(s):
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = TC.sub(
        lambda m: '<span class="tc">' + m.group(1)
        + ("&#8211;" + m.group(2) if m.group(2) else "") + "</span>",
        s,
    )
    return s


NW = re.compile(r"^(\d{4}-\d{2}-\d{2}|[\d.]+\s?(min|%|倍|元|万亿|亿|户|年|天|月))$")


def cell(c):
    v = inline(c)
    if NW.match(c.strip()):
        return f'<span class="nw">{v}</span>'
    return v


def split_row(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def render(md, anchor_prefix):
    lines = md.split("\n")
    out, i, toc = [], 0, []
    hid = 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                buf.append(html.escape(lines[j]))
                j += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            txt = m.group(2)
            hid += 1
            aid = f"{anchor_prefix}-h{hid}"
            if lvl == 1:
                out.append(f'<h1 id="{aid}">{inline(txt)}</h1>')
            else:
                if lvl in (2, 3):
                    toc.append((lvl, aid, re.sub(r"[*`]", "", txt)))
                out.append(f'<h{lvl} id="{aid}">{inline(txt)}</h{lvl}>')
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            head = split_row(s)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            tb = "".join("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote>" + inline(" ".join(buf)) + "</blockquote>")
            continue
        if re.match(r"^(-{3,}|\*{3,})$", s):
            out.append("<hr>")
            i += 1
            continue
        m = re.match(r"^([-*+])\s+(.*)$", s)
        if m:
            items = []
            while i < len(lines):
                mm = re.match(r"^([-*+])\s+(.*)$", lines[i].strip())
                if not mm:
                    break
                items.append(mm.group(2))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        m = re.match(r"^(\d+)[.、)]\s+(.*)$", s)
        if m:
            items = []
            while i < len(lines):
                mm = re.match(r"^(\d+)[.、)]\s+(.*)$", lines[i].strip())
                if not mm:
                    break
                items.append(mm.group(2))
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", s)
        if m:
            alt, src = m.group(1), m.group(2)
            out.append(
                '<figure><img src="%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>'
                % (html.escape(src), html.escape(alt), inline(alt))
            )
            i += 1
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,4}\s|\||>|```|[-*+]\s|\d+[.、)]\s|!\[)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out), toc


CSS = """
:root{--pri:#2563EB;--pri-soft:#EFF4FF;--txt:#1D1D1F;--txt2:#515154;--txt3:#86868B;
--bg:#fff;--sur:#F5F5F7;--line:#E5E5EA;--rad:14px;
--shadow:0 1px 3px rgba(0,0,0,.05),0 8px 24px rgba(0,0,0,.05)}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--sur);color:var(--txt);line-height:1.78;
font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.layout{display:flex;max-width:1400px;margin:0 auto;gap:0}
aside{position:sticky;top:0;height:100vh;overflow-y:auto;width:280px;flex:0 0 280px;
background:var(--bg);border-right:1px solid var(--line);padding:24px 18px 40px}
aside .brand{font-size:15px;font-weight:700;letter-spacing:.2px;margin-bottom:4px}
aside .brand small{display:block;font-weight:400;color:var(--txt3);font-size:12px;margin-top:4px;line-height:1.5}
aside nav{margin-top:18px}
aside a{display:block;padding:6px 10px;border-radius:8px;color:var(--txt2);text-decoration:none;font-size:13.5px}
aside a:hover{background:var(--pri-soft);color:var(--pri)}
aside a.lv3{padding-left:22px;font-size:12.5px;color:var(--txt3);text-indent:-8px;padding-right:6px}
aside .sep{height:1px;background:var(--line);margin:14px 10px 8px}
aside a.top-a{font-weight:650;color:var(--txt)}
aside a.top-a:hover{color:var(--pri)}
main{flex:1;min-width:0;padding:28px 40px 110px}
.hero{background:linear-gradient(135deg,#2563EB,#4F8BF9 55%,#7AA7FF);color:#fff;
border-radius:var(--rad);padding:32px 34px;box-shadow:var(--shadow);margin-bottom:22px}
.hero h1{margin:0 0 8px;font-size:27px;letter-spacing:-.3px;border:0;padding:0}
.hero p{margin:0;opacity:.93;font-size:14.5px}
.pill{display:inline-block;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.3);
padding:4px 11px;border-radius:999px;font-size:12.5px;margin:10px 8px 0 0}
section.doc{background:var(--bg);border:1px solid var(--line);border-radius:var(--rad);
padding:30px 38px 42px;box-shadow:var(--shadow);margin-bottom:24px;scroll-margin-top:16px}
section.doc>h1{font-size:24px;margin:0 0 6px;letter-spacing:-.3px}
h2{font-size:19.5px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);letter-spacing:-.2px}
h3{font-size:16.5px;margin:26px 0 8px;color:#111}
h4{font-size:14.5px;margin:18px 0 6px;color:var(--txt2)}
p{margin:10px 0;font-size:14.8px;color:#26262a}
ul,ol{margin:10px 0 10px 0;padding-left:22px;font-size:14.6px}
li{margin:5px 0}
code{background:var(--sur);padding:1px 5px;border-radius:5px;font-size:13px;
font-family:"SF Mono",ui-monospace,Menlo,monospace;color:#B4234B}
pre{background:#1D1D1F;color:#E8E8ED;padding:16px 18px;border-radius:10px;overflow-x:auto;font-size:13px;line-height:1.6}
pre code{background:none;color:inherit;padding:0}
blockquote{margin:14px 0;padding:12px 16px;background:var(--pri-soft);border-left:3px solid var(--pri);
border-radius:0 8px 8px 0;font-size:14px;color:#2b3a55}
blockquote p{margin:0}
hr{border:0;border-top:1px solid var(--line);margin:26px 0}
.tw{overflow-x:auto;margin:14px 0}
figure{margin:20px 0;text-align:center}
figure img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px;display:block;margin:0 auto}
figcaption{margin-top:8px;font-size:12.5px;color:var(--txt3);line-height:1.6;padding:0 12px}
table{border-collapse:collapse;width:100%;min-width:620px;font-size:13.6px;table-layout:auto}
th,td{border:1px solid var(--line);padding:11px 13px;text-align:left;vertical-align:top;line-height:1.62}
th{background:var(--sur);font-weight:600;white-space:nowrap}
.nw{white-space:nowrap}
.tc{white-space:nowrap;font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:12.4px;color:#9A3412;background:#FFF7ED;border:1px solid #FED7AA;border-radius:5px;padding:0 5px;margin:0 1px}
tbody tr:nth-child(even){background:#FAFAFB}
strong{font-weight:650}
.top{position:fixed;right:34px;bottom:34px;background:var(--pri);color:#fff;border:0;
width:42px;height:42px;border-radius:50%;cursor:pointer;box-shadow:var(--shadow);font-size:16px}
@media(max-width:980px){aside{display:none}main{padding:16px}}
"""

JS = """
document.querySelectorAll('a[href^="#"]').forEach(function(a){
  a.addEventListener('click',function(e){
    var t=document.querySelector(a.getAttribute('href'));
    if(t){e.preventDefault();window.scrollTo({top:t.getBoundingClientRect().top+window.pageYOffset-12,behavior:'smooth'});}
  });
});
"""


def main():
    parts, nav = [], []
    for key, fname, label in NOTES:
        path = os.path.join(ROOT, fname)
        md = open(path, encoding="utf-8").read()
        body, toc = render(md, key)
        nav.append(f'<div class="sep"></div><a class="top-a" href="#{key}">{html.escape(label)}</a>')
        for lvl, aid, txt in toc:
            if lvl == 3:
                short = re.sub(r"（约[^）]*）", "", txt).strip()
                nav.append(f'<a class="lv3" href="#{aid}">{html.escape(short[:24])}</a>')
        parts.append(f'<section class="doc" id="{key}">{body}</section>')

    out = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>投资行为学 · 七讲学习笔记</title>
<style>{CSS}</style></head>
<body><div class="layout">
<aside><div class="brand">投资行为学 · 七讲笔记
<small>趋势知识圈儿 2026｜陈小丹 讲授<br>本地离线转写 ｜ 图片取自视频幻灯片</small></div>
<nav>{''.join(nav)}</nav></aside>
<main>
<div class="hero"><h1>投资行为学 · 七讲学习笔记</h1>
<p>从 A 股市场结构到个体心理偏差与偏好，再到市场异象与因子模型、日历效应，最后落到指数化投资与资产配置，构成一条完整的"看懂市场 → 看懂自己 → 看懂群体 → 看懂工具"的链条。</p>
<span class="pill">7 讲 · 13.8 小时</span><span class="pill">本地离线转写</span>
<span class="pill">100 条证据锚点</span><span class="pill">时间码可核验</span></div>
{''.join(parts)}
</main></div>
<button class="top" onclick="window.scrollTo({{top:0,behavior:'smooth'}})">↑</button>
<script>{JS}</script></body></html>"""
    dst = os.path.join(ROOT, "report.html")
    open(dst, "w", encoding="utf-8").write(out)
    print(f"report.html written: {len(out)} chars -> {dst}")


if __name__ == "__main__":
    sys.exit(main())
