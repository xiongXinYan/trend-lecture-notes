# -*- coding: utf-8 -*-
"""通用「讲座笔记」静态站点生成器。

输入：笔记本目录下的 notebook.json（标题、讲者、讲次清单、总图数据）+ lectures/*.md + README.md
输出：lectures/*.html（带上一讲/下一讲）、README.html、index.html（可视化总图）

版式与 历史专题/geopolitics-lecture-notes 保持一致：暖纸色单栏正文、深色总图。
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

TC = re.compile(r"\[(\d{1,2}:\d{2}(?::\d{2})?)(?:\s*[–\-~]\s*(\d{1,2}:\d{2}(?::\d{2})?))?\]")
NW = re.compile(r"^(\d{4}-\d{2}-\d{2}|[\d.]+\s?(min|%|倍|元|万亿|亿|户|年|天|月))$")


def inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = TC.sub(lambda m: '<span class="tc">' + m.group(1)
               + ("&#8211;" + m.group(2) if m.group(2) else "") + "</span>", s)
    return s


def cell(c: str) -> str:
    v = inline(c)
    if NW.match(c.strip()):
        return f'<span class="nw">{v}</span>'
    return v


def split_row(line: str):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render_md(md: str, anchor_prefix: str = "h"):
    lines = md.split("\n")
    out, toc = [], []
    i, hid = 0, 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                buf.append(html.escape(lines[j]))
                j += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl, txt = len(m.group(1)), m.group(2)
            hid += 1
            aid = f"{anchor_prefix}-{hid}"
            if lvl == 2:
                toc.append((aid, txt))
            out.append(f'<h{lvl} id="{aid}">{inline(txt)}</h{lvl}>')
            i += 1
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", s)
        if m:
            alt, src = m.group(1), m.group(2)
            alt_plain = re.sub(r"\*\*|`", "", alt)
            cap = f'<figcaption>{inline(alt)}</figcaption>' if alt else ""
            out.append(
                '<figure class="fig">'
                f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt_plain, quote=True)}" loading="lazy">'
                + cap + '</figure>')
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            head, i = split_row(s), i + 2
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
            txt = " ".join(x for x in buf if x)
            out.append("<blockquote>" + inline(txt) + "</blockquote>")
            continue
        if re.match(r"^(-{3,}|\*{3,})$", s):
            out.append("<hr>")
            i += 1
            continue
        if re.match(r"^[-*+]\s+", s):
            items = []
            while i < len(lines) and re.match(r"^[-*+]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*+]\s+", "", lines[i].strip()))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        if re.match(r"^\d+[.、)]\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\d+[.、)]\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+[.、)]\s+", "", lines[i].strip()))
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{1,4}\s|\||>|```|[-*+]\s|\d+[.、)]\s|---)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out), toc


READ_CSS = """
:root{
  --bg:#fbfaf7; --paper:#ffffff; --ink:#1d2229; --dim:#4a5563; --faint:#868f9c;
  --line:#e4dfd6; --accent:#9c6b18; --accent2:#2f5f8a; --quote:#f4efe4;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",-apple-system,"Segoe UI",sans-serif;
  font-size:16.5px;line-height:1.95;-webkit-font-smoothing:antialiased}
.bar{position:sticky;top:0;z-index:20;background:rgba(251,250,247,.94);
  backdrop-filter:saturate(180%) blur(10px);border-bottom:1px solid var(--line)}
.bar .in{max-width:820px;margin:0 auto;padding:11px 26px;display:flex;align-items:center;gap:14px;
  font-size:13px;color:var(--faint);font-family:-apple-system,"Segoe UI",sans-serif}
