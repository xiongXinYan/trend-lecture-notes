import re, subprocess, json, os, html

LECTURES = [
    ("01", "01-iran", "伊朗", "工具与方法论的地基"),
    ("02", "02-japan", "日本", "无人负责体制"),
    ("03", "03-russia-ukraine", "俄乌", "三方各自算计"),
    ("04", "04-immigration-and-whites", "移民及白人", "1968 总开关"),
    ("05", "05-midterms", "中期选举", "五个议题标签"),
    ("06", "06-france", "法国", "1789 时刻"),
]

CSS = """
:root{
  --bg:#fbfaf7; --paper:#ffffff; --ink:#1d2229; --dim:#4a5563; --faint:#868f9c;
  --line:#e4dfd6; --accent:#9c6b18; --accent2:#2f5f8a; --quote:#f4efe4;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0;background:var(--bg);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",-apple-system,"Segoe UI",sans-serif;
  font-size:16.5px;line-height:1.95;-webkit-font-smoothing:antialiased;
  text-rendering:optimizeLegibility;
}
.bar{
  position:sticky;top:0;z-index:20;background:rgba(251,250,247,.94);
  backdrop-filter:saturate(180%) blur(10px);border-bottom:1px solid var(--line);
}
.bar .in{max-width:820px;margin:0 auto;padding:11px 26px;display:flex;align-items:center;gap:14px;
  font-size:13px;color:var(--faint);font-family:-apple-system,"Segoe UI",sans-serif}
.bar a{color:var(--dim);text-decoration:none;border-bottom:1px solid transparent}
.bar a:hover{color:var(--accent);border-bottom-color:var(--accent)}
.bar .sep{color:#cfc8bb}
.bar .nav{margin-left:auto;display:flex;gap:6px}
.bar .nav a{
  border:1px solid var(--line);border-radius:3px;padding:3px 10px;background:#fff;
  font-size:12.5px;color:var(--dim);border-bottom:1px solid var(--line)
}
.bar .nav a:hover{border-color:var(--accent);color:var(--accent)}
.bar .nav a.off{opacity:.32;pointer-events:none}

main{max-width:820px;margin:0 auto;padding:54px 26px 110px;background:var(--paper);
  box-shadow:0 0 0 1px var(--line),0 2px 40px -20px rgba(0,0,0,.12);margin-top:28px;margin-bottom:70px}
h1{
  font-size:clamp(27px,4vw,37px);line-height:1.35;font-weight:700;letter-spacing:.005em;
  margin:0 0 26px;padding-bottom:24px;border-bottom:2px solid var(--ink);
}
h2{
  font-size:22px;font-weight:700;margin:56px 0 18px;padding-left:14px;
  border-left:4px solid var(--accent);line-height:1.5;letter-spacing:.01em;
}
h3{
  font-size:17.5px;font-weight:700;margin:36px 0 12px;color:var(--accent2);line-height:1.6;
}
p{margin:0 0 18px;color:var(--ink)}
strong{font-weight:700;color:#0f1318}
blockquote{
  margin:22px 0;padding:18px 22px;background:var(--quote);border-left:3px solid var(--accent);
  border-radius:0 3px 3px 0;color:#3c444f;font-size:15.5px;line-height:1.9;
}
blockquote p{margin:0 0 8px;color:#3c444f}
blockquote p:last-child{margin-bottom:0}
hr{display:none}
ul,ol{margin:0 0 20px;padding-left:26px}
li{margin-bottom:9px;color:var(--ink)}
li>strong{color:#0f1318}
code{background:#f0ece3;padding:1.5px 6px;border-radius:3px;font-size:.88em;
  font-family:"Cascadia Code",Consolas,monospace;color:#7a4b12}
pre{background:#f7f4ec;border:1px solid var(--line);border-radius:4px;padding:18px 20px;
  overflow-x:auto;line-height:1.75;margin:20px 0}
pre code{background:none;padding:0;color:#3a4149;font-size:13.5px}
table{
  width:100%;border-collapse:collapse;margin:24px 0;font-size:14.5px;line-height:1.7;
  background:#fff;border:1px solid var(--line);
}
thead th{
  background:#f5f1e7;text-align:left;padding:11px 13px;font-weight:700;font-size:13.5px;
  border-bottom:1.5px solid var(--line);color:#2b323b;white-space:nowrap;
}
tbody td{padding:11px 13px;border-bottom:1px solid #efeae0;vertical-align:top;color:var(--dim)}
tbody td:first-child{color:var(--ink);font-weight:600;white-space:nowrap;width:1%;padding-right:18px}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover td{background:#fdfbf6}
a{color:var(--accent2);text-decoration:none;border-bottom:1px solid rgba(47,95,138,.3)}
a:hover{color:var(--accent);border-bottom-color:var(--accent)}
footer{max-width:820px;margin:0 auto 60px;padding:0 26px;color:var(--faint);font-size:12.5px;
  line-height:1.9;font-family:-apple-system,"Segoe UI",sans-serif}
footer a{color:var(--dim)}

/* 目录 */
.toc{
  background:#faf7f0;border:1px solid var(--line);border-radius:4px;
  padding:20px 24px 14px;margin:30px 0 10px;
}
.toc .t{font-size:11.5px;letter-spacing:.22em;color:var(--faint);margin-bottom:12px;
  font-family:-apple-system,"Segoe UI",sans-serif}
.toc ol{margin:0;padding-left:18px;columns:1}
.toc li{margin-bottom:6px;font-size:14.5px;line-height:1.6}
.toc a{color:var(--dim);border-bottom:none}
.toc a:hover{color:var(--accent)}

@media(max-width:680px){
  body{font-size:16px;line-height:1.9}
  main{margin:0;padding:32px 18px 70px;box-shadow:none;border:none}
  .bar .in{padding:9px 16px;flex-wrap:wrap;gap:8px}
  .bar .nav{margin-left:0;width:100%}
  table{font-size:13px}
  thead th,tbody td{padding:8px 9px}
  h2{font-size:19px;margin-top:44px}
}
@media print{
  .bar,.toc{display:none}
  main{box-shadow:none;margin:0;padding:0;max-width:none}
  table{page-break-inside:avoid}
  h2,h3{page-break-after:avoid}
}
"""

