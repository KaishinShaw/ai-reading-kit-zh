#!/usr/bin/env python3
"""Generate per-book speedrun cover index.html and maintain the global bookshelf.html archive."""

from __future__ import annotations

import argparse
from datetime import datetime
import html
import json
from pathlib import Path
import sys


BOOK_INDEX_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__ · #AI读书 速通档案</title>
<style>
  :root {
    --bg: #F6F4EE; --surface: #FFFFFF; --surface-2: #EFECE3;
    --ink: #1A222A; --muted: #5A6470; --border: #DCD6C6;
    --accent: #0F766E; --accent-2: #C2410C;
    --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", "Microsoft YaHei", sans-serif;
    --font-serif: "Songti SC", "Noto Serif SC", Georgia, serif;
  }
  [data-theme="dark"] {
    --bg: #0E1318; --surface: #161D24; --surface-2: #1E2731;
    --ink: #E7EDF3; --muted: #8C99A7; --border: #2B3644;
    --accent: #2DD4BF; --accent-2: #FB923C;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--ink);
    font-family: var(--font-sans); line-height: 1.65;
  }
  .wrap { max-width: 980px; margin: 0 auto; padding: 28px 20px 64px; }
  .nav {
    display: flex; justify-content: space-between; align-items: center;
    padding-bottom: 18px; border-bottom: 1px solid var(--border); margin-bottom: 28px;
  }
  .nav a { color: var(--muted); text-decoration: none; font-size: 13.5px; }
  .nav a:hover { color: var(--accent); }
  .theme-btn {
    border: 1px solid var(--border); background: var(--surface); color: var(--ink);
    padding: 5px 10px; border-radius: 8px; cursor: pointer; font-size: 12.5px;
  }
  .hero {
    background: var(--surface); border: 1px solid var(--border); border-radius: 18px;
    padding: 28px; margin-bottom: 24px;
  }
  .meta-row {
    display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; font-size: 12.5px; color: var(--muted);
  }
  .pill {
    background: var(--surface-2); border: 1px solid var(--border);
    padding: 3px 10px; border-radius: 999px;
  }
  h1 {
    margin: 0 0 8px; font-family: var(--font-serif);
    font-size: clamp(26px, 4vw, 36px); line-height: 1.25;
  }
  .subtitle { margin: 0 0 18px; color: var(--muted); font-size: 16px; }
  .takeaway {
    border-left: 4px solid var(--accent); background: var(--surface-2);
    padding: 12px 16px; border-radius: 0 10px 10px 0; font-size: 14.5px;
  }
  .section-title {
    font-family: var(--font-serif); font-size: 19px; margin: 28px 0 14px;
    display: flex; align-items: center; justify-content: space-between;
  }
  .cards {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px;
  }
  .card {
    display: flex; flex-direction: column; justify-content: space-between;
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px; text-decoration: none; color: inherit;
    transition: border-color .15s, transform .15s;
  }
  .card:hover { border-color: var(--accent); transform: translateY(-2px); }
  .card-tag { font-size: 12px; color: var(--accent); font-weight: 600; margin-bottom: 6px; }
  .card h3 { margin: 0 0 6px; font-size: 17px; }
  .card p { margin: 0 0 14px; font-size: 13.5px; color: var(--muted); }
  .card-cta { font-size: 13px; font-weight: 600; color: var(--accent-2); }

  .checklist {
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 18px 20px;
  }
  .check-item {
    display: flex; align-items: flex-start; gap: 10px; padding: 9px 0;
    border-bottom: 1px dashed var(--border); font-size: 14px; cursor: pointer;
  }
  .check-item:last-child { border-bottom: none; }
  .check-item input { margin-top: 4px; accent-color: var(--accent); width: 16px; height: 16px; }
  .check-item.done span { text-decoration: line-through; color: var(--muted); }
  .progress-bar {
    height: 8px; background: var(--surface-2); border-radius: 999px; overflow: hidden; margin-bottom: 14px;
  }
  .progress-fill { height: 100%; background: var(--accent); width: 0%; transition: width .25s; }
  footer { margin-top: 36px; font-size: 12.5px; color: var(--muted); text-align: center; }