.bar a{color:var(--dim);text-decoration:none;border-bottom:1px solid transparent}
.bar a:hover{color:var(--accent);border-bottom-color:var(--accent)}
.bar .sep{color:#cfc8bb}
.bar .nav{margin-left:auto;display:flex;gap:6px}
.bar .nav a{border:1px solid var(--line);border-radius:3px;padding:3px 10px;background:#fff;
  font-size:12.5px;color:var(--dim)}
.bar .nav a:hover{border-color:var(--accent);color:var(--accent)}
.bar .nav a.off{opacity:.32;pointer-events:none}
main{max-width:820px;margin:28px auto 70px;padding:54px 26px 110px;background:var(--paper);
  box-shadow:0 0 0 1px var(--line),0 2px 40px -20px rgba(0,0,0,.12)}
h1{font-size:clamp(27px,4vw,37px);line-height:1.35;font-weight:700;margin:0 0 26px;
  padding-bottom:24px;border-bottom:2px solid var(--ink)}
h2{font-size:22px;font-weight:700;margin:56px 0 18px;padding-left:14px;
  border-left:4px solid var(--accent);line-height:1.5}
h3{font-size:17.5px;font-weight:700;margin:36px 0 12px;color:var(--accent2);line-height:1.6}
h4{font-size:15.5px;margin:24px 0 8px;color:var(--dim)}
p{margin:0 0 18px;color:var(--ink)}
strong{font-weight:700;color:#0f1318}
blockquote{margin:22px 0;padding:18px 22px;background:var(--quote);border-left:3px solid var(--accent);
  border-radius:0 3px 3px 0;color:#3c444f;font-size:15.5px;line-height:1.9}
hr{display:none}
figure.fig{margin:26px 0 30px}
figure.fig img{display:block;width:auto;max-width:100%;height:auto;margin:0 auto;border:1px solid var(--line);
  border-radius:3px;background:#fff}
figure.fig figcaption{margin-top:9px;font-size:12.5px;line-height:1.7;color:var(--faint);text-align:center}
ul,ol{margin:0 0 20px;padding-left:26px}
li{margin-bottom:9px;color:var(--ink)}
code{background:#f0ece3;padding:1.5px 6px;border-radius:3px;font-size:.88em;
  font-family:"Cascadia Code",Consolas,monospace;color:#7a4b12}
pre{background:#f7f4ec;border:1px solid var(--line);border-radius:4px;padding:18px 20px;
  overflow-x:auto;line-height:1.75;margin:20px 0}
pre code{background:none;padding:0;color:#3a4149;font-size:13.5px}
.tw{overflow-x:auto;margin:24px 0}
table{width:100%;border-collapse:collapse;font-size:14.5px;line-height:1.7;background:#fff;
  border:1px solid var(--line)}
thead th{background:#f5f1e7;text-align:left;padding:11px 13px;font-weight:700;font-size:13.5px;
  border-bottom:1.5px solid var(--line);color:#2b323b;white-space:nowrap}
tbody td{padding:11px 13px;border-bottom:1px solid #efeae0;vertical-align:top;color:var(--dim)}
tbody td:first-child{color:var(--ink);font-weight:600}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover td{background:#fdfbf6}
a{color:var(--accent2);text-decoration:none;border-bottom:1px solid rgba(47,95,138,.3)}
a:hover{color:var(--accent);border-bottom-color:var(--accent)}
.tc{white-space:nowrap;font-family:"Cascadia Code",Consolas,monospace;font-size:12.4px;
  color:#9A3412;background:#FFF7ED;border:1px solid #FED7AA;border-radius:4px;padding:0 5px}
.nw{white-space:nowrap}
.note,.tip,.warn{margin:22px 0;padding:14px 18px;background:var(--quote);
  border-left:3px solid var(--accent2);border-radius:0 3px 3px 0;
  font-size:15px;line-height:1.85;color:var(--dim)}
.tip{border-left-color:var(--accent)}
.warn{border-left-color:#b4553f}
.note b,.tip b,.warn b{color:var(--ink);font-weight:700}
.toc{background:#faf7f0;border:1px solid var(--line);border-radius:4px;padding:20px 24px 14px;margin:30px 0 10px}
.toc .t{font-size:11.5px;letter-spacing:.22em;color:var(--faint);margin-bottom:12px;
  font-family:-apple-system,"Segoe UI",sans-serif}
.toc ol{margin:0;padding-left:18px}
.toc li{margin-bottom:6px;font-size:14.5px;line-height:1.6}
.toc a{color:var(--dim);border-bottom:none}
.toc a:hover{color:var(--accent)}
footer{max-width:820px;margin:0 auto 60px;padding:0 26px;color:var(--faint);font-size:12.5px;
  line-height:1.9;font-family:-apple-system,"Segoe UI",sans-serif}
footer a{color:var(--dim)}
@media(max-width:680px){
  body{font-size:16px}
  main{margin:0;padding:32px 18px 70px;box-shadow:none}
  .bar .in{padding:9px 16px;flex-wrap:wrap;gap:8px}
  table{font-size:13px}
  thead th,tbody td{padding:8px 9px}
  h2{font-size:19px;margin-top:44px}
}
@media print{.bar,.toc{display:none}main{box-shadow:none;margin:0;padding:0;max-width:none}}
"""

INDEX_CSS = """
:root{--bg:#0e1116;--bg2:#151a22;--card:#1b212b;--line:#2b3442;--ink:#e8edf4;--dim:#98a4b5;
  --faint:#6b7787;--accent:#d9a441;--accent2:#7fa7c9;}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 20% -10%,#1d2530 0%,var(--bg) 55%) no-repeat,var(--bg);
  color:var(--ink);font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",-apple-system,"Segoe UI",sans-serif;
  line-height:1.75;-webkit-font-smoothing:antialiased}
.wrap{max-width:1120px;margin:0 auto;padding:56px 28px 90px}
header{border-bottom:1px solid var(--line);padding-bottom:34px}
.home{display:inline-block;margin-bottom:18px;font-size:12.5px;color:var(--faint);text-decoration:none;
  border-bottom:1px solid transparent;font-family:-apple-system,"Segoe UI",sans-serif}
.home:hover{color:var(--accent);border-bottom-color:var(--accent)}
.kicker{font-size:12px;letter-spacing:.3em;color:var(--accent);text-transform:uppercase;margin-bottom:14px;
  font-family:-apple-system,sans-serif}
h1{font-size:clamp(28px,4.2vw,44px);line-height:1.28;margin:0 0 16px;font-weight:600}
h1 em{font-style:normal;color:var(--accent)}
.lede{color:var(--dim);max-width:760px;font-size:15.5px;margin:0}
.meta{margin-top:22px;display:flex;gap:26px;flex-wrap:wrap;font-size:13px;color:var(--faint);
  font-family:-apple-system,sans-serif}
.meta b{color:var(--ink);font-weight:600}
section{margin-top:60px}
h2{font-size:13px;letter-spacing:.26em;color:var(--accent2);font-weight:600;text-transform:uppercase;
  font-family:-apple-system,sans-serif;margin:0 0 26px;display:flex;align-items:center;gap:14px}
h2::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
.tl-row{display:grid;grid-template-columns:150px 1fr;gap:26px}
.tl-date{text-align:right;padding:24px 24px 24px 0;font-family:-apple-system,sans-serif;font-size:12.5px;
  color:var(--faint);border-right:1px solid var(--line);position:relative}
.tl-date b{display:block;color:var(--ink);font-size:17px;margin-bottom:2px}
.tl-date::after{content:"";position:absolute;right:-5px;top:32px;width:9px;height:9px;border-radius:50%;
  background:var(--bg);border:2px solid var(--accent)}
.tl-body{padding:20px 0 20px 6px}
.tl-body h3{margin:0 0 6px;font-size:19.5px;font-weight:600}
.tl-body h3 a{color:inherit;text-decoration:none;border:0}
.tl-body h3 a:hover{color:var(--accent)}
.tl-body .sub{color:var(--accent);font-size:13px;font-family:-apple-system,sans-serif;margin-bottom:8px}
.tl-body p{margin:0;color:var(--dim);font-size:14.5px}
.tool{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:22px}
.tools{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.tool .n{font-family:-apple-system,sans-serif;font-size:11px;letter-spacing:.24em;color:var(--faint);margin-bottom:10px}
.tool h4{margin:0 0 8px;font-size:16.5px;font-weight:600;color:var(--accent)}
.tool p{margin:0;font-size:13.5px;color:var(--dim);line-height:1.72}
.tool .use{margin-top:12px;padding-top:10px;border-top:1px solid var(--line);font-size:12.5px;color:var(--faint)}
.wires{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.wire{background:var(--card);border-left:2px solid var(--accent2);border-radius:0 4px 4px 0;padding:20px 22px}
.wire h4{margin:0 0 8px;font-size:15.5px;font-weight:600;color:var(--accent2)}
.wire p{margin:0;font-size:13.5px;color:var(--dim);line-height:1.72}
table{width:100%;border-collapse:collapse;font-size:13.5px;font-family:-apple-system,"Segoe UI",sans-serif}
th{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);color:var(--faint);
  font-weight:500;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase}
td{padding:11px 12px;border-bottom:1px solid #212832;color:var(--dim);vertical-align:top}
td:first-child{color:var(--ink)}
tr:hover td{background:#181e27}
.concl{background:linear-gradient(135deg,#1b212b,#151a22);border:1px solid var(--line);border-radius:5px;padding:32px 34px}
.concl ol{margin:0;padding-left:22px}
.concl li{margin-bottom:14px;font-size:15px;color:var(--dim);line-height:1.8}
.concl li:last-child{margin-bottom:0}
.concl b{color:var(--ink)}
.files{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.file{display:block;padding:16px 18px;background:var(--card);border:1px solid var(--line);border-radius:4px;
  text-decoration:none;color:inherit;transition:.18s}
.file:hover{border-color:var(--accent);transform:translateY(-2px)}
.file .fn{font-size:14px;margin-bottom:4px}
.file .fd{font-size:12px;color:var(--faint);font-family:-apple-system,sans-serif}
footer{margin-top:76px;padding-top:24px;border-top:1px solid var(--line);font-size:12px;color:var(--faint);
  font-family:-apple-system,sans-serif;line-height:1.8}
@media(max-width:760px){.tools{grid-template-columns:1fr}.tl-row{grid-template-columns:1fr;gap:0}
  .tl-date{text-align:left;border-right:none;border-bottom:1px solid var(--line);padding:16px 0 10px}
  .tl-date::after{display:none}.wrap{padding:36px 18px 60px}}
"""


def build_lecture_page(cfg, idx, item, body, toc):
    lectures = cfg["lectures"]
    num, slug, cn = item["num"], item["slug"], item["cn"]
    title_re = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    page_title = re.sub(r"<[^>]+>", "", title_re.group(1)).strip() if title_re else f"{num} {cn}"
    page_title = re.sub(r"\s+", " ", page_title)

    toc_html = ""
    if toc:
        lis = "".join(f'<li><a href="#{a}">{html.escape(t.replace(chr(42), ""))}</a></li>' for a, t in toc)
        toc_html = f'<nav class="toc"><div class="t">本讲目录</div><ol>{lis}</ol></nav>'
    pos = body.find("<hr>")
    body = body[:pos + 4] + "\n" + toc_html + "\n" + body[pos + 4:] if pos != -1 else toc_html + body

    def btn(i, label):
        if i < 0 or i >= len(lectures):
            return f'<a class="off" href="#">{label}</a>'
        return f'<a href="{lectures[i]["slug"]}.html">{label}</a>'

    prev_b, next_b = btn(idx - 1, "← 上一讲"), btn(idx + 1, "下一讲 →")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(page_title)} · {html.escape(cfg['repo_title'])}</title>
<style>{READ_CSS}</style>
</head>
<body>
<div class="bar"><div class="in">
  <a href="../index.html">总图</a><span class="sep">/</span><a href="../README.html">总纲</a>
  <span class="sep">/</span><span>{num} {html.escape(cn)}</span>
  <span class="nav">{prev_b}{next_b}</span>
</div></div>
<main>
{body}
</main>
<footer>
  本页为讲座笔记整理，记录讲者观点与论证结构，不代表整理者立场。<br>
  时间戳为视频播放时间，可用于回看核对；转写存在同音异形误差，详见总纲「来源与可信度说明」。
</footer>
</body>
</html>
"""


def build_generic(cfg, md_path, out_path, title, nav_links):
    md = open(md_path, encoding="utf-8").read()
    body, toc = render_md(md, "doc")
    toc_html = ""
    if toc:
        lis = "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in toc)
        toc_html = f'<nav class="toc"><div class="t">目录</div><ol>{lis}</ol></nav>'
    pos = body.find("<hr>")
    body = body[:pos + 4] + "\n" + toc_html + "\n" + body[pos + 4:] if pos != -1 else toc_html + body
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · {html.escape(cfg['repo_title'])}</title>
<style>{READ_CSS}</style>
</head>
<body>
<div class="bar"><div class="in">
  <a href="index.html">总图</a><span class="sep">/</span><a href="README.html">总纲</a>
  <span class="sep">/</span><span>{html.escape(title)}</span>
  <span class="nav">{nav_links}</span>
</div></div>
<main>
{body}
</main>
<footer>
  本页为讲座笔记整理，记录讲者观点与论证结构，不代表整理者立场。<br>
  时间戳为视频播放时间，可用于回看核对；转写存在同音异形误差，详见总纲「来源与可信度说明」。
</footer>
</body>
</html>
"""
    open(out_path, "w", encoding="utf-8").write(doc)
    return len(doc)


def build_index(cfg):
    ix = cfg["index"]
    rows = []
    for it in cfg["lectures"]:
        date = it.get("date", "")
        d, m, y = (date.split("-") + ["", ""])[:3] if date else ("", "", "")
        rows.append(f"""<div class="tl-row">
  <div class="tl-date"><b>{it['num']}</b>{date}</div>
  <div class="tl-body">
    <h3><a href="lectures/{it['slug']}.html">{html.escape(it['cn'])}</a></h3>
    <div class="sub">{html.escape(it.get('sub',''))}</div>
    <p>{html.escape(it.get('theme',''))}</p>
  </div>
</div>""")

    tools = "".join(f"""<div class="tool"><div class="n">{t['n']}</div><h4>{t['h']}</h4>
      <p>{t['p']}</p>{('<div class="use">' + t['use'] + '</div>') if t.get('use') else ''}</div>"""
                    for t in ix.get("framework", []))
    wires = "".join(f'<div class="wire"><h4>{w["h"]}</h4><p>{w["p"]}</p></div>'
                    for w in ix.get("wires", []))
    preds = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in ix.get("predictions", []))
    concl = "".join(f"<li>{c}</li>" for c in ix.get("conclusions", []))
    flist = [{"href": "index.html", "fn": "index.html", "fd": "本页 · 系列总图"}]
    if os.path.exists(os.path.join(cfg["_dir"], "README.md")):
        flist.append({"href": "README.html", "fn": "README.html", "fd": "总纲 · 方法论与接点"})
    for it in cfg["lectures"]:
        if os.path.exists(os.path.join(cfg["_dir"], "lectures", it["slug"] + ".md")):
            flist.append({"href": f"lectures/{it['slug']}.html",
                          "fn": f"{it['num']} · {it['cn']}",
                          "fd": it.get("date", "")})
    files = "".join(f'<a class="file" href="{f["href"]}"><div class="fn">{html.escape(f["fn"])}</div>'
                    f'<div class="fd">{html.escape(f["fd"])}</div></a>' for f in flist)

    sections = []
    if tools:
        sections.append(f'<section><h2>{ix.get("framework_title","分析框架")}</h2>'
                        f'<div class="tools">{tools}</div></section>')
    if wires:
        sections.append(f'<section><h2>{ix.get("wires_title","讲次之间如何呼应")}</h2>'
                        f'<div class="wires">{wires}</div></section>')
    if preds:
        sections.append(f'<section><h2>时间判断与预测</h2><table><thead><tr><th>主题</th><th>判断</th>'
                        f'</tr></thead><tbody>{preds}</tbody></table></section>')
    if concl:
        sections.append(f'<section><h2>共同结论</h2><div class="concl"><ol>{concl}</ol></div></section>')
    if files:
        sections.append(f'<section><h2>文件清单</h2><div class="files">{files}</div></section>')

    out = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(cfg['repo_title'])} · 系列总图</title>
<style>{INDEX_CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <a class="home" href="../../首页.html">← 全部专题</a>
  <div class="kicker">{html.escape(cfg['kicker'])}</div>
  <h1>{ix.get('h1', cfg['title'])}</h1>
  <p class="lede">{ix.get('lede','')}</p>
  <div class="meta">
    <span>讲者 <b>{html.escape(cfg['speaker'])}</b></span>
    <span>讲次 <b>{len(cfg['lectures'])}</b></span>
    <span>跨度 <b>{ix.get('span','')}</b></span>
  </div>
</header>
<section><h2>讲次时间轴</h2>{''.join(rows)}</section>
{''.join(sections)}
<footer>{ix.get('footer','')}</footer>
</div>
</body>
</html>
"""
    open(os.path.join(cfg["_dir"], "index.html"), "w", encoding="utf-8").write(out)
    return len(out)


def main() -> int:
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    cfg = json.load(open(os.path.join(root, "notebook.json"), encoding="utf-8"))
    cfg["_dir"] = root
    ok = 0
    for i, it in enumerate(cfg["lectures"]):
        md_path = os.path.join(root, "lectures", it["slug"] + ".md")
        if not os.path.exists(md_path):
            print(f"MISSING {md_path}")
            continue
        md = open(md_path, encoding="utf-8").read()
        body, toc = render_md(md, it["slug"])
        page = build_lecture_page(cfg, i, it, body, toc)
        open(os.path.join(root, "lectures", it["slug"] + ".html"), "w", encoding="utf-8").write(page)
        ok += 1
    if os.path.exists(os.path.join(root, "README.md")):
        n = build_generic(cfg, os.path.join(root, "README.md"), os.path.join(root, "README.html"),
                          "总纲", "")
        print(f"README.html {n} bytes")
    if os.path.exists(os.path.join(root, "notebook.json")):
        print(f"index.html {build_index(cfg)} bytes")
    print(f"lectures built: {ok}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
