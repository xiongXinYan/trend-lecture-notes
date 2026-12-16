#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成项目首页（首页.html）：一本册子的封面页，通向总集与五册总图。

数据直接复用 onebook.BOOKS，不额外维护一份清单。
用法：python _work/build/home.py
"""
import os
import re
import sys
import html

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onebook

ROOT = onebook.ROOT
OUT = os.path.join(ROOT, "首页.html")

BOOK_LINK = {
    "history": "历史专题/geopolitics-lecture-notes/index.html",
    "behavior": "投资行为学/investor-behavior-notes/report.html",
    "policy": "政策与理论/policy-theory-notes/index.html",
    "tech": "新技术新产业/tech-industry-notes/index.html",
    "macro": "宏观与市场/macro-market-notes/index.html",
}
BOOK_LINK_TEXT = {
    "history": "七讲总图",
    "behavior": "七讲笔记 · 汇总版",
    "policy": "六讲总图",
    "tech": "六讲总图",
    "macro": "七讲总图",
}
KIND = {
    "history": "地缘 · 秩序如何散架",
    "behavior": "行为 · 人为何反复犯错",
    "policy": "制度 · 中国怎么做",
    "tech": "产业 · 瓶颈在哪一层",
    "macro": "宏观 · 钱怎么流",
}

CSS = r"""
:root{
  --paper:#fbfaf7; --card:#ffffff; --ink:#1d2229; --dim:#4a5563; --faint:#868f9c;
  --line:#e4dfd6; --accent:#9c6b18; --accent2:#2f5f8a;
  --note:#f7f3ea; --dash:#f0ece3; --ghost:#f0e9dc; --hover-line:#cfc4ad;
  --entry-a:#1b2028; --entry-b:#232a34; --entry-c:#1c232c; --entry-ink:#f3efe7;
  --entry-dim:#a9b0ba; --entry-link:#e8dcc2;
  color-scheme:light;
}
html[data-theme="dark"]{
  --paper:#0d1117; --card:#141a22; --ink:#e9eef6; --dim:#9aa6b6; --faint:#6d7a8b;
  --line:#252e3b; --accent:#d9a441; --accent2:#7fa7c9;
  --note:#171d26; --dash:#202833; --ghost:#1b222c; --hover-line:#3b4759;
  --entry-a:#f2ecdf; --entry-b:#faf6ee; --entry-c:#efe8d9; --entry-ink:#1d2229;
  --entry-dim:#5c6675; --entry-link:#7a5a17;
  color-scheme:dark;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{
  margin:0;background:var(--paper);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",-apple-system,"Segoe UI",sans-serif;
  font-size:16px;line-height:1.85;-webkit-font-smoothing:antialiased;
  transition:background .25s ease,color .25s ease;
}
a{color:inherit;text-decoration:none}
.wrap{max-width:1040px;margin:0 auto;padding:0 26px 90px}

/* 主题开关 */
.theme{
  position:fixed;right:22px;top:20px;z-index:20;width:38px;height:38px;border-radius:50%;
  border:1px solid var(--line);background:var(--card);color:var(--dim);cursor:pointer;
  font-size:15px;line-height:1;display:flex;align-items:center;justify-content:center;
  box-shadow:0 6px 18px -12px rgba(0,0,0,.4);transition:.18s;
}
.theme:hover{color:var(--accent);border-color:var(--accent);transform:rotate(-12deg)}

/* ---------- 页首 ---------- */
.hero{padding:86px 0 34px;position:relative}
.hero::before{
  content:"";position:absolute;left:0;right:0;top:0;height:320px;z-index:-1;
  background:
    radial-gradient(680px 240px at 18% -30%, rgba(156,107,24,.10), transparent 70%),
    radial-gradient(560px 220px at 86% -10%, rgba(47,95,138,.09), transparent 72%);
}
html[data-theme="dark"] .hero::before{
  background:
    radial-gradient(680px 240px at 18% -30%, rgba(217,164,65,.14), transparent 70%),
    radial-gradient(560px 220px at 86% -10%, rgba(127,167,201,.10), transparent 72%);
}
.kicker{
  font-size:12px;letter-spacing:.22em;text-transform:uppercase;color:var(--accent);
  display:flex;align-items:center;gap:12px;margin-bottom:22px;
}
.kicker::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
h1{
  margin:0;font-family:"Noto Serif SC","Songti SC","SimSun",Georgia,serif;
  font-size:50px;line-height:1.25;font-weight:600;letter-spacing:.01em;
}
h1 em{font-style:normal;color:var(--accent)}
.lede{margin:20px 0 0;max-width:640px;color:var(--dim);font-size:16.5px;line-height:1.95}
.lede b{color:var(--ink);font-weight:600}

/* ---------- 统计 ---------- */
.stats{
  display:flex;flex-wrap:wrap;margin:44px 0 0;
  border-top:1px solid var(--line);border-bottom:1px solid var(--line);
}
.stat{flex:1 1 130px;padding:20px 4px 18px;border-right:1px solid var(--line)}
.stat:last-child{border-right:0}
.stat .n{
  display:block;font-family:"Noto Serif SC",Georgia,serif;font-size:30px;line-height:1.1;
  color:var(--ink);font-weight:600;
}
.stat .n small{font-size:14px;color:var(--faint);margin-left:3px;font-family:inherit}
.stat .k{display:block;margin-top:6px;font-size:12.5px;color:var(--faint);letter-spacing:.06em}

/* ---------- 主入口 ---------- */
.entry{
  display:flex;align-items:center;gap:22px;margin:40px 0 0;padding:26px 30px;
  background:linear-gradient(135deg,var(--entry-a) 0%,var(--entry-b) 55%,var(--entry-c) 100%);
  color:var(--entry-ink);border-radius:4px;position:relative;overflow:hidden;
  box-shadow:0 18px 40px -26px rgba(10,14,20,.55);
  transition:transform .18s ease, box-shadow .18s ease;
}
.entry:hover{transform:translateY(-2px);box-shadow:0 26px 48px -24px rgba(10,14,20,.6)}
.entry::after{
  content:"";position:absolute;right:-60px;top:-70px;width:260px;height:260px;border-radius:50%;
  background:radial-gradient(circle, rgba(156,107,24,.32), transparent 68%);
}
.entry .ic{
  flex:0 0 46px;height:46px;border:1px solid currentColor;border-radius:3px;opacity:.75;
  display:flex;align-items:center;justify-content:center;font-size:19px;
}
.entry .tx{flex:1;min-width:0;position:relative;z-index:1}
.entry .tt{font-size:19px;font-weight:600;letter-spacing:.01em}
.entry .st{display:block;margin-top:4px;font-size:13px;color:var(--entry-dim)}
.entry .go{
  flex:0 0 auto;font-size:13.5px;color:var(--entry-link);
  border-bottom:1px solid currentColor;padding-bottom:2px;white-space:nowrap;opacity:.9;
}

/* ---------- 册子卡片 ---------- */
.sec-h{
  display:flex;align-items:baseline;gap:14px;margin:66px 0 22px;
  padding-bottom:12px;border-bottom:1px solid var(--line);
}
.sec-h h2{margin:0;font-size:15px;font-weight:600;letter-spacing:.14em;color:var(--dim)}
.sec-h span{font-size:12.5px;color:var(--faint)}

.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}
.card{
  background:var(--card);border:1px solid var(--line);border-top:2px solid rgba(156,107,24,.45);
  border-radius:3px;padding:26px 26px 20px;position:relative;
  transition:border-color .18s ease, transform .18s ease, box-shadow .18s ease;
}
.card:hover{
  border-color:var(--hover-line);transform:translateY(-2px);
  box-shadow:0 16px 34px -26px rgba(10,14,20,.5);
}
.card .no{
  position:absolute;right:22px;top:16px;font-family:Georgia,serif;font-size:40px;line-height:1;
  color:var(--ghost);letter-spacing:-.02em;user-select:none;
}
.card .kind{font-size:11.5px;letter-spacing:.15em;color:var(--accent);margin-bottom:9px}
.card h3{
  margin:0;font-family:"Noto Serif SC","Songti SC",Georgia,serif;
  font-size:23px;line-height:1.4;font-weight:600;
}
.card .who{margin:7px 0 0;font-size:13px;color:var(--faint)}
.card .who b{color:var(--dim);font-weight:600}
.card .desc{margin:14px 0 0;font-size:14.5px;color:var(--dim);line-height:1.85}
.card .acts{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}
.btn{
  display:inline-flex;align-items:center;gap:6px;font-size:13px;padding:7px 14px;
  border:1px solid var(--line);border-radius:2px;color:var(--dim);background:var(--card);
  transition:.16s;
}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.btn.solid{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.btn.solid:hover{opacity:.86;border-color:var(--ink);color:var(--paper)}

/* 说明卡 */
.card.note{background:var(--note);border-top-color:rgba(156,107,24,.28)}
.card.note h3{font-size:21px}
.card.note .rows{margin:16px 0 0;font-size:13.8px;color:var(--dim)}
.card.note .row{display:flex;gap:12px;padding:9px 0;border-bottom:1px dotted var(--dash)}
.card.note .row:last-child{border-bottom:0}
.card.note .row b{
  flex:0 0 42px;color:var(--accent);font-weight:600;font-size:12.5px;letter-spacing:.08em;
}
.card.note .row span{flex:1;min-width:0;line-height:1.75}

details.toc{margin-top:16px;border-top:1px dashed var(--line);padding-top:12px}
details.toc summary{
  cursor:pointer;font-size:12.5px;color:var(--faint);letter-spacing:.04em;list-style:none;
  display:flex;align-items:center;gap:8px;
}
details.toc summary::-webkit-details-marker{display:none}
details.toc summary::before{content:"＋";color:var(--accent);font-size:13px}
details.toc[open] summary::before{content:"－"}
ul.lect{list-style:none;margin:12px 0 0;padding:0;font-size:13.5px;color:var(--dim)}
ul.lect li{display:flex;gap:12px;padding:6px 0;border-bottom:1px dotted var(--dash);line-height:1.7}
ul.lect li:last-child{border-bottom:0}
ul.lect .d{
  flex:0 0 84px;color:var(--faint);font-family:-apple-system,"Segoe UI",sans-serif;
  font-size:12.5px;font-variant-numeric:tabular-nums;
}
ul.lect .t{flex:1;min-width:0}
ul.lect .h{flex:0 0 auto;color:var(--faint);font-size:12px}

/* ---------- 页脚 ---------- */
footer{
  margin-top:74px;padding-top:24px;border-top:1px solid var(--line);
  font-size:12.5px;color:var(--faint);line-height:2;
}
footer strong{color:var(--dim);font-weight:600}

@media (max-width:760px){
  .hero{padding:56px 0 20px}
  h1{font-size:33px}
  .grid{grid-template-columns:minmax(0,1fr)}
  .card .no{font-size:32px}
  .entry{padding:20px;gap:14px;flex-wrap:wrap}
  .entry .go{width:100%;margin-top:6px}
  .stats{margin-top:30px}
  .stat{flex:1 1 45%}
  .stat:nth-child(2n){border-right:0}
  .theme{right:14px;top:14px;width:34px;height:34px}
}
"""


def dur_sum(book):
    tot = 0
    for it in book["items"]:
        m = re.search(r"(\d+)", it.get("dur", ""))
        if m:
            tot += int(m.group(1))
    return tot


def stat_cards(books):
    lectures = sum(1 for b in books for it in b["items"] if it.get("num"))
    minutes = sum(dur_sum(b) for b in books)
    first = min(it["date"] for b in books for it in b["items"] if it.get("date"))
    last = max(it["date"] for b in books for it in b["items"] if it.get("date"))
    return lectures, minutes, first, last


def count_docs_imgs(books):
    """文档数 = BOOKS 全部条目；配图数 = 各 md 里的本地图片引用（与总集内嵌一致）。"""
    docs, imgs = 0, 0
    for b in books:
        for it in b["items"]:
            docs += 1
            p = os.path.join(onebook.ROOT, it["path"]) if not os.path.isabs(it["path"]) else it["path"]
            if os.path.exists(p):
                md = open(p, encoding="utf-8").read()
                imgs += len(re.findall(r"!\[[^\]]*\]\((?!#)", md))
    return docs, imgs


def book_card(i, b, wide=False):
    items = [it for it in b["items"] if it.get("num")]
    rows = []
    for it in items:
        d = it.get("date", "")
        d = "%s.%s.%s" % (d[:4], d[5:7], d[8:10]) if len(d) == 10 else d
        rows.append(
            '<li><span class="d">%s</span><span class="t">%s</span>'
            '<span class="h">%s</span></li>'
            % (html.escape(d), html.escape(it["title"]), html.escape(it.get("dur", "")))
        )
    link = BOOK_LINK.get(b["id"], "")
    acts = []
    if link and os.path.exists(os.path.join(ROOT, link)):
        acts.append('<a class="btn solid" href="%s">%s →</a>'
                    % (html.escape(link), html.escape(BOOK_LINK_TEXT.get(b["id"], "册子总图"))))
    acts.append('<a class="btn" href="趋势课程笔记总集.html#%s">在总集中阅读</a>' % b["id"])

    return """
<article class="card%s">
  <div class="no">%02d</div>
  <div class="kind">%s</div>
  <h3>%s</h3>
  <p class="who">讲者 <b>%s</b> ｜ 共 <b>%d</b> 讲 ｜ %s</p>
  <p class="desc">%s</p>
  <div class="acts">%s</div>
  <details class="toc"><summary>本册 %d 讲目录</summary><ul class="lect">%s</ul></details>
</article>""" % (
        " wide" if wide else "",
        i + 1, html.escape(KIND.get(b["id"], "")),
        html.escape(b["name"]), html.escape(b["speaker"]), len(items),
        html.escape(b["sub"]), html.escape(b["desc"]),
        "".join(acts), len(items), "".join(rows),
    )


def note_card():
    return """
<article class="card note">
  <div class="kind">使用 · 怎么读</div>
  <h3>三种读法</h3>
  <div class="rows">
    <div class="row"><b>通读</b><span>从总集按专题往下读，每讲开头有一句话主题与「本讲要点」，结尾是时间码索引。</span></div>
    <div class="row"><b>查证</b><span>正文里的时间码是视频播放位置，复制到播放器即可回看原话，判断是否被误读。</span></div>
    <div class="row"><b>取用</b><span>引用时注明讲者与讲次；笔记是观点的整理，不构成投资建议。</span></div>
  </div>
  <div class="acts">
    <a class="btn solid" href="趋势课程笔记总集.html">打开总集 →</a>
    <a class="btn" href="投资行为学/investor-behavior-notes/report.html">先看行动清单</a>
  </div>
</article>"""


def build():
    books = onebook.BOOKS
    lectures, minutes, first, last = stat_cards(books)
    docs, imgs = count_docs_imgs(books)
    hours = minutes / 60.0

    cards = "\n".join(book_card(i, b) for i, b in enumerate(books))
    cards += "\n" + note_card()

    doc = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>趋势知识圈 · 2026 课程笔记</title>
<style>%s</style>
</head>
<body>
<button class="theme" id="themeBtn" title="切换明暗" aria-label="切换明暗">◐</button>
<div class="wrap">

<header class="hero">
  <div class="kicker">Trend Circle · 2026 Lecture Notes</div>
  <h1>把一年的课，<br>整理成<em>一套能查的书</em></h1>
  <p class="lede">
    2026 年 4 月到 12 月，五个专题、%d 场讲座，逐句转写、按主题重组，配上幻灯片截图与时间码。
    每篇都能回到原视频核对，每册都能从头读到尾。
  </p>
  <div class="stats">
    <div class="stat"><span class="n">%d<small>讲</small></span><span class="k">讲座场次</span></div>
    <div class="stat"><span class="n">5<small>册</small></span><span class="k">专题分册</span></div>
    <div class="stat"><span class="n">%d<small>张</small></span><span class="k">幻灯片配图</span></div>
    <div class="stat"><span class="n">%.0f<small>小时</small></span><span class="k">原始时长</span></div>
    <div class="stat"><span class="n" style="font-size:22px">%s – %s</span><span class="k">时间跨度</span></div>
  </div>

  <a class="entry" href="趋势课程笔记总集.html">
    <span class="ic">▤</span>
    <span class="tx">
      <span class="tt">打开总集 · 单文件阅读器</span>
      <span class="st">五册 %d 篇全文 + %d 张配图内嵌在一个 HTML 里，左栏大纲、顶部切换专题，离线可读</span>
    </span>
    <span class="go">直接进入 →</span>
  </a>
</header>

<div class="sec-h"><h2>五 册 分 册</h2><span>按主题独立成册，各自有总图与阅读版</span></div>
<div class="grid">
%s
</div>

<footer>
  <strong>怎么读</strong>：想通读用总集；想按主题查用分册，分册首页有每讲的一句话主题与时间轴。<br>
  <strong>关于内容</strong>：正文是讲者观点的结构化整理，不代表整理者立场；时间码为视频播放时间，可回看核对。<br>
  <strong>关于误差</strong>：内容来自离线语音转写，同音异形错误已尽力校正，不确定处保留原样或标注「转写存疑」。<br>
  <span style="opacity:.85">整理于 2026-12-12 ｜ 图片均为课程幻灯片截图，仅作阅读辅助</span>
</footer>

</div>
<script>
(function(){
  var K='tc-home-theme', root=document.documentElement, btn=document.getElementById('themeBtn');
  function set(t){ root.setAttribute('data-theme',t); btn.textContent = (t==='dark'?'☀':'◐'); }
  var saved=null; try{ saved=localStorage.getItem(K); }catch(e){}
  var dark = saved ? saved==='dark' : (window.matchMedia && matchMedia('(prefers-color-scheme:dark)').matches);
  set(dark?'dark':'light');
  btn.addEventListener('click', function(){
    var next = root.getAttribute('data-theme')==='dark' ? 'light' : 'dark';
    set(next);
    try{ localStorage.setItem(K,next); }catch(e){}
  });
})();
</script>
</body>
</html>
""" % (
        CSS, lectures,
        lectures,
        imgs,
        hours,
        first[:7].replace("-", "."), last[:7].replace("-", "."),
        docs,
        imgs,
        cards,
    )

    open(OUT, "w", encoding="utf-8").write(doc)
    print("written:", OUT, len(doc.encode()), "bytes")
    print("lectures=%d minutes=%d (%.1fh) span=%s..%s" % (lectures, minutes, hours, first, last))


if __name__ == "__main__":
    build()
