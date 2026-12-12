import re, subprocess, html, os

SHARED_CSS = """
:root{--bg:#fbfaf7;--paper:#fff;--ink:#1d2229;--dim:#4a5563;--faint:#868f9c;
--line:#e4dfd6;--accent:#9c6b18;--accent2:#2f5f8a;--quote:#f4efe4}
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
main{max-width:820px;margin:28px auto 70px;padding:54px 26px 90px;background:var(--paper);
  box-shadow:0 0 0 1px var(--line),0 2px 40px -20px rgba(0,0,0,.12)}
h1{font-size:clamp(26px,3.6vw,34px);line-height:1.4;font-weight:700;margin:0 0 26px;
  padding-bottom:22px;border-bottom:2px solid var(--ink)}
h2{font-size:21px;font-weight:700;margin:50px 0 16px;padding-left:14px;
  border-left:4px solid var(--accent);line-height:1.5}
h3{font-size:17px;font-weight:700;margin:32px 0 10px;color:var(--accent2);line-height:1.6}
h4{font-size:15.5px;font-weight:700;margin:24px 0 8px;color:var(--ink)}
p{margin:0 0 18px}
strong{font-weight:700;color:#0f1318}
blockquote{margin:22px 0;padding:18px 22px;background:var(--quote);border-left:3px solid var(--accent);
  border-radius:0 3px 3px 0;color:#3c444f;font-size:15.5px}
blockquote p:last-child{margin-bottom:0}
hr{display:none}
ul,ol{margin:0 0 20px;padding-left:26px}
li{margin-bottom:8px}
code{background:#f0ece3;padding:1.5px 6px;border-radius:3px;font-size:.88em;
  font-family:"Cascadia Code",Consolas,monospace;color:#7a4b12}
pre{background:#f7f4ec;border:1px solid var(--line);border-radius:4px;padding:18px 20px;
  overflow-x:auto;line-height:1.7;margin:20px 0}
pre code{background:none;padding:0;color:#3a4149;font-size:13px}
table{width:100%;border-collapse:collapse;margin:22px 0;font-size:14.5px;line-height:1.7;
  background:#fff;border:1px solid var(--line)}
thead th{background:#f5f1e7;text-align:left;padding:11px 13px;font-weight:700;font-size:13.5px;
  border-bottom:1.5px solid var(--line);color:#2b323b}
tbody td{padding:10px 13px;border-bottom:1px solid #efeae0;vertical-align:top;color:var(--dim)}
tbody td:first-child{color:var(--ink);font-weight:600;white-space:nowrap;width:1%;padding-right:18px}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover td{background:#fdfbf6}
a{color:var(--accent2);text-decoration:none;border-bottom:1px solid rgba(47,95,138,.3)}
a:hover{color:var(--accent);border-bottom-color:var(--accent)}
footer{max-width:820px;margin:0 auto 60px;padding:0 26px;color:var(--faint);font-size:12.5px;
  font-family:-apple-system,"Segoe UI",sans-serif}
@media(max-width:680px){
  body{font-size:16px}
  main{margin:0;padding:30px 18px 60px;box-shadow:none}
  .bar .in{padding:9px 16px}
  table{font-size:13px}thead th,tbody td{padding:8px 9px}
}
@media print{
  .bar{display:none}
  main{box-shadow:none;margin:0;padding:0;max-width:none}
  table{page-break-inside:avoid}
}
"""

# .md 链接 → .html，并处理目录/文件路径
def fix_links(s):
    # 代码块里的路径树不要动：先保护 <pre>
    pres = []
    def stash(m):
        pres.append(m.group(0)); return f"@@PRE{len(pres)-1}@@"
    s = re.sub(r'<pre.*?</pre>', stash, s, flags=re.S)

    s = s.replace('href="README.md"', 'href="README.html"')
    s = s.replace('href="lectures/', 'href="lectures/')
    s = re.sub(r'(href="lectures/[^"]+)\.md"', r'\1.html"', s)
    s = s.replace('href="appendix/glossary.md"', 'href="appendix/glossary.html"')
    s = s.replace('href="LICENSE-NOTES.md"', 'href="LICENSE-NOTES.html"')
    s = s.replace('href="appendix/transcripts/"', 'href="appendix/transcripts/"')

    for i, p in enumerate(pres):
        s = s.replace(f"@@PRE{i}@@", p)
    return s

def wrap(title, body, crumb_html, footer_extra=""):
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · Geopolitics Lecture Notes</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="bar"><div class="in">{crumb_html}</div></div>
<main>
{body}
</main>
<footer>
  本仓库为讲座笔记整理，记录讲者观点与论证结构，不代表整理者立场。详见 <a href="LICENSE-NOTES.html">LICENSE-NOTES</a>。{footer_extra}
</footer>
</body>
</html>
"""

def convert(src, out, title, crumb, footer_extra=""):
    res = subprocess.run(["pandoc", src, "-f", "gfm", "-t", "html5",
                          "--syntax-highlighting=none"],
                         capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        raise SystemExit(f"pandoc failed {src}: {res.stderr}")
    body = fix_links(res.stdout.strip())
    doc = wrap(title, body, crumb, footer_extra)
    open(out, "w", encoding="utf-8").write(doc)
    print("OK", out, len(doc))

CRUMB_README = '<a href="index.html">总图</a><span class="sep">/</span><span>总纲</span>'
CRUMB_GLOSS = '<a href="../index.html">总图</a><span class="sep">/</span><a href="../README.html">总纲</a><span class="sep">/</span><span>术语表</span>'
CRUMB_LIC = '<a href="index.html">总图</a><span class="sep">/</span><a href="README.html">总纲</a><span class="sep">/</span><span>使用声明</span>'

convert("README.md", "README.html", "总纲", CRUMB_README)
convert("LICENSE-NOTES.md", "LICENSE-NOTES.html", "内容立场与使用边界声明", CRUMB_LIC)

# 术语表在 appendix/ 下，面包屑与页脚路径需适配
res = subprocess.run(["pandoc", "appendix/glossary.md", "-f", "gfm", "-t", "html5",
                      "--syntax-highlighting=none"], capture_output=True, text=True, encoding="utf-8")
body = res.stdout.strip()
doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>术语表 · Geopolitics Lecture Notes</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="bar"><div class="in">{CRUMB_GLOSS}</div></div>
<main>
{body}
</main>
<footer>
  本仓库为讲座笔记整理，记录讲者观点与论证结构，不代表整理者立场。详见 <a href="../LICENSE-NOTES.html">LICENSE-NOTES</a>。
</footer>
</body>
</html>
"""
open("appendix/glossary.html", "w", encoding="utf-8").write(doc)
print("OK appendix/glossary.html", len(doc))