</style>
</head>
<body>
  <div class="wrap">
    <nav class="nav">
      <a href="../bookshelf.html">← 返回我的 #AI读书 书架</a>
      <button class="theme-btn" id="themeBtn">切换主题</button>
    </nav>

    <section class="hero">
      <div class="meta-row">
        <span class="pill">作者：__AUTHOR__</span>
        <span class="pill">资料来源：__SOURCE_TYPE__</span>
        <span class="pill">归档日期：__UPDATED_AT__</span>
        __TAG_PILLS__
      </div>
      <h1>__TITLE__</h1>
      <p class="subtitle">__SUBTITLE__</p>
      <div class="takeaway"><strong>一句话核心命题：</strong>__TAKEAWAY__</div>
    </section>

    <h2 class="section-title">
      <span>速通学习套件</span>
      <span style="font-size:13px;color:var(--muted);font-family:var(--font-sans);">点击任意模块即可离线打开</span>
    </h2>
    <div class="cards">__ARTIFACT_CARDS__</div>

    <h2 class="section-title">
      <span>1~2 小时速通路线清单</span>
      <span id="progText" style="font-size:13px;color:var(--accent);font-family:var(--font-sans);">0 / 4 完成</span>
    </h2>
    <section class="checklist">
      <div class="progress-bar"><div class="progress-fill" id="progFill"></div></div>
      <label class="check-item"><input type="checkbox" data-step="1"><span><strong>Step 1（35–45 分钟）：</strong>打开《全书速通精读手册》，沿原书目录骨架通读核心论点与反直觉洞见。</span></label>
      <label class="check-item"><input type="checkbox" data-step="2"><span><strong>Step 2（15–20 分钟）：</strong>打开《交互式思维导图》，折叠回想各章分支并点击节点核对细节注释。</span></label>
      <label class="check-item"><input type="checkbox" data-step="3"><span><strong>Step 3（25–30 分钟）：</strong>通关《知识闯关游戏》，用真实场景抉择和误区排雷把知识内化并导出错题笔记。</span></label>
      <label class="check-item"><input type="checkbox" data-step="4"><span><strong>Step 4（15–25 分钟）：</strong>查阅手册末尾的 3 本延展书单与精准影视片段导看，安排后续延伸学习。</span></label>
    </section>

    <footer>由 AI Reading Kit ZH (`ai-book-speedrun`) 自动归档生成 · 全部核心页面支持离线浏览</footer>
  </div>
