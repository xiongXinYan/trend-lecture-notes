#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
把五册课程笔记合并成一个单文件 HTML 阅读器。

版式：顶部专题 tab + 左侧大纲树 + 右侧正文，语雀式阅读体验。
正文按需渲染：每篇笔记的 HTML 预先放进 <template>，点击时才注入 #doc，
避免一次性渲染全部篇目（约 1.2MB Markdown）造成卡顿。

用法：python _work/build/onebook.py
输出：<项目根>/趋势课程笔记总集.html
"""
import os, re, sys, html, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notebook as nb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "趋势课程笔记总集.html")

H = "历史专题/geopolitics-lecture-notes"
B = "投资行为学/investor-behavior-notes"
P = "政策与理论/policy-theory-notes"
T = "新技术新产业/tech-industry-notes"
M = "宏观与市场/macro-market-notes"

# ---------------------------------------------------------------- 手册清单
BOOKS = [
    {
        "id": "history", "name": "历史专题", "speaker": "轩逸",
        "sub": "国际关系与历史 · 七讲", "desc": "同一个问题的七次演算：1991 年那套秩序以什么方式散架。",
        "items": [
            {"slug": "readme",  "path": f"{H}/README.md", "title": "总纲：七讲的方法与接点", "kind": "meta", "date": "", "dur": ""},
            {"slug": "l01", "path": f"{H}/lectures/01-iran.md", "title": "伊朗", "num": "01", "date": "2026-05-26", "dur": "116 分钟"},
            {"slug": "l02", "path": f"{H}/lectures/02-japan.md", "title": "日本", "num": "02", "date": "2026-06-30", "dur": "110 分钟"},
            {"slug": "l03", "path": f"{H}/lectures/03-russia-ukraine.md", "title": "俄乌", "num": "03", "date": "2026-08-04", "dur": "141 分钟"},
            {"slug": "l04", "path": f"{H}/lectures/04-immigration-and-whites.md", "title": "移民及白人", "num": "04", "date": "2026-09-08", "dur": "124 分钟"},
            {"slug": "l05", "path": f"{H}/lectures/05-midterms.md", "title": "中期选举", "num": "05", "date": "2026-10-13", "dur": "127 分钟"},
            {"slug": "l06", "path": f"{H}/lectures/06-france.md", "title": "法国", "num": "06", "date": "2026-11-03", "dur": "123 分钟"},
            {"slug": "l07", "path": f"{H}/lectures/07-post-midterms-two.md", "title": "中期选举之后", "num": "07", "date": "2026-11-24", "dur": "62 分钟"},
            {"slug": "glossary", "path": f"{H}/appendix/glossary.md", "title": "附录：术语表", "kind": "meta", "date": "", "dur": ""},
        ],
    },
    {
        "id": "behavior", "name": "投资行为学", "speaker": "陈晓丹",
        "sub": "行为金融 · 七讲", "desc": "先看清自己在什么市场里，再看清自己为什么会判断错。",
        "items": [
            {"slug": "l00", "path": f"{B}/00-总览与知识框架.md", "title": "总览与知识框架", "kind": "meta", "date": "", "dur": ""},
            {"slug": "l03", "path": f"{B}/03-A股市场回顾2009-2026-涅槃之路.md", "title": "A股市场回顾（上）：涅槃之路", "num": "03", "date": "2026-05-12", "dur": "125 分钟"},
            {"slug": "l08", "path": f"{B}/08-A股市场回顾下-潮起潮落研鉴时代.md", "title": "A股市场回顾（下）：潮起潮落", "num": "08", "date": "2026-06-16", "dur": "135 分钟"},
            {"slug": "l13", "path": f"{B}/13-投资行为决策解析-四类心理偏差.md", "title": "投资行为决策解析：四类心理偏差", "num": "13", "date": "2026-07-21", "dur": "120 分钟"},
            {"slug": "l18", "path": f"{B}/18-知易行难-四类心理偏好.md", "title": "知易行难：四类心理偏好", "num": "18", "date": "2026-08-25", "dur": "131 分钟"},
            {"slug": "l23", "path": f"{B}/23-那些非理性时刻-市场异象与因子模型.md", "title": "那些非理性时刻：异象与因子模型", "num": "23", "date": "2026-09-29", "dur": "107 分钟"},
            {"slug": "l28", "path": f"{B}/28-神奇的日历效应-市场的时间密码.md", "title": "神奇的日历效应：市场的时间密码", "num": "28", "date": "2026-11-10", "dur": "94 分钟"},
            {"slug": "l33", "path": f"{B}/33-指数化投资的逻辑-从选股到资产配置.md", "title": "指数化投资的逻辑：从选股到资产配置", "num": "33", "date": "2026-12-15", "dur": "115 分钟"},
            {"slug": "actions", "path": f"{B}/行动清单-汇总.md", "title": "附录：行动清单", "kind": "meta", "date": "", "dur": ""},
            {"slug": "coverage", "path": f"{B}/来源覆盖报告.md", "title": "附录：来源覆盖报告", "kind": "meta", "date": "", "dur": ""},
        ],
    },
    {
        "id": "policy", "name": "政策与理论", "speaker": "张子彤",
        "sub": "新结构经济学 · 六讲", "desc": "中国怎么做、别人怎么说：从五年规划到中国崩溃论的账本。",
        "items": [
            {"slug": "readme", "path": f"{P}/README.md", "title": "总纲：六讲的方法与接点", "kind": "meta", "date": "", "dur": ""},
            {"slug": "l01", "path": f"{P}/lectures/01-five-year-plans.md", "title": "从十五计划到十五规划", "num": "01", "date": "2026-05-19", "dur": "145 分钟"},
            {"slug": "l02", "path": f"{P}/lectures/02-state-owned-economy.md", "title": "国有经济的功能与定位", "num": "02", "date": "2026-06-23", "dur": "151 分钟"},
            {"slug": "l03", "path": f"{P}/lectures/03-century-change.md", "title": "百年未有之大变局的经济学解释", "num": "03", "date": "2026-07-28", "dur": "144 分钟"},
            {"slug": "l04", "path": f"{P}/lectures/04-effective-market-1.md", "title": "有为＋有效市场（上）", "num": "04", "date": "2026-09-01", "dur": "145 分钟"},
            {"slug": "l05", "path": f"{P}/lectures/05-effective-market-2.md", "title": "有为＋有效市场（下）", "num": "05", "date": "2026-10-20", "dur": "130 分钟"},
            {"slug": "l06", "path": f"{P}/lectures/06-china-collapse.md", "title": "中国崩溃论的账本", "num": "06", "date": "2026-12-01", "dur": "108 分钟"},
        ],
    },
    {
        "id": "tech", "name": "新技术新产业", "speaker": "伊凡 × 王志总 · 尹路",
        "sub": "产业与算力 · 六讲", "desc": "瓶颈到底在哪一层：从 AI 进化到大模型尾声与具身智能的火与冰。",
        "items": [
            {"slug": "readme", "path": f"{T}/README.md", "title": "总纲：六讲的方法与接点", "kind": "meta", "date": "", "dur": ""},
            {"slug": "l01", "path": f"{T}/lectures/01-ai-evolution.md", "title": "AI 进化论", "num": "01", "date": "2026-05-07", "dur": "130 分钟"},
            {"slug": "l02", "path": f"{T}/lectures/02-semiconductors.md", "title": "重建与引领：半导体", "num": "02", "date": "2026-06-09", "dur": "161 分钟"},
            {"slug": "l03", "path": f"{T}/lectures/03-commercial-space.md", "title": "商业航天：雄心与软肋", "num": "03", "date": "2026-07-14", "dur": "152 分钟"},
            {"slug": "l04", "path": f"{T}/lectures/04-waic-ai.md", "title": "十万平米 WAIC 背后", "num": "04", "date": "2026-08-18", "dur": "166 分钟"},
            {"slug": "l05", "path": f"{T}/lectures/05-aidc.md", "title": "AIDC：万亿新基建何时休", "num": "05", "date": "2026-09-22", "dur": "145 分钟"},
            {"slug": "l06", "path": f"{T}/lectures/06-embodied-ai.md", "title": "具身智能：火与冰", "num": "06", "date": "2026-11-17", "dur": "128 分钟"},
        ],
    },
    {
        "id": "macro", "name": "宏观与市场", "speaker": "陈鹏（鹏哥）",
        "sub": "货币与周期 · 七讲", "desc": "钱怎么流：从利空去哪了，到认知的转折点为什么还没到。",
        "items": [
            {"slug": "readme", "path": f"{M}/README.md", "title": "总纲：七讲的方法与接点", "kind": "meta", "date": "", "dur": ""},
            {"slug": "l01", "path": f"{M}/lectures/01-where-did-bad-news-go.md", "title": "说好的利空去哪了", "num": "01", "date": "2026-04-28", "dur": "134 分钟"},
            {"slug": "l02", "path": f"{M}/lectures/02-japan-lesson.md", "title": "知兴替，明得失（日本）", "num": "02", "date": "2026-06-02", "dur": "149 分钟"},
            {"slug": "l03", "path": f"{M}/lectures/03-market-divergence.md", "title": "取次花丛且回顾", "num": "03", "date": "2026-07-07", "dur": "144 分钟"},
            {"slug": "l04", "path": f"{M}/lectures/04-red-flag.md", "title": "红旗还能多久", "num": "04", "date": "2026-08-11", "dur": "113 分钟"},
            {"slug": "l05", "path": f"{M}/lectures/05-inflation.md", "title": "讲讲通胀", "num": "05", "date": "2026-09-15", "dur": "143 分钟"},
            {"slug": "l06", "path": f"{M}/lectures/06-observation.md", "title": "观察", "num": "06", "date": "2026-10-27", "dur": "132 分钟"},
            {"slug": "l07", "path": f"{M}/lectures/07-cognition-and-market.md", "title": "认知与市场", "num": "07", "date": "2026-12-08", "dur": "126 分钟"},
        ],
    },
]



def clean_md(md):
    """合并阅读器的正文预处理：
    1) 去掉手写的「## 目录」小节（与左侧大纲重复，且其中的锚点在单文件里失效）；
    2) 把 [文字](目标) 还原为纯文本（单文件里没有对应的 md 文件与锚点）。
    """
    lines = md.split("\n")
    out, i = [], 0
    while i < len(lines):
        s = lines[i].strip()
        mtoc = re.match(r"^(#{1,3})\s*目\s*录\s*$", s)
        if mtoc:
            lvl = len(mtoc.group(1))
            i += 1
            while i < len(lines):
                m = re.match(r"^(#{1,6})\s", lines[i].strip())
                if m and len(m.group(1)) <= lvl:
                    break
                i += 1
            continue
        out.append(lines[i])
        i += 1
    md = "\n".join(out)
    md = re.sub(r"(?<!!)\[([^\]]+)\]\([^)]*\)", r"\1", md)
    return md


def embed_images(md, md_path):
    """把 md 里引用的本地图片转成 base64 内嵌，保证总集是真正的单文件。"""
    import base64, mimetypes
    base = os.path.dirname(md_path)

    def repl(m):
        alt, src = m.group(1), m.group(2)
        if src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        ap = os.path.normpath(os.path.join(base, src))
        if not os.path.exists(ap):
            sys.stderr.write("MISSING IMG: %s (in %s)\n" % (ap, md_path))
            return m.group(0)
        mt = mimetypes.guess_type(ap)[0] or "image/jpeg"
        b64 = base64.b64encode(open(ap, "rb").read()).decode("ascii")
        return "![%s](data:%s;base64,%s)" % (alt, mt, b64)

    return re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", repl, md)


def load_books():
    """读取 md 并渲染，返回 (books_json, templates_html, stats)"""
    out_books, tpls, stat = [], [], {"docs": 0, "src": 0, "html": 0}
    for b in BOOKS:
        items = []
        for it in b["items"]:
            p = os.path.join(ROOT, it["path"])
            if not os.path.exists(p):
                sys.stderr.write("MISSING: %s\n" % p)
                continue
            md = open(p, encoding="utf-8").read()
            md = clean_md(md)
            md = embed_images(md, p)
            docid = b["id"] + "-" + it["slug"]
            body, toc = nb.render_md(md, docid)
            # 正文里的第一个 h1 作为标题的兜底
            title = it.get("title") or ""
            out_books_tpl = body
            tpls.append('<template id="tpl-%s">%s</template>' % (docid, out_books_tpl))
            stat["docs"] += 1
            stat["src"] += len(md.encode("utf-8"))
            stat["html"] += len(body.encode("utf-8"))
            items.append({
                "id": docid,
                "slug": it["slug"],
                "title": title,
                "num": it.get("num", ""),
                "kind": ("toc" if it["slug"] in ("readme", "l00")
                         else "appendix" if it["slug"] in ("glossary", "actions", "coverage")
                         else "lecture"),
                "date": it.get("date", ""),
                "dur": ("" if it.get("dur", "") in ("—", "-", "") else it.get("dur", "")),
            })
        out_books.append({
            "id": b["id"], "name": b["name"], "speaker": b["speaker"],
            "sub": b["sub"], "desc": b["desc"], "items": items,
        })
    return out_books, "\n".join(tpls), stat


CSS = r"""
:root{
  --bg:#fbfaf7; --paper:#ffffff; --ink:#1d2229; --dim:#4a5563; --faint:#868f9c;
  --line:#e4dfd6; --line2:#efeae1; --accent:#9c6b18; --accent2:#2f5f8a;
  --quote:#f6f2e8; --side:#f7f4ee; --hover:#efe9dd; --sel:#f0e6d2;
  --code:#f4f1ea; --shadow:0 1px 2px rgba(29,34,41,.04),0 8px 28px -18px rgba(29,34,41,.28);
  --read:16.5px;
}
html[data-theme="dark"]{
  --bg:#191b20; --paper:#20232a; --ink:#e3ded2; --dim:#a8b0bd; --faint:#7d8794;
  --line:#323640; --line2:#2a2e37; --accent:#d3a35c; --accent2:#7fa8cf;
  --quote:#262a32; --side:#1c1f25; --hover:#272b33; --sel:#332b20;
  --code:#262a32; --shadow:0 1px 2px rgba(0,0,0,.3),0 8px 28px -18px rgba(0,0,0,.7);
}
*{box-sizing:border-box}
html,body{height:100%}
body{
  margin:0;background:var(--bg);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",-apple-system,"Segoe UI",sans-serif;
  -webkit-font-smoothing:antialiased;overflow:hidden;
}
.app{display:flex;flex-direction:column;height:100vh}