def build_toc(body_html):
    items = []
    # pandoc 可能把属性换行断开，先归一化所有空白再匹配
    flat = re.sub(r'\s+', ' ', body_html)
    for m in re.finditer(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', flat, re.S):
        hid, text = m.group(1), re.sub(r'<[^>]+>', '', m.group(2)).strip()
        text = re.sub(r'\s+', ' ', text)
        items.append((hid, text))
    if not items:
        return ""
    lis = "".join(f'<li><a href="#{h}">{html.escape(t)}</a></li>' for h, t in items)
    return f'<nav class="toc"><div class="t">本讲目录</div><ol>{lis}</ol></nav>'

def nav(prev, nxt, idx):
    def btn(item, label):
        if not item:
            return f'<a class="off" href="#">{label}</a>'
        num, slug, cn, _ = item
        return f'<a href="{slug}.html">{label}</a>'
    prev_item = LECTURES[idx-1] if idx > 0 else None
    next_item = LECTURES[idx+1] if idx < len(LECTURES)-1 else None
    p = btn(prev_item, "← 上一讲")
    n = btn(next_item, "下一讲 →")
    return p, n

def main():
    for idx, (num, slug, cn, sub) in enumerate(LECTURES):
        src = f"lectures/{slug}.md"
        md = open(src, encoding="utf-8").read()
        res = subprocess.run(
            ["pandoc", src, "-f", "gfm", "-t", "html5", "--syntax-highlighting=none"],
            capture_output=True, text=True, encoding="utf-8")
        if res.returncode != 0:
            raise SystemExit(f"pandoc failed: {src}\n{res.stderr}")
        body = res.stdout.strip()

        toc = build_toc(body)
        # 在第一个 <hr /> 之后（即元信息块之后）插入目录
        marker = "<hr />"
        pos = body.find(marker)
        if pos != -1:
            body = body[:pos+len(marker)] + "\n" + toc + "\n" + body[pos+len(marker):]
        else:
            body = toc + body

        prev_btn, next_btn = nav(None, None, idx)
        title_m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
        title = re.sub(r'<[^>]+>', '', title_m.group(1)) if title_m else f"{num} {cn}"
        title = re.sub(r'\s+', ' ', title).strip()

        doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · Geopolitics Lecture Notes</title>
<style>{CSS}</style>
</head>
<body>
<div class="bar"><div class="in">
  <a href="../index.html">总图</a><span class="sep">/</span><a href="../README.html">总纲</a>
  <span class="sep">/</span><span>{num} {cn}</span>
  <span class="nav">{prev_btn}{next_btn}</span>
</div></div>
<main>
{body}
</main>
<footer>
  本页为讲座笔记整理，记录讲者观点与论证结构，不代表整理者立场。详见 <a href="../LICENSE-NOTES.html">LICENSE-NOTES</a>。<br>
  时间戳为视频播放时间，可用于回看核对；转写存在同音异形误差，详见总纲「来源与可信度说明」。
</footer>
</body>
</html>
"""
        out = f"lectures/{slug}.html"
        open(out, "w", encoding="utf-8").write(doc)
        print(f"OK {out}  {len(doc)} bytes  toc={toc.count('<li>')}")

if __name__ == "__main__":
    main()