<script>
const STORAGE_KEY = "ai_reading_kit_progress___SLUG__";
const checks = [...document.querySelectorAll('input[data-step]')];
const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
function syncProgress() {
  let done = 0;
  checks.forEach(c => {
    const label = c.closest(".check-item");
    if (c.checked) { done++; label.classList.add("done"); }
    else label.classList.remove("done");
  });
  document.getElementById("progText").textContent = `${done} / ${checks.length} 完成`;
  document.getElementById("progFill").style.width = `${(done / checks.length) * 100}%`;
}
checks.forEach(c => {
  c.checked = !!saved[c.dataset.step];
  c.addEventListener("change", () => {
    saved[c.dataset.step] = c.checked;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(saved));
    syncProgress();
  });
});
syncProgress();
document.getElementById("themeBtn").onclick = () => {
  const cur = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
};
</script>
</body>
</html>
"""


BOOKSHELF_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>#AI读书 个人速通书架</title>
<style>
  :root {
    --bg: #F6F4EE; --surface: #FFFFFF; --surface-2: #EFECE3;
    --ink: #1A222A; --muted: #5A6470; --border: #DCD6C6;
    --accent: #0F766E;
    --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", "Microsoft YaHei", sans-serif;
    --font-serif: "Songti SC", "Noto Serif SC", Georgia, serif;
  }
  [data-theme="dark"] {
    --bg: #0E1318; --surface: #161D24; --surface-2: #1E2731;
    --ink: #E7EDF3; --muted: #8C99A7; --border: #2B3644;
    --accent: #2DD4BF;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-sans); }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 32px 20px 64px; }
  header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 18px; margin-bottom: 24px;
  }
  h1 { margin: 0 0 6px; font-family: var(--font-serif); font-size: 28px; }
  .sub { margin: 0; color: var(--muted); font-size: 14px; }
  .toolbar { display: flex; gap: 10px; align-items: center; }
  input[type="search"] {
    padding: 8px 12px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--surface); color: var(--ink); width: 240px; font-size: 13.5px;
  }
  .btn {
    border: 1px solid var(--border); background: var(--surface); color: var(--ink);
    padding: 8px 12px; border-radius: 10px; cursor: pointer; font-size: 13px;
  }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; }
  .book-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    padding: 20px; display: flex; flex-direction: column; justify-content: space-between;
    text-decoration: none; color: inherit; transition: border-color .15s, transform .15s;
  }
  .book-card:hover { border-color: var(--accent); transform: translateY(-2px); }
  .book-card h2 { margin: 0 0 6px; font-family: var(--font-serif); font-size: 20px; }
  .author { font-size: 13px; color: var(--muted); margin-bottom: 10px; }
  .summary { font-size: 13.5px; color: var(--ink); line-height: 1.55; margin: 0 0 14px; }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; }
  .badge {
    font-size: 11.5px; padding: 3px 8px; border-radius: 999px;
    background: var(--surface-2); border: 1px solid var(--border); color: var(--muted);
  }
  .empty { text-align: center; padding: 60px 20px; color: var(--muted); }
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>#AI读书 个人速通书架</h1>
        <p class="sub">共收录 <strong id="count">0</strong> 本书 · 每本书均含精读手册、思维导图、书影推荐与闯关游戏</p>
      </div>
      <div class="toolbar">
        <input id="q" type="search" placeholder="按书名 / 作者 / 标签筛选...">
        <button class="btn" id="themeBtn">🌗 主题</button>
      </div>
    </header>
    <div id="grid" class="grid"></div>
  </div>
<script>
const BOOKS = __BOOKS_JSON__;
const grid = document.getElementById("grid");
const countEl = document.getElementById("count");
function render(filter = "") {
  const kw = filter.trim().toLowerCase();
  const list = BOOKS.filter(b => {
    if (!kw) return true;
    const hay = [b.title, b.author, b.subtitle, b.takeaway, ...(b.tags || [])].join(" ").toLowerCase();
    return hay.includes(kw);
  });
  countEl.textContent = String(list.length);
  if (!list.length) {
    grid.innerHTML = '<div class="empty">没有匹配的归档书籍。</div>';
    return;
  }
  grid.innerHTML = list.map(b => `
    <a class="book-card" href="./${encodeURIComponent(b.slug)}/index.html">
      <div>
        <h2>${esc(b.title)}</h2>
        <div class="author">${esc(b.author || "未知作者")} · ${esc(b.updated_at || "")}</div>
        <p class="summary">${esc(b.takeaway || b.subtitle || "")}</p>
      </div>
      <div class="badges">
        ${(b.artifacts || []).map(a => `<span class="badge">${esc(a)}</span>`).join("")}
        ${(b.tags || []).map(t => `<span class="badge">#${esc(t)}</span>`).join("")}
      </div>
    </a>
  `).join("");
}
function esc(s) {
  return String(s || "").replace(/[&<>"']/g, m => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[m]));
}
document.getElementById("q").addEventListener("input", e => render(e.target.value));
document.getElementById("themeBtn").onclick = () => {
  const cur = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
};
render();
</script>
</body>
</html>
"""