/* ---------------- top bar ---------------- */
.top{
  flex:0 0 auto;height:58px;display:flex;align-items:center;gap:18px;padding:0 20px;
  min-width:0;overflow:hidden;
  background:var(--paper);border-bottom:1px solid var(--line);position:relative;z-index:30;
}
.brand{display:flex;align-items:baseline;gap:9px;white-space:nowrap;user-select:none}
.brand b{font-size:15px;letter-spacing:.02em}
.brand span{font-size:11.5px;color:var(--faint);letter-spacing:.14em;text-transform:uppercase}
.tabs{display:flex;flex:0 1 auto;min-width:0;align-items:center;gap:2px;background:var(--bg);
  border:1px solid var(--line);border-radius:8px;padding:3px;overflow-x:auto;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.tab{
  appearance:none;border:0;background:transparent;color:var(--dim);cursor:pointer;
  font:inherit;font-size:13.5px;padding:7px 14px;border-radius:6px;white-space:nowrap;
  transition:background .18s ease,color .18s ease;
}
.tab:hover{background:var(--hover);color:var(--ink)}
.tab[aria-selected="true"]{background:var(--paper);color:var(--ink);font-weight:700;
  box-shadow:0 1px 3px rgba(29,34,41,.12)}
.tools{margin-left:auto;display:flex;flex:0 0 auto;align-items:center;gap:8px;min-width:0}
.search{
  display:flex;align-items:center;gap:6px;background:var(--bg);border:1px solid var(--line);
  border-radius:8px;padding:0 10px;height:34px;
}
.search input{
  border:0;outline:0;background:transparent;color:var(--ink);font:inherit;font-size:13px;
  width:150px;
}
.search input::placeholder{color:var(--faint)}
.iconbtn{
  appearance:none;border:1px solid var(--line);background:var(--paper);color:var(--dim);
  border-radius:8px;height:34px;min-width:34px;padding:0 9px;cursor:pointer;font:inherit;
  font-size:13px;line-height:1;display:inline-flex;align-items:center;justify-content:center;
  transition:all .18s ease;
}
.iconbtn:hover{color:var(--accent);border-color:var(--accent)}

/* ---------------- layout ---------------- */
.wrap{flex:1 1 auto;display:flex;min-height:0;min-width:0;overflow:hidden}

/* ---------------- sidebar ---------------- */
.side{
  position:relative;
  flex:0 0 288px;width:288px;background:var(--side);border-right:1px solid var(--line);
  display:flex;flex-direction:column;min-height:0;
}
/* 大纲右上角的收起按钮（窄屏用抽屉，不显示） */
.sidefold{
  display:none;
  position:absolute;right:10px;top:10px;z-index:3;
  width:26px;height:26px;min-width:0;padding:0;font-size:12px;border-radius:6px;
}
.side-head{padding:16px 18px 12px;border-bottom:1px solid var(--line2)}
.side-head h2{
  font-size:14.5px;margin:0 0 4px;font-weight:700;letter-spacing:.01em;
  display:flex;align-items:center;gap:7px;padding-right:34px;
}
.side-head h2 .dot{width:6px;height:6px;border-radius:50%;background:var(--accent);flex:0 0 auto}
.side-head p{margin:0;font-size:11.5px;color:var(--faint);line-height:1.6}
.tree{flex:1 1 auto;overflow-y:auto;overscroll-behavior:contain;padding:8px 8px 40px}
.tree::-webkit-scrollbar,.content::-webkit-scrollbar{width:9px}
.tree::-webkit-scrollbar-thumb,.content::-webkit-scrollbar-thumb{
  background:#cfc7b8;border-radius:9px;border:2px solid transparent;background-clip:content-box}
html[data-theme="dark"] .tree::-webkit-scrollbar-thumb,
html[data-theme="dark"] .content::-webkit-scrollbar-thumb{background:#3d434e;background-clip:content-box}

.tgroup{margin:2px 0 10px}
.tgroup-t{
  font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--faint);
  padding:8px 10px 6px;font-weight:700;
}
.docrow{
  display:flex;align-items:center;gap:8px;width:100%;text-align:left;appearance:none;border:0;
  background:transparent;color:var(--dim);font:inherit;font-size:13.5px;cursor:pointer;
  padding:7px 10px;border-radius:6px;line-height:1.45;transition:background .15s,color .15s;
}
.docrow:hover{background:var(--hover);color:var(--ink)}
.docrow.active{background:var(--sel);color:var(--ink);font-weight:700}
.docrow .n{
  flex:0 0 auto;font-size:10.5px;font-weight:700;color:var(--faint);
  font-variant-numeric:tabular-nums;letter-spacing:.04em;min-width:17px;
}
.docrow.active .n{color:var(--accent)}
.docrow .t{flex:1 1 auto;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.docrow .c{flex:0 0 auto;font-size:10px;color:var(--faint)}
.docrow.meta .t{color:var(--faint);font-size:12.5px}

.outline{margin:2px 0 10px 10px;padding-left:9px;border-left:1px solid var(--line);
  display:none;animation:slideIn .22s ease}
.docblock.open .outline{display:block}
@keyframes slideIn{from{opacity:0;transform:translateY(-3px)}to{opacity:1;transform:none}}
.olink{
  display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;
  width:100%;text-align:left;appearance:none;border:0;background:transparent;
  color:var(--dim);font:inherit;font-size:12.5px;line-height:1.45;cursor:pointer;
  padding:5px 8px;border-radius:5px;
  transition:background .15s,color .15s;
}
.olink:hover{background:var(--hover);color:var(--ink)}
.olink.on{color:var(--accent);font-weight:700;background:var(--sel)}
.olink.h3{padding-left:20px;font-size:12px;color:var(--dim);opacity:.88}
.olink.h3.on{opacity:1}

/* ---------------- content ---------------- */
.content{
  flex:1 1 auto;overflow-y:auto;overscroll-behavior:contain;position:relative;
  scroll-behavior:auto;background:var(--bg);
}
.progress{position:sticky;top:0;left:0;height:2px;z-index:25;background:transparent}
.progress i{display:block;height:2px;width:0;background:var(--accent);transition:width .12s linear}
.doc-wrap{max-width:1040px;margin:0 auto;padding:34px 32px 90px}
article.doc{
  background:var(--paper);border:1px solid var(--line);border-radius:4px;
  padding:54px 62px 66px;box-shadow:var(--shadow);
  font-size:var(--read);line-height:1.88;color:var(--ink);
  animation:fadeIn .28s ease;
}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
article.doc.empty{color:var(--faint);text-align:center;padding:120px 40px;font-size:14px}

article.doc h1{
  font-size:clamp(25px,3.4vw,33px);line-height:1.4;font-weight:700;margin:0 0 22px;
  padding-bottom:22px;border-bottom:2px solid var(--ink);letter-spacing:-.01em;
}
article.doc h2{
  font-size:21px;font-weight:700;margin:52px 0 16px;padding-left:13px;
  border-left:4px solid var(--accent);line-height:1.55;scroll-margin-top:26px;
  transition:background .4s ease;
}
article.doc h2.flash{background:var(--sel);box-shadow:-6px 0 0 var(--sel),6px 0 0 var(--sel)}
article.doc h3{
  font-size:17px;font-weight:700;margin:34px 0 10px;color:var(--accent2);
  line-height:1.6;scroll-margin-top:26px;transition:background .4s ease;
}
article.doc h3.flash{background:var(--sel);box-shadow:-5px 0 0 var(--sel),5px 0 0 var(--sel)}
article.doc h4{font-size:15.5px;margin:22px 0 8px;color:var(--dim)}
article.doc p{margin:0 0 17px}
article.doc strong{font-weight:700;color:var(--ink)}
article.doc a{color:var(--accent2);text-decoration:none;border-bottom:1px solid rgba(47,95,138,.35)}
article.doc a:hover{color:var(--accent);border-bottom-color:var(--accent)}
article.doc blockquote{
  margin:20px 0;padding:16px 20px;background:var(--quote);border-left:3px solid var(--accent);
  border-radius:0 3px 3px 0;color:var(--dim);font-size:calc(var(--read) - 1px);line-height:1.9;
}
article.doc blockquote p:last-child{margin-bottom:0}
article.doc figure.fig{margin:26px 0 30px;max-width:100%}
article.doc figure.fig img{display:block;width:auto;max-width:100%;height:auto;margin:0 auto;
  border:1px solid var(--line);border-radius:4px;background:var(--paper);
  box-shadow:0 1px 2px rgba(0,0,0,.05)}
article.doc figure.fig figcaption{margin-top:9px;font-size:12.5px;line-height:1.7;
  color:var(--faint);text-align:center}
article.doc img{max-width:100%;height:auto}
article.doc hr{display:none}
article.doc ul,article.doc ol{margin:0 0 18px;padding-left:24px}
article.doc li{margin-bottom:8px}
article.doc li>ul,article.doc li>ol{margin-top:8px}
article.doc code{
  background:var(--code);border:1px solid var(--line2);border-radius:3px;
  padding:1px 5px;font-family:"Cascadia Mono","IBM Plex Mono",Consolas,monospace;
  font-size:.86em;
}
article.doc pre{
  margin:20px 0;padding:16px 18px;background:var(--code);border:1px solid var(--line2);
  border-radius:4px;overflow-x:auto;line-height:1.55;
}
article.doc pre code{background:none;border:0;padding:0;font-size:12.5px;white-space:pre}
article.doc .tw{margin:20px 0;overflow-x:auto;border:1px solid var(--line);border-radius:4px}
article.doc table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.7}
article.doc th,article.doc td{
  border-bottom:1px solid var(--line2);border-right:1px solid var(--line2);
  padding:9px 13px;text-align:left;vertical-align:top;
}
article.doc th{background:var(--quote);font-weight:700;white-space:nowrap;font-size:13.5px}
article.doc tr:last-child td{border-bottom:0}
article.doc th:last-child,article.doc td:last-child{border-right:0}

/* 时间码：等宽灰字，句中不折行 */
article.doc .tc{
  font-family:"Cascadia Mono","IBM Plex Mono",Consolas,monospace;
  font-size:.88em;color:var(--faint);white-space:nowrap;letter-spacing:.01em;
}
/* 提示块：note 口径与免责 / tip 延伸 / warn 风险 */
article.doc .note,article.doc .tip,article.doc .warn{
  margin:20px 0;padding:14px 18px;background:var(--quote);
  border-left:3px solid var(--accent2);border-radius:0 3px 3px 0;
  font-size:calc(var(--read) - 2px);line-height:1.85;color:var(--dim);
}
article.doc .tip{border-left-color:var(--accent)}
article.doc .warn{border-left-color:#b4553f}
article.doc .note b,article.doc .tip b,article.doc .warn b{color:var(--ink);font-weight:700}
article.doc .note p:last-child,article.doc .tip p:last-child,article.doc .warn p:last-child{margin-bottom:0}

/* doc pager —— 底部上/下一讲：不着卡的极简链接，hover 才浮出底色 */
.pager{max-width:976px;margin:28px auto 0;padding:16px 12px 4px;display:flex;gap:8px;
  border-top:1px solid var(--line)}
.pager a{
  flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:5px;
  padding:11px 10px 12px;border-radius:8px;border:0;background:transparent;
  text-decoration:none;color:var(--dim);transition:background .18s ease;
}
.pager a:hover{background:var(--hover)}
.pager a.off{opacity:.45;pointer-events:none}
.pager .k{font-size:10.5px;letter-spacing:.14em;color:var(--faint);transition:color .18s ease}
.pager .v{
  font-size:14.5px;font-weight:700;color:var(--ink);line-height:1.5;
  display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;
  transition:color .18s ease;
}
.pager a:hover .k{color:var(--dim)}
.pager a:hover .v{color:var(--accent)}
.pager a.next{text-align:right;align-items:flex-end}

/* search results */
.sres{padding:6px 8px}
.sres-h{font-size:10.5px;letter-spacing:.14em;color:var(--faint);text-transform:uppercase;
  padding:12px 10px 4px;font-weight:700}
.sres-empty{padding:40px 16px;text-align:center;color:var(--faint);font-size:13px;line-height:1.8}

/* toast / back to top */
.totop{
  position:fixed;right:26px;bottom:26px;width:38px;height:38px;border-radius:50%;
  border:1px solid var(--line);background:var(--paper);color:var(--dim);cursor:pointer;
  display:none;align-items:center;justify-content:center;font-size:15px;z-index:40;
  box-shadow:var(--shadow);
}
.totop.show{display:flex}
.totop:hover{color:var(--accent);border-color:var(--accent)}

.navbtn{display:none}
.sideopen{display:none}
.scrim{display:none;position:fixed;inset:58px 0 0 0;background:rgba(20,24,30,.38);z-index:34}

/* 侧栏折叠（桌面）：用负外边距整体滑出视口，宽度不变、内容不重排 */
@media (min-width:781px){
  .sidefold{display:inline-flex}
  .side{transition:margin-left .28s cubic-bezier(.4,0,.2,1)}
  body.side-off .side{margin-left:-288px}
  body.side-off .side-head,body.side-off .tree,body.side-off .sidefold{opacity:0;transition:opacity .12s linear}
  /* 收起后浮在左上角的展开把手 */
  .sideopen{
    display:inline-flex;position:fixed;left:10px;top:68px;z-index:26;
    width:28px;height:28px;min-width:0;padding:0;font-size:12px;border-radius:7px;
    box-shadow:0 1px 3px rgba(0,0,0,.10);
  }
  body:not(.side-off) .sideopen{display:none}
}
@media (min-width:781px) and (max-width:1000px){
  body.side-off .side{margin-left:-250px}
}

/* ---------------- 首页（封面） ---------------- */
.home{position:fixed;inset:0;z-index:60;background:var(--bg);overflow-y:auto;overflow-x:hidden;display:none}
body.at-home .home{display:block}
.home::-webkit-scrollbar{width:9px}
.home::-webkit-scrollbar-thumb{background:#cfc7b8;border-radius:9px;border:2px solid transparent;background-clip:content-box}
html[data-theme="dark"] .home::-webkit-scrollbar-thumb{background:#3d434e;background-clip:content-box}
.home-top{
  position:sticky;top:0;z-index:3;display:flex;align-items:center;justify-content:space-between;gap:14px;
  padding:14px 26px;background:var(--bg);
}
.ht-brand{display:flex;align-items:baseline;gap:9px;user-select:none}
.ht-brand b{font-size:15px;letter-spacing:.02em}
.ht-brand span{font-size:11.5px;color:var(--faint);letter-spacing:.14em;text-transform:uppercase}
.ht-tools{display:flex;align-items:center;gap:8px}
.hwrap{max-width:1060px;margin:0 auto;padding:44px 26px 70px}
.hkick{
  display:flex;align-items:center;gap:12px;margin-bottom:4px;
  font-size:11.5px;letter-spacing:.2em;text-transform:uppercase;color:var(--accent);
}
.hkick::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
.hwrap h1{
  margin:20px 0 0;font-family:"Noto Serif SC","Songti SC","SimSun",Georgia,serif;
  font-size:50px;line-height:1.25;font-weight:600;letter-spacing:.01em;
}
.hwrap h1 em{font-style:normal;color:var(--accent)}
.hlede{margin:18px 0 0;max-width:640px;color:var(--dim);font-size:16px;line-height:1.95}
.hlede b{color:var(--ink);font-weight:600}
.hstats{display:flex;flex-wrap:wrap;margin:40px 0 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.hstat{flex:1 1 118px;padding:17px 4px 15px;border-right:1px solid var(--line)}
.hstat:last-child{border-right:0}
.hstat .n{display:block;font-family:Georgia,"Noto Serif SC",serif;font-size:27px;line-height:1.15;font-weight:600}
.hstat .n small{font-size:13px;color:var(--faint);margin-left:3px;font-family:inherit}
.hstat .k{display:block;margin-top:5px;font-size:11.5px;color:var(--faint);letter-spacing:.06em}
.hsec{display:flex;align-items:baseline;gap:12px;margin:50px 0 16px;padding-bottom:11px;border-bottom:1px solid var(--line)}
.hsec h2{margin:0;font-size:12.5px;font-weight:700;letter-spacing:.16em;color:var(--dim)}
.hsec span{font-size:12px;color:var(--faint)}
.hgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.hcard{
  position:relative;appearance:none;display:block;width:100%;text-align:left;cursor:pointer;
  font:inherit;color:inherit;background:var(--paper);
  border:1px solid var(--line);border-top:2px solid rgba(156,107,24,.45);border-radius:4px;
  padding:22px 24px 18px;
  display:flex;flex-direction:column;
  transition:border-color .18s ease,transform .18s ease,box-shadow .18s ease;
}
.hcard:hover{border-color:var(--accent);transform:translateY(-2px);box-shadow:var(--shadow)}
.hcard:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.hcard .no{
  position:absolute;right:20px;top:14px;font-family:Georgia,serif;font-size:36px;line-height:1;
  color:var(--line);user-select:none;letter-spacing:-.02em;
}
.hcard .kind{font-size:11px;letter-spacing:.14em;color:var(--accent)}
.hcard h3{margin:9px 0 0;font-family:"Noto Serif SC","Songti SC",Georgia,serif;font-size:21px;font-weight:600;line-height:1.4}
.hcard .who{margin:6px 0 0;font-size:12.5px;color:var(--faint)}
.hcard .who b{color:var(--dim);font-weight:600}
.hcard .desc{margin:12px 0 0;font-size:13.5px;color:var(--dim);line-height:1.8}
.hcard .go{display:flex;align-items:center;justify-content:space-between;margin-top:auto;padding-top:14px;font-size:12.5px;color:var(--accent)}
.hcard .go i{font-style:normal;color:var(--faint);font-size:11.5px}
.hcard.note{background:var(--quote);border-top-color:rgba(156,107,24,.3);cursor:default}
.hcard.note h3{font-size:19px}
.hcard.note:hover{transform:none;box-shadow:none;border-color:var(--line)}
.hcard.note .rows{margin:6px 0 0;font-size:12.5px;color:var(--dim);line-height:1.72}
.hcard.note .rows div{display:flex;gap:8px;padding:2px 0;border-bottom:1px dotted var(--line2)}
.hcard.note .rows div:last-child{border-bottom:0}
.hcard.note .rows b{flex:0 0 34px;color:var(--accent);font-weight:600}
.hcard.note .rows span{flex:1;min-width:0}
.hrecent{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.hrec{
  appearance:none;border:1px solid var(--line);background:var(--paper);border-radius:3px;
  padding:11px 13px 12px;text-align:left;font:inherit;color:inherit;cursor:pointer;
  transition:border-color .16s ease,transform .16s ease;
}
.hrec:hover{border-color:var(--accent);transform:translateY(-1px)}
.hrec .d{display:block;font-size:10.5px;color:var(--faint);font-variant-numeric:tabular-nums;letter-spacing:.04em}
.hrec .t{
  display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;
  margin-top:5px;font-size:13px;color:var(--dim);line-height:1.55;
}
.hrec:hover .t{color:var(--ink)}
.hfoot{
  margin:56px 0 0;padding-top:20px;border-top:1px solid var(--line);
  font-size:12.5px;color:var(--faint);line-height:2;
}
.hfoot b{color:var(--dim);font-weight:600}
.brand{cursor:pointer}
.brand:hover b{color:var(--accent)}
.homebtn{display:none}

@media (max-width:1000px){
  .side{flex-basis:250px;width:250px}
  article.doc{padding:38px 30px 48px}
  .search input{width:110px}
}
@media (max-width:780px){
  .side{
    position:fixed;left:0;top:58px;bottom:0;z-index:35;transform:translateX(-100%);
    transition:transform .24s ease;box-shadow:0 0 40px rgba(0,0,0,.18);
  }
  body.nav-open .side{transform:none}
  body.nav-open .scrim{display:block}
  .navbtn{display:inline-flex!important}
  .top{gap:10px;padding:0 12px}
  .search{display:none}
  .tools .iconbtn{display:none}
  .tools #themebtn{display:inline-flex}
  .brand{display:none}
  .tabs{flex:1 1 auto}
  .tab{padding:6px 10px;font-size:13px}
  .brand span{display:none}
  article.doc{padding:28px 20px 40px}
  .doc-wrap{padding:18px 12px 60px}
  .homebtn{display:inline-flex!important}
  .home-top{padding:11px 14px}
  .hwrap{padding:30px 16px 56px}
  .hwrap h1{font-size:30px}
  .hlede{font-size:14.5px}
  .hgrid{grid-template-columns:minmax(0,1fr);gap:12px}
  .hcard{padding:18px 18px 15px}
  .hcard h3{font-size:19px}
  .hstat{flex:1 1 45%}
  .hstat:nth-child(2n){border-right:0}
  .hstat:last-child{flex:1 1 100%;border-top:1px solid var(--line)}
  .hsec{margin-top:38px}
  .hrecent{grid-template-columns:repeat(2,minmax(0,1fr))}
}
"""

JS = r"""
(function(){
  var DATA = window.__DATA__;
  var state = { book: null, doc: null, activeH2: '', outlineCache: {} };

  var tabsEl   = document.getElementById('tabs');
  var treeEl   = document.getElementById('tree');
  var sideH    = document.getElementById('sidehead');
  var docEl    = document.getElementById('doc');
  var contentEl= document.getElementById('content');
  var pagerEl  = document.getElementById('pager');
  var barEl    = document.getElementById('bar');
  var searchEl = document.getElementById('search');
  var totopEl  = document.getElementById('totop');

  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){
    return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]; }); }

  function bookById(id){ for (var i=0;i<DATA.books.length;i++) if (DATA.books[i].id===id) return DATA.books[i]; return null; }
  function docById(bid,did){
    var b=bookById(bid); if(!b) return null;
    for (var i=0;i<b.items.length;i++) if (b.items[i].id===did) return b.items[i];
    return null;
  }

  /* ---------------- tabs ---------------- */
  function renderTabs(){
    tabsEl.innerHTML = DATA.books.map(function(b){
      return '<button class="tab" role="tab" data-book="'+b.id+'" aria-selected="'+
        (b.id===state.book?'true':'false')+'">'+esc(b.name)+'</button>';
    }).join('');
    var act = tabsEl.querySelector('.tab[aria-selected="true"]');
    if(act){
      var left = act.offsetLeft - tabsEl.clientWidth/2 + act.offsetWidth/2;
      tabsEl.scrollLeft = Math.max(0, left);
    }
  }

  /* ---------------- sidebar tree ---------------- */
  function renderTree(){
    var b = bookById(state.book); if(!b) return;
    sideH.innerHTML = '<h2><span class="dot"></span>'+esc(b.name)+'</h2>'+
      '<p>讲者 '+esc(b.speaker)+' ｜ '+esc(b.sub)+'</p>';

    var tocItems = b.items.filter(function(it){return it.kind==='toc';});
    var lec = b.items.filter(function(it){return it.kind==='lecture';});
    var meta= b.items.filter(function(it){return it.kind==='appendix';});

    function rows(arr){
      return arr.map(function(it){
        var act = it.id===state.doc;
        var num = it.num ? '<span class="n">'+esc(it.num)+'</span>' : '<span class="n">·</span>';
        var sub = it.dur ? '<span class="c">'+esc(it.dur.replace(' 分钟','\u2032'))+'</span>' : '';
        return '<div class="docblock'+(act?' open':'')+'" data-doc="'+it.id+'">'+
          '<button class="docrow'+(act?' active':'')+(it.kind!=='lecture'?' meta':'')+
            '" data-open="'+it.id+'">'+num+'<span class="t">'+esc(it.title)+'</span>'+sub+'</button>'+
          '<div class="outline" data-for="'+it.id+'"></div>'+
        '</div>';
      }).join('');
    }

    treeEl.innerHTML =
      (tocItems.length ? '<div class="tgroup"><div class="tgroup-t">总纲</div>'+rows(tocItems)+'</div>' : '')+
      '<div class="tgroup"><div class="tgroup-t">讲次</div>'+rows(lec)+'</div>'+
      (meta.length ? '<div class="tgroup"><div class="tgroup-t">附录</div>'+rows(meta)+'</div>' : '');

    treeEl.querySelectorAll('[data-open]').forEach(function(btn){
      btn.addEventListener('click', function(){ openDoc(btn.getAttribute('data-open')); });
    });
    var cur = treeEl.querySelector('.docblock.open');
    if(cur){
      var ol = cur.querySelector('.outline');
      if(state.outlineCache[state.doc]){
        fillOutline(ol, state.outlineCache[state.doc], state.activeH2);
      }
      scrollTreeIntoView(cur);
    }
  }

  function scrollTreeIntoView(el){
    var r = el.getBoundingClientRect(), tr = treeEl.getBoundingClientRect();
    if (r.top < tr.top + 4 || r.bottom > tr.bottom - 4){
      treeEl.scrollTop += (r.top - tr.top) - 16;
    }
  }

  /* ---------------- outline（h2 常显，h3 只展开当前节） ---------------- */
  function collectOutline(){
    var hs = docEl.querySelectorAll('h2, h3');
    var tree = [], cur = null;
    for (var i=0;i<hs.length;i++){
      var el = hs[i], item = { id: el.id, text: el.textContent.trim() };
      if (el.tagName === 'H2'){
        cur = { id: item.id, text: item.text, children: [] };
        tree.push(cur);
      } else {
        if (!cur){ cur = { id: '', text: '', children: [] }; tree.push(cur); }
        cur.children.push(item);
      }
    }
    return tree;
  }

  function fillOutline(container, tree, activeH2){
    if(!container) return;
    var html = '';
    tree.forEach(function(n){
      if (n.id){
        html += '<button class="olink h2" data-go="'+esc(n.id)+'">'+esc(n.text)+'</button>';
      }
      if (n.id && n.id === activeH2){
        n.children.forEach(function(c){
          html += '<button class="olink h3" data-go="'+esc(c.id)+'">'+esc(c.text)+'</button>';
        });
      }
    });
    container.innerHTML = html;
    container.querySelectorAll('[data-go]').forEach(function(btn){
      btn.addEventListener('click', function(){ scrollToId(btn.getAttribute('data-go')); });
    });
  }

  function activeOutlineEl(){
    return treeEl.querySelector('.docblock.open .outline');
  }

  /* ---------------- jump inside container（瞬时就位，不做滚动动画） ---------------- */
  var clickLock = 0;   // 点击后短暂屏蔽自动高亮，避免 h2 的高亮被紧随其后的 h3 抢走
  function scrollToId(id){
    var el = document.getElementById(id) || docEl.querySelector('#'+CSS.escape(id));
    if(!el) return;
    var top = el.getBoundingClientRect().top - contentEl.getBoundingClientRect().top + contentEl.scrollTop - 18;
    contentEl.scrollTop = Math.max(0, top);   // 直接落位，无平滑滚动过程
    clickLock = Date.now() + 220;
    el.classList.add('flash');
    setTimeout(function(){ el.classList.remove('flash'); }, 620);
    var tree = state.outlineCache[state.doc] || [];
    for (var i=0;i<tree.length;i++){
      if (tree[i].id === id || tree[i].children.some(function(c){return c.id===id;})){
        if (tree[i].id && tree[i].id !== state.activeH2){
          state.activeH2 = tree[i].id;
          fillOutline(activeOutlineEl(), tree, state.activeH2);
        }
        break;
      }
    }
    setActiveLink(id);
  }

  function setActiveLink(id){
    var links = treeEl.querySelectorAll('.olink');
    for (var i=0;i<links.length;i++){
      links[i].classList.toggle('on', links[i].getAttribute('data-go')===id);
    }
    var on = treeEl.querySelector('.olink.on');
    if (on) scrollTreeIntoView(on.parentNode);
  }

  function onScroll(){
    var st = contentEl.scrollTop;
    var h  = contentEl.scrollHeight - contentEl.clientHeight;
    barEl.style.width = (h>0 ? Math.min(100, st/h*100) : 0) + '%';
    totopEl.classList.toggle('show', st > 600);

    if (Date.now() < clickLock) return;
    var hs = docEl.querySelectorAll('h2, h3');
    if(!hs.length) return;
    var base = contentEl.getBoundingClientRect().top;
    var cur = hs[0];
    for (var i=0;i<hs.length;i++){
      if (hs[i].getBoundingClientRect().top - base <= 96) cur = hs[i]; else break;
    }
    // 当前所在的 h2 变了，就重新展开它的小节
    var tree = state.outlineCache[state.doc] || [];
    var owner = null;
    for (var k=0;k<tree.length;k++){
      var n = tree[k];
      if (n.id === cur.id || n.children.some(function(c){ return c.id === cur.id; })){ owner = n; break; }
    }
    if (owner && owner.id && owner.id !== state.activeH2){
      state.activeH2 = owner.id;
      fillOutline(activeOutlineEl(), tree, state.activeH2);
    }
    setActiveLink(cur.id);
  }

  contentEl.addEventListener('scroll', onScroll, {passive:true});
  totopEl.addEventListener('click', function(){
    contentEl.scrollTo({top:0, behavior:'smooth'});
  });

  /* ---------------- open doc ---------------- */
  function openDoc(docId, opts){
    opts = opts || {};
    var b = bookById(state.book);
    if(!b) return;
    var idx = -1;
    for (var i=0;i<b.items.length;i++) if (b.items[i].id===docId) idx=i;
    if (idx<0) return;

    var tpl = document.getElementById('tpl-'+docId);
    if(!tpl){ return; }

    // 先归零再换内容：避免内容替换后浏览器把旧 scrollTop 夹在中间，出现半帧跳动
    contentEl.scrollTop = 0;
    docEl.innerHTML = '';
    docEl.classList.remove('empty');
    docEl.appendChild(tpl.content.cloneNode(true));
    state.doc = docId;

    // outline
    var otree = collectOutline();
    state.outlineCache[docId] = otree;
    state.activeH2 = otree.length ? otree[0].id : '';

    // sidebar state
    treeEl.querySelectorAll('.docblock').forEach(function(d){
      d.classList.toggle('open', d.getAttribute('data-doc')===docId);
    });
    treeEl.querySelectorAll('.docrow').forEach(function(r){
      r.classList.toggle('active', r.getAttribute('data-open')===docId);
    });
    var blk = treeEl.querySelector('.docblock[data-doc="'+docId+'"]');
    // 清掉其它篇残留的大纲，否则旧锚点会指向已卸载的正文
    treeEl.querySelectorAll('.outline').forEach(function(o){
      if (o.getAttribute('data-for') !== docId) o.innerHTML = '';
    });
    if(blk){ fillOutline(blk.querySelector('.outline'), otree, state.activeH2); scrollTreeIntoView(blk); }

    // pager
    renderPager(b, idx);

    // reset scroll without animation (avoid visible jump)
    contentEl.scrollTop = 0;
    barEl.style.width = '0%';
    totopEl.classList.remove('show');
    setActiveLink(otree.length ? otree[0].id : '');

    if(!opts.silent){
      history.replaceState(null, '', '#'+state.book+'/'+docId);
    }
    document.title = b.items[idx].title + ' · ' + b.name + ' · 趋势知识圈课程笔记';
  }

  function renderPager(b, idx){
    var prev=null, next=null;
    for (var i=idx-1;i>=0;i--) if(b.items[i].kind==='lecture'){ prev=b.items[i]; break; }
    for (var j=idx+1;j<b.items.length;j++) if(b.items[j].kind==='lecture'){ next=b.items[j]; break; }
    var html='';
    html += prev
      ? '<a href="#" class="prev" data-to="'+prev.id+'"><span class="k">← 上一讲</span><span class="v">'+esc(prev.title)+'</span></a>'
      : '<a class="prev off"><span class="k">← 上一讲</span><span class="v">已是第一篇</span></a>';
    html += next
      ? '<a href="#" class="next" data-to="'+next.id+'"><span class="k">下一讲 →</span><span class="v">'+esc(next.title)+'</span></a>'
      : '<a class="next off"><span class="k">下一讲 →</span><span class="v">已是最后一篇</span></a>';
    pagerEl.innerHTML = html;
    pagerEl.querySelectorAll('[data-to]').forEach(function(a){
      a.addEventListener('click', function(e){ e.preventDefault(); openDoc(a.getAttribute('data-to')); });
    });
  }

  /* ---------------- tabs & search ---------------- */
  function switchBook(bid, keepDoc){
    state.book = bid;
    renderTabs();
    state.doc = null;
    renderTree();
    var b = bookById(bid);
    // 默认打开该册总纲或第一讲
    var first = b.items.filter(function(i){return i.kind==='toc';})[0] || b.items[0];
    openDoc(keepDoc || first.id);
  }

  tabsEl.addEventListener('click', function(e){
    var t = e.target.closest('.tab'); if(!t) return;
    if(t.getAttribute('data-book')===state.book) return;
    switchBook(t.getAttribute('data-book'));
  });

  function doSearch(q){
    q = q.trim().toLowerCase();
    if(!q){ renderTree(); return; }
    var groups=[];
    DATA.books.forEach(function(b){
      var hits = b.items.filter(function(it){
        return it.title.toLowerCase().indexOf(q) >= 0;
      });
      if(hits.length) groups.push({book:b, hits:hits});
    });
    sideH.innerHTML = '<h2><span class="dot"></span>搜索结果</h2><p>“'+esc(q)+'” 共 '+
      groups.reduce(function(a,g){return a+g.hits.length;},0)+' 篇</p>';
    if(!groups.length){
      treeEl.innerHTML = '<div class="sres-empty">没有匹配的讲次标题。<br>试试“通胀”“日本”“认知”。</div>';
      return;
    }
    treeEl.innerHTML = '<div class="sres">'+groups.map(function(g){
      return '<div class="sres-h">'+esc(g.book.name)+'</div>'+g.hits.map(function(it){
        var n = it.num ? '<span class="n">'+esc(it.num)+'</span>' : '<span class="n">·</span>';
        return '<button class="docrow" data-sopen="'+it.id+'" data-sbook="'+g.book.id+'">'+
          n+'<span class="t">'+esc(it.title)+'</span></button>';
      }).join('');
    }).join('')+'</div>';
    treeEl.querySelectorAll('[data-sopen]').forEach(function(btn){
      btn.addEventListener('click', function(){
        var bid = btn.getAttribute('data-sbook');
        searchEl.value='';
        if(bid !== state.book){ state.book = bid; renderTabs(); state.doc=null; renderTree(); }
        openDoc(btn.getAttribute('data-sopen'));
      });
    });
  }
  var st=null;
  searchEl.addEventListener('input', function(){
    clearTimeout(st); st=setTimeout(function(){ doSearch(searchEl.value); }, 90);
  });

  /* ---------------- theme & font ---------------- */
  var root=document.documentElement;
  var saved = localStorage.getItem('tc-theme');
  if(saved) root.setAttribute('data-theme', saved);
  var themeBtn = document.getElementById('themebtn');
  function syncThemeBtn(){
    var dark = root.getAttribute('data-theme')==='dark';
    themeBtn.textContent = dark ? '浅色' : '深色';
    var hb = document.getElementById('htheme');
    if(hb) hb.textContent = dark ? '浅色' : '深色';
  }
  syncThemeBtn();
  themeBtn.addEventListener('click', function(){
    var next = root.getAttribute('data-theme')==='dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    localStorage.setItem('tc-theme', next);
    syncThemeBtn();
  });

  var fsz = parseInt(localStorage.getItem('tc-fs')||'165',10);
  function applyFs(){ root.style.setProperty('--read', (fsz/10)+'px'); }
  applyFs();
  document.getElementById('fsminus').addEventListener('click', function(){
    fsz=Math.max(140,fsz-5); applyFs(); localStorage.setItem('tc-fs',fsz);
  });
  document.getElementById('fsplus').addEventListener('click', function(){
    fsz=Math.min(200,fsz+5); applyFs(); localStorage.setItem('tc-fs',fsz);
  });

  /* ---------------- 大纲收起 / 展开 ---------------- */
  var navbtn  = document.getElementById('navbtn');   // 窄屏抽屉
  var foldBtn = document.getElementById('sidefold');  // 大纲右上角「«」
  var openBtn = document.getElementById('sideopen');  // 收起后左上角「»」
  var scrim   = document.getElementById('scrim');
  var wideMQ = window.matchMedia('(min-width:781px)');
  function isWide(){ return wideMQ.matches; }
  function sideOff(){ return document.body.classList.contains('side-off'); }
  function syncNavBtn(){
    if(foldBtn) foldBtn.setAttribute('aria-expanded', sideOff() ? 'false' : 'true');
    if(navbtn){
      navbtn.title = '目录';
      navbtn.setAttribute('aria-expanded',
        document.body.classList.contains('nav-open') ? 'true' : 'false');
    }
  }
  function setSide(off){
    document.body.classList.toggle('side-off', !!off);
    try{ localStorage.setItem('tc-side', off ? 'off' : 'on'); }catch(e){}
    syncNavBtn();
  }
  // 恢复上次的折叠状态（只影响桌面）
  try{ if(localStorage.getItem('tc-side')==='off') document.body.classList.add('side-off'); }catch(e){}
  syncNavBtn();
  function closeNav(){ document.body.classList.remove('nav-open'); syncNavBtn(); }
  if(foldBtn) foldBtn.addEventListener('click', function(){ setSide(true); });
  if(openBtn) openBtn.addEventListener('click', function(){ setSide(false); });
  if(navbtn) navbtn.addEventListener('click', function(){
    document.body.classList.toggle('nav-open');
    syncNavBtn();
  });
  if(scrim)  scrim.addEventListener('click', closeNav);
  window.addEventListener('resize', syncNavBtn);
  // 折叠状态下按 Esc 可展开
  document.addEventListener('keydown', function(e){
    if(e.key==='Escape' && isWide() && sideOff()) setSide(false);
  });
  treeEl.addEventListener('click', function(e){
    if(e.target.closest('[data-go]')) return;      // 点小节只滚动，不收起
    if(e.target.closest('[data-open],[data-sopen]')) closeNav();
  });

  /* ---------------- 首页（封面） ---------------- */
  var homeEl  = document.getElementById('home');
  var hwrapEl = document.getElementById('hwrap');
  var KIND = { history:'国际关系', behavior:'行为金融', policy:'政策理论', tech:'产业技术', macro:'宏观市场' };

  function pad2(n){ return (n<10?'0':'')+n; }

  function homeStats(){
    var nLec=0, mins=0, dates=[];
    DATA.books.forEach(function(b){
      b.items.forEach(function(it){
        if(it.kind!=='lecture') return;
        nLec++;
        var m=/(\d+)\s*分钟/.exec(it.dur||'');
        if(m) mins += parseInt(m[1],10);
        if(it.date) dates.push(it.date);
      });
    });
    dates.sort();
    var st = DATA.stats || {};
    return { lec:nLec, hours:Math.round(mins/60), figs:st.figs||0, docs:st.docs||0,
             first:dates[0]||'', last:dates[dates.length-1]||'' };
  }

  function bookMins(b){
    var m=0;
    b.items.forEach(function(it){ var r=/(\d+)\s*分钟/.exec(it.dur||''); if(r) m+=parseInt(r[1],10); });
    return Math.round(m/60);
  }

  function renderHome(){
    var s = homeStats();
    var span = (s.first && s.last)
      ? s.first.slice(0,7).replace('-','.')+' — '+s.last.slice(0,7).replace('-','.')
      : '';

    var cards = DATA.books.map(function(b,i){
      var lec = b.items.filter(function(it){ return it.kind==='lecture'; });
      return '<button class="hcard" data-book="'+b.id+'">'+
        '<span class="no">'+pad2(i+1)+'</span>'+
        '<div class="kind">'+esc(KIND[b.id]||'专题')+'</div>'+
        '<h3>'+esc(b.name)+'</h3>'+
        '<p class="who">讲者 <b>'+esc(b.speaker)+'</b> ｜ '+esc(b.sub)+'</p>'+
        '<p class="desc">'+esc(b.desc)+'</p>'+
        '<div class="go"><span>'+lec.length+' 讲 · 约 '+bookMins(b)+' 小时</span><i>进入 →</i></div>'+
      '</button>';
    }).join('');

    var recent = [];
    DATA.books.forEach(function(b){
      b.items.forEach(function(it){ if(it.kind==='lecture') recent.push({ b:b, it:it }); });
    });
    recent.sort(function(x,y){ return (y.it.date||'').localeCompare(x.it.date||''); });
    recent = recent.slice(0,4);
    var rows = recent.map(function(r){
      return '<button class="hrec" data-book="'+r.b.id+'" data-doc="'+r.it.id+'">'+
        '<span class="d">'+esc((r.it.date||'').slice(5).replace('-','.'))+' · '+esc(r.b.name)+'</span>'+
        '<span class="t">'+esc(r.it.num ? r.it.num+'　'+r.it.title : r.it.title)+'</span></button>';
    }).join('');

    hwrapEl.innerHTML =
      '<div class="hkick">'+esc(span)+' · '+DATA.books.length+' 册 · 逐句转写</div>'+
      '<h1>把一年的课，<em>整理成一套能查的书</em></h1>'+
      '<p class="hlede">'+s.lec+' 场直播、约 '+s.hours+' 小时录音，转成逐句文字，逐篇配上幻灯片截图，正文里标着时间码：'+
        '看到哪句想回看原话，把时间码贴进播放器就行。</p>'+
      '<div class="hstats">'+
        '<div class="hstat"><span class="n">'+s.lec+'</span><span class="k">讲次</span></div>'+
        '<div class="hstat"><span class="n">'+DATA.books.length+'</span><span class="k">专题</span></div>'+
        '<div class="hstat"><span class="n">'+s.figs+'</span><span class="k">配图</span></div>'+
        '<div class="hstat"><span class="n">'+s.hours+'</span><span class="k">小时</span></div>'+
        '<div class="hstat"><span class="n">'+s.docs+'</span><span class="k">篇文档</span></div>'+
      '</div>'+
      '<div class="hsec"><h2>五册</h2><span>按专题进入，左侧是每讲的大纲</span></div>'+
      '<div class="hgrid">'+cards+
        '<div class="hcard note">'+
          '<div class="kind">使用</div>'+
          '<h3>三种读法</h3>'+
          '<div class="rows">'+
            '<div><b>通读</b><span>从各册总纲起，按讲次往下读。</span></div>'+
            '<div><b>查证</b><span>把正文时间码贴进播放器，回看原话。</span></div>'+
            '<div><b>取用</b><span>引用时注明讲者与讲次。</span></div>'+
          '</div>'+
        '</div>'+
      '</div>'+
      '<div class="hsec"><h2>最近更新</h2><span>按直播日期排列</span></div>'+
      '<div class="hrecent">'+rows+'</div>'+
      '<div class="hfoot">'+
        '<b>来源</b>　五册均由本地视频离线转写，保留讲者原话的论证结构与时间码；配图为视频内的幻灯片截图。'+
        '只想查一件事时，用上方的搜索框按关键词跳讲次。<br>'+
        '<b>声明</b>　内容为讲者观点与判断，不构成投资建议；转写与配图有零星误差，以视频为准。'+
      '</div>';

    hwrapEl.querySelectorAll('[data-book]').forEach(function(el){
      el.addEventListener('click', function(){
        goBook(el.getAttribute('data-book'), el.getAttribute('data-doc'));
      });
    });
  }

  var atHome = false;
  function showHome(){
    atHome = true;
    document.body.classList.add('at-home');
    closeNav();
    homeEl.scrollTop = 0;
    if(location.hash !== '#home'){
      try{ history.pushState(null,'','#home'); }catch(e){ location.hash='#home'; }
    }
    document.title = '趋势知识圈 · 课程笔记总集';
  }
  function closeHome(){
    atHome = false;
    document.body.classList.remove('at-home');
  }

  function goBook(bid, did){
    var b = bookById(bid); if(!b) return;
    var target = (did && docById(bid,did)) ? did
      : (b.items.filter(function(i){ return i.kind==='toc'; })[0] || b.items[0]).id;
    closeHome();
    location.hash = '#'+bid+'/'+target;      // 走 hashchange 统一渲染，浏览器后退可回封面
  }

  function onHashChange(){
    var h = (location.hash||'').replace(/^#/,'');
    if(!h || h==='home'){ showHome(); return; }
    closeHome();
    var p = h.split('/');
    var bid = bookById(p[0]) ? p[0] : DATA.books[0].id;
    if(bid !== state.book){
      state.book = bid; renderTabs(); state.doc = null; renderTree();
    }
    var b = bookById(bid);
    var target = (p[1] && docById(bid,p[1])) ? p[1]
      : (b.items.filter(function(i){ return i.kind==='toc'; })[0] || b.items[0]).id;
    if(target !== state.doc) openDoc(target, {silent:true});
  }

  window.addEventListener('hashchange', onHashChange);

  document.getElementById('htheme').addEventListener('click', function(){ themeBtn.click(); });
  document.getElementById('henter').addEventListener('click', function(){
    goBook(state.book || DATA.books[0].id);
  });
  document.getElementById('brand').addEventListener('click', function(){ showHome(); });
  document.getElementById('homebtn').addEventListener('click', function(){ showHome(); });

  /* ---------------- boot ---------------- */
  renderHome();
  var hash = (location.hash||'').replace(/^#/,'');
  if(!hash || hash==='home'){
    // 先把第一册总纲渲染好，切进阅读器时不必等待
    state.book = DATA.books[0].id;
    renderTabs();
    renderTree();
    var d0 = (bookById(state.book).items.filter(function(i){ return i.kind==='toc'; })[0]
              || bookById(state.book).items[0]).id;
    openDoc(d0, {silent:true});
    requestAnimationFrame(function(){ contentEl.scrollTop = 0; });
    showHome();
  } else {
    var parts = hash.split('/');
    var b0 = bookById(parts[0]) ? parts[0] : DATA.books[0].id;
    state.book = b0;
    renderTabs();
    renderTree();
    var d1 = (parts[1] && docById(b0, parts[1])) ? parts[1]
      : (bookById(b0).items.filter(function(i){return i.kind==='toc';})[0] || bookById(b0).items[0]).id;
    openDoc(d1, {silent:true});
    requestAnimationFrame(function(){ contentEl.scrollTop = 0; });
  }
})();
"""


def build():
    books, tpls, stat = load_books()
    data_json = json.dumps({"books": books,
                            "stats": {"docs": stat["docs"],
                                      "figs": tpls.count("data:image/")}},
                           ensure_ascii=False)

    doc = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>趋势知识圈 · 课程笔记总集</title>
<style>__CSS__</style>
</head>
<body>
<div class="app">

  <header class="top">
    <button class="iconbtn navbtn" id="navbtn" title="目录">☰</button>
    <div class="brand" id="brand" title="返回首页"><b>趋势知识圈</b><span>Lecture Notes</span></div>
    <button class="iconbtn homebtn" id="homebtn" title="返回首页">⌂</button>
    <nav class="tabs" id="tabs" role="tablist"></nav>
    <div class="tools">
      <div class="search"><input id="search" type="search" placeholder="搜索讲次"></div>
      <button class="iconbtn" id="fsminus" title="缩小字号">A－</button>
      <button class="iconbtn" id="fsplus" title="放大字号">A＋</button>
      <button class="iconbtn" id="themebtn" title="切换主题">深色</button>
    </div>
  </header>

  <div class="wrap">
    <aside class="side">
      <button class="iconbtn sidefold" id="sidefold" title="收起大纲" aria-label="收起大纲">«</button>
      <div class="side-head" id="sidehead"></div>
      <div class="tree" id="tree"></div>
    </aside>
    <main class="content" id="content">
      <div class="progress"><i id="bar"></i></div>
      <div class="doc-wrap"><article class="doc empty" id="doc">正在装载…</article></div>
      <div class="pager" id="pager"></div>
    </main>
  </div>

</div>
<div class="home" id="home">
  <div class="home-top">
    <div class="ht-brand"><b>趋势知识圈</b><span>Lecture Notes</span></div>
    <div class="ht-tools">
      <button class="iconbtn" id="htheme" title="切换主题">深色</button>
      <button class="iconbtn" id="henter" title="直接进入阅读器">直接阅读 →</button>
    </div>
  </div>
  <div class="hwrap" id="hwrap"></div>
</div>
<div class="scrim" id="scrim"></div>
<button class="iconbtn sideopen" id="sideopen" title="展开大纲" aria-label="展开大纲">»</button>
<button class="totop" id="totop" title="回到顶部">↑</button>
__TEMPLATES__
<script>window.__DATA__ = /*__DATAJSON__*/null;</script>
<script>__JS__</script>
</body>
</html>
"""
    doc = (doc.replace("__CSS__", CSS)
              .replace("__TEMPLATES__", tpls)
              .replace("/*__DATAJSON__*/null", data_json)
              .replace("__JS__", JS))

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(doc)
    print("written:", OUT)
    print("  bytes   : %s" % format(len(doc.encode('utf-8')), ','))
    print("  docs    : %d" % stat["docs"])
    print("  md src  : %s bytes" % format(stat["src"], ','))
    print("  html    : %s bytes" % format(stat["html"], ','))


if __name__ == "__main__":
    build()