ARTIFACT_SPECS = [
    ("01-handbook.html", "Step 1 · 3 · 4", "全书速通精读手册", "按原书目录骨干精讲核心论点，并附三本延展书单（简/繁/英降级）与精准影视片段导看。", "打开精读手册"),
    ("02-mindmap.html", "Step 2", "交互式知识思维导图", "支持层级折叠、搜索高亮、点击节点看原书解析与矢量 SVG 导出，零依赖离线运行。", "打开思维导图"),
    ("03-quest-game.html", "Step 5", "双模式知识闯关游戏", "提供「未读速通启蒙」与「已读深度挑战」双模式，边玩情景决策与排雷边内化全书。", "开始知识闯关"),
    ("01b-mechanism.html", "Bonus", "专题机制图解页", "由 visual-explainer 生成的深度机制剖析与步进视觉解释。", "查看机制图解"),
    ("02-mindmap.md", "Source", "思维导图 Markdown 源文件", "兼容 Markmap / XMind / Obsidian / 幕布 的标准层级大纲源文件。", "查看源大纲"),
    ("02-concept-map.excalidraw", "Bonus", "Excalidraw 手绘概念图", "可直接在 Excalidraw 中二次编辑的视觉架构与概念关系白板。", "打开 Excalidraw 文件"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Archive a book speedrun kit and update bookshelf.html.")
    parser.add_argument("--archive-root", required=True, help="Root archive directory (holds bookshelf.html)")
    parser.add_argument("--slug", required=True, help="Directory slug for this book")
    parser.add_argument("--title", required=True, help="Book title")
    parser.add_argument("--author", default="未知作者", help="Book author")
    parser.add_argument("--subtitle", default="", help="One-line subtitle")
    parser.add_argument("--takeaway", default="", help="Core 1-sentence thesis")
    parser.add_argument("--source-type", default="PDF 原书", help="Source type (e.g., PDF 原书 / EPUB / 公开资料)")
    parser.add_argument("--tags", default="", help="Comma-separated tags")
    args = parser.parse_args()

    root = Path(args.archive_root).expanduser().resolve()
    book_dir = root / args.slug
    book_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]

    cards_html: list[str] = []
    present_labels: list[str] = []
    for fname, tag, heading, desc, cta in ARTIFACT_SPECS:
        if (book_dir / fname).is_file():
            present_labels.append(heading.replace("全书速通", "").replace("交互式知识", "").replace("双模式知识", ""))
            cards_html.append(
                f'<a class="card" href="./{html.escape(fname)}">'
                f'<div><div class="card-tag">{html.escape(tag)}</div>'
                f'<h3>{html.escape(heading)}</h3>'
                f'<p>{html.escape(desc)}</p></div>'
                f'<div class="card-cta">{html.escape(cta)} →</div></a>'
            )

    tag_pills = "".join(f'<span class="pill">#{html.escape(t)}</span>' for t in tags)
    index_html = (
        BOOK_INDEX_TEMPLATE.replace("__TITLE__", html.escape(args.title))
        .replace("__AUTHOR__", html.escape(args.author))
        .replace("__SUBTITLE__", html.escape(args.subtitle or "1~2 小时结构化速通学习包"))
        .replace("__TAKEAWAY__", html.escape(args.takeaway or args.subtitle or "见精读手册顶部核心结论。"))
        .replace("__SOURCE_TYPE__", html.escape(args.source_type))
        .replace("__UPDATED_AT__", today)
        .replace("__TAG_PILLS__", tag_pills)
        .replace("__ARTIFACT_CARDS__", "\n".join(cards_html))
        .replace("__SLUG__", html.escape(args.slug))
    )
    index_path = book_dir / "index.html"
    index_path.write_text(index_html, encoding="utf-8")

    # Update global metadata.json & bookshelf.html
    meta_path = root / "metadata.json"
    books: list[dict] = []
    if meta_path.is_file():
        try:
            loaded = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                books = loaded
        except json.JSONDecodeError:
            books = []

    record = {
        "slug": args.slug,
        "title": args.title,
        "author": args.author,
        "subtitle": args.subtitle,
        "takeaway": args.takeaway,
        "source_type": args.source_type,
        "tags": tags,
        "artifacts": present_labels,
        "updated_at": today,
    }
    books = [b for b in books if b.get("slug") != args.slug]
    books.insert(0, record)
    meta_path.write_text(json.dumps(books, ensure_ascii=False, indent=2), encoding="utf-8")

    bookshelf_path = root / "bookshelf.html"
    bookshelf_path.write_text(
        BOOKSHELF_TEMPLATE.replace("__BOOKS_JSON__", json.dumps(books, ensure_ascii=False)),
        encoding="utf-8",
    )

    print(f"OK index: {index_path}")
    print(f"OK bookshelf: {bookshelf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
