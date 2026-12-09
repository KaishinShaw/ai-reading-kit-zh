#!/usr/bin/env python3
"""Compile a Markmap-compatible Markdown outline into a 100% offline interactive SVG mind map HTML.

Supported Markdown input:
- Optional YAML frontmatter (`title: ...`)
- Single `# Root Title`
- Headings (`##`, `###`, `####`, ...) and indented bullet lists (`-`, `*`)
- Optional per-node annotation after ` :: ` (shown in the interactive node inspector drawer)
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import sys


def parse_markdown_mindmap(md_text: str, fallback_title: str = "知识思维导图") -> tuple[str, dict]:
    text = md_text.lstrip("\ufeff")
    title = fallback_title

    # Strip YAML frontmatter if present
    if text.startswith("---\n") or text.startswith("---\r\n"):
        parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.M)
        if len(parts) >= 3:
            fm = parts[1]
            m = re.search(r"^title:\s*(.+)$", fm, flags=re.M)
            if m:
                title = m.group(1).strip().strip("\"'")
            text = parts[2]

    root: dict = {"id": "n0", "label": title, "note": "", "depth": 0, "children": []}
    stack: list[tuple[int, dict]] = [(0, root)]
    node_counter = 1
    in_code = False

    def split_note(raw: str) -> tuple[str, str]:
        cleaned = raw.strip()
        if " :: " in cleaned:
            lbl, note = cleaned.split(" :: ", 1)
            return lbl.strip(), note.strip()
        return cleaned, ""

    def strip_md_inline(s: str) -> str:
        s = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", s)
        s = re.sub(r"[`*_~]+", "", s)
        return s.strip()

    last_heading_level = 1

    for raw_line in text.splitlines():
        if raw_line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not raw_line.strip():
            continue

        h_match = re.match(r"^(#{1,6})\s+(.+)$", raw_line.strip())
        if h_match:
            level = len(h_match.group(1))
            label, note = split_note(h_match.group(2))
            label = strip_md_inline(label)
            if level == 1:
                root["label"] = label
                if note:
                    root["note"] = note
                title = label
                stack = [(1, root)]
                last_heading_level = 1
                continue

            while len(stack) > 1 and stack[-1][0] >= level:
                stack.pop()
            parent = stack[-1][1]
            node = {
                "id": f"n{node_counter}",
                "label": label,
                "note": note,
                "depth": parent["depth"] + 1,
                "children": [],
            }
            node_counter += 1
            parent["children"].append(node)
            stack.append((level, node))
            last_heading_level = level
            continue

        b_match = re.match(r"^(\s*)[-*+]\s+(.+)$", raw_line)
        if b_match:
            indent_str = b_match.group(1).replace("\t", "  ")
            indent_level = len(indent_str) // 2
            eff_level = last_heading_level + 1 + indent_level
            label, note = split_note(b_match.group(2))
            label = strip_md_inline(label)
            while len(stack) > 1 and stack[-1][0] >= eff_level:
                stack.pop()
            parent = stack[-1][1]
            node = {
                "id": f"n{node_counter}",
                "label": label,
                "note": note,
                "depth": parent["depth"] + 1,
                "children": [],
            }
            node_counter += 1
            parent["children"].append(node)
            stack.append((eff_level, node))

    return title, root


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --bg: #F6F4EE;
    --surface: #FFFFFF;
    --surface-2: #EFECE3;
    --ink: #1C232B;
    --muted: #5A6470;
    --border: #DDD7C8;
    --accent: #0F766E;
    --accent-soft: #CCFBF1;
    --highlight: #D97706;
    --highlight-bg: #FEF3C7;
    --node-bg: #FFFFFF;
    --shadow: 0 6px 22px rgba(28, 35, 43, 0.08);
    --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    --font-serif: "Songti SC", "Noto Serif SC", Georgia, "Times New Roman", serif;
  }
  [data-theme="dark"] {
    --bg: #0F1419;
    --surface: #171E26;
    --surface-2: #1F2833;
    --ink: #E6EDF3;
    --muted: #8B98A6;
    --border: #2A3542;
    --accent: #2DD4BF;
    --accent-soft: #134E4A;
    --highlight: #FBBF24;
    --highlight-bg: #451A03;
    --node-bg: #1B242E;
    --shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; height: 100%; width: 100%; overflow: hidden;
    background: var(--bg); color: var(--ink); font-family: var(--font-sans);
  }
  .topbar {
    position: fixed; top: 0; left: 0; right: 0; height: 56px; z-index: 20;
    background: color-mix(in srgb, var(--surface) 92%, transparent);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 16px; gap: 12px;
  }
  .brand {
    display: flex; align-items: center; gap: 10px; min-width: 0;
  }
  .brand a.back-link {
    text-decoration: none; color: var(--muted); font-size: 13px;
    padding: 4px 10px; border: 1px solid var(--border); border-radius: 8px;
    white-space: nowrap;
  }
  .brand a.back-link:hover { color: var(--ink); border-color: var(--accent); }
  .brand h1 {
    margin: 0; font-size: 16px; font-weight: 700; font-family: var(--font-serif);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .controls {
    display: flex; align-items: center; gap: 6px; flex-wrap: nowrap; overflow-x: auto;
  }
  .search-wrap {
    position: relative; display: flex; align-items: center;
  }
  .search-wrap input {
    width: 180px; padding: 6px 10px; border-radius: 8px; font-size: 13px;
    border: 1px solid var(--border); background: var(--surface-2); color: var(--ink);
    outline: none;
  }
  .search-wrap input:focus { border-color: var(--accent); background: var(--surface); }
  .btn {
    border: 1px solid var(--border); background: var(--surface); color: var(--ink);
    padding: 6px 10px; border-radius: 8px; font-size: 12.5px; cursor: pointer;
    white-space: nowrap; transition: border-color .15s, background .15s;
  }
  .btn:hover { border-color: var(--accent); background: var(--surface-2); }
  .btn.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
  [data-theme="dark"] .btn.primary { color: #091316; font-weight: 600; }

  #stage {
    position: fixed; top: 56px; left: 0; right: 0; bottom: 0;
    cursor: grab; user-select: none; overflow: hidden;
    background-image: radial-gradient(color-mix(in srgb, var(--border) 60%, transparent) 1px, transparent 1px);
    background-size: 24px 24px;
  }
  #stage.dragging { cursor: grabbing; }
  svg#mindmap { width: 100%; height: 100%; display: block; }

  .link { fill: none; stroke-width: 2.2; stroke-opacity: 0.72; transition: stroke-opacity .2s; }
  .node-group { cursor: pointer; }
  .node-box {
    rx: 10; ry: 10; stroke-width: 1.8; transition: filter .15s, stroke-width .15s;
  }
  .node-group:hover .node-box { filter: drop-shadow(0 4px 10px rgba(0,0,0,0.12)); stroke-width: 2.4; }
  .node-group.selected .node-box { stroke-width: 3; }
  .node-group.matched .node-box { stroke: var(--highlight) !important; fill: var(--highlight-bg) !important; }
  .node-label { font-family: var(--font-sans); font-size: 13.5px; fill: var(--ink); pointer-events: none; }
  .node-root-label { font-family: var(--font-serif); font-size: 17px; font-weight: 700; fill: #FFFFFF; pointer-events: none; }
  .toggle-badge { cursor: pointer; }
  .toggle-circle { fill: var(--surface); stroke-width: 1.8; }
  .toggle-text { font-size: 11px; font-weight: 700; text-anchor: middle; dominant-baseline: central; pointer-events: none; }
  .note-dot { fill: var(--highlight); }

  #inspector {
    position: fixed; right: 16px; bottom: 16px; width: min(360px, calc(100vw - 32px));
    max-height: 46vh; overflow-y: auto; z-index: 25;
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 14px 16px; box-shadow: var(--shadow);
    display: none;
  }
  #inspector.open { display: block; }
  .insp-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .insp-crumb { font-size: 11.5px; color: var(--muted); margin-bottom: 4px; line-height: 1.4; }
  .insp-title { margin: 0 0 8px; font-size: 15.5px; font-family: var(--font-serif); }
  .insp-note {
    font-size: 13.5px; line-height: 1.65; color: var(--ink);
    background: var(--surface-2); padding: 10px 12px; border-radius: 10px;
    border-left: 3px solid var(--accent); margin-bottom: 10px;
  }
  .insp-children { margin: 0; padding-left: 18px; font-size: 13px; color: var(--muted); line-height: 1.6; }
  .stats-pill {
    position: fixed; left: 16px; bottom: 16px; z-index: 15;
    background: var(--surface); border: 1px solid var(--border); border-radius: 999px;
    padding: 6px 12px; font-size: 12px; color: var(--muted); box-shadow: var(--shadow);
  }
  .toast {
    position: fixed; top: 68px; left: 50%; transform: translateX(-50%);
    background: var(--ink); color: var(--surface); padding: 8px 14px;
    border-radius: 8px; font-size: 12.5px; z-index: 30; opacity: 0;
    pointer-events: none; transition: opacity .2s;
  }
  .toast.show { opacity: 1; }
  @media (max-width: 720px) {
    .brand h1 { max-width: 140px; font-size: 14px; }
    .search-wrap input { width: 120px; }
  }
</style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <a class="back-link" href="./index.html" title="返回书籍总览">← 总览</a>
      <h1>__PAGE_TITLE__</h1>
    </div>
    <div class="controls">
      <div class="search-wrap">
        <input id="searchInput" type="search" placeholder="搜索知识点..." aria-label="搜索节点">
      </div>
      <button class="btn" id="btnDepth1" title="仅展开一级章节">主干</button>
      <button class="btn" id="btnDepth2" title="展开到二级分支">2层</button>
      <button class="btn" id="btnExpandAll" title="展开全部节点">全展</button>
      <button class="btn" id="btnFit" title="自适应画布">适配</button>
      <button class="btn" id="btnZoomIn" title="放大">+</button>
      <button class="btn" id="btnZoomOut" title="缩小">−</button>
      <button class="btn" id="btnCopyMd" title="复制 Markdown 大纲">复制MD</button>
      <button class="btn primary" id="btnExportSvg" title="下载 SVG 矢量图">导出SVG</button>
      <button class="btn" id="btnTheme" title="切换浅色/深色主题">🌗</button>
    </div>
  </header>

  <main id="stage">
    <svg id="mindmap" xmlns="http://www.w3.org/2000/svg">
      <g id="viewport"></g>
    </svg>
  </main>

  <aside id="inspector" aria-live="polite">
    <div class="insp-head">
      <div>
        <div class="insp-crumb" id="inspCrumb"></div>
        <h2 class="insp-title" id="inspTitle"></h2>
      </div>
      <button class="btn" id="btnCloseInsp" style="padding:2px 8px;">✕</button>
    </div>
    <div id="inspBody"></div>
  </aside>

  <div class="stats-pill" id="statsPill"></div>
  <div class="toast" id="toast"></div>

<script>
const TREE_DATA = __TREE_JSON__;
const RAW_MARKDOWN = __RAW_MD_JSON__;

const BRANCH_PALETTE = [
  "#0F766E", "#B45309", "#1D4ED8", "#9F1239",
  "#4D7C0F", "#0369A1", "#C2410C", "#4338CA"
];

let nodeById = new Map();
let parentById = new Map();
let branchColorById = new Map();
let collapsed = new Set();
let selectedId = null;
let matchedIds = new Set();
let totalNodes = 0;

function indexTree(node, parent = null, branchIdx = -1) {
  totalNodes++;
  nodeById.set(node.id, node);
  if (parent) parentById.set(node.id, parent);
  const color = node.depth === 0
    ? "#0F766E"
    : BRANCH_PALETTE[(branchIdx >= 0 ? branchIdx : 0) % BRANCH_PALETTE.length];
  branchColorById.set(node.id, color);
  (node.children || []).forEach((ch, idx) => {
    indexTree(ch, node, node.depth === 0 ? idx : branchIdx);
  });
}
indexTree(TREE_DATA);

// Default: collapse depth >= 3 when tree is very large (>45 nodes)
if (totalNodes > 45) {
  nodeById.forEach(n => {
    if (n.depth >= 2 && n.children && n.children.length > 0) collapsed.add(n.id);
  });
}

function measureTextWidth(str, fontSize) {
  let w = 0;
  for (const ch of str) {
    w += ch.charCodeAt(0) > 255 ? fontSize * 1.02 : fontSize * 0.62;
  }
  return w;
}

function wrapLines(text, maxCharsWidth, fontSize) {
  const words = text.split("");
  const lines = [];
  let cur = "";
  for (const ch of words) {
    if (measureTextWidth(cur + ch, fontSize) > maxCharsWidth && cur.length > 0) {
      lines.push(cur);
      cur = ch;
    } else {
      cur += ch;
    }
  }
  if (cur) lines.push(cur);
  return lines.length ? lines : [""];
}

function computeBox(node) {
  const isRoot = node.depth === 0;
  const fontSize = isRoot ? 17 : 13.5;
  const maxW = isRoot ? 240 : 250;
  const lines = wrapLines(node.label, maxW, fontSize);
  const contentW = Math.max(...lines.map(l => measureTextWidth(l, fontSize)), 60);
  const padX = isRoot ? 22 : 16;
  const padY = isRoot ? 14 : 9;
  const lineH = isRoot ? 24 : 20;
  return {
    lines,
    fontSize,
    lineH,
    w: Math.ceil(contentW + padX * 2 + (node.note ? 10 : 0)),
    h: Math.ceil(lines.length * lineH + padY * 2)
  };
}

function layoutTree(root) {
  const vGap = 16;
  const hGap = 54;
  const boxes = new Map();

  function measureSubtree(node) {
    const box = computeBox(node);
    boxes.set(node.id, box);
    const visChildren = collapsed.has(node.id) ? [] : (node.children || []);
    if (!visChildren.length) {
      box.subH = box.h;
      return box.subH;
    }
    let sum = 0;
    visChildren.forEach((ch, i) => {
      sum += measureSubtree(ch);
      if (i > 0) sum += vGap;
    });
    box.subH = Math.max(box.h, sum);
    return box.subH;
  }

  measureSubtree(root);

  const placed = [];
  const edges = [];

  function place(node, x, topY) {
    const box = boxes.get(node.id);
    const y = topY + (box.subH - box.h) / 2;
    placed.push({ node, x, y, ...box });

    const visChildren = collapsed.has(node.id) ? [] : (node.children || []);
    if (!visChildren.length) return;
    let totalChH = 0;
    visChildren.forEach((ch, i) => {
      totalChH += boxes.get(ch.id).subH + (i > 0 ? vGap : 0);
    });
    let curY = topY + (box.subH - totalChH) / 2;
    const childX = x + box.w + hGap;
    visChildren.forEach(ch => {
      const chBox = boxes.get(ch.id);
      const chY = curY + (chBox.subH - chBox.h) / 2;
      edges.push({
        from: { x: x + box.w, y: y + box.h / 2 },
        to: { x: childX, y: chY + chBox.h / 2 },
        color: branchColorById.get(ch.id)
      });
      place(ch, childX, curY);
      curY += chBox.subH + vGap;
    });
  }

  place(root, 40, 40);
  return { placed, edges };
}

const svg = document.getElementById("mindmap");
const viewport = document.getElementById("viewport");
const stage = document.getElementById("stage");
let panX = 40, panY = 40, scale = 1;

function applyTransform() {
  viewport.setAttribute("transform", `translate(${panX}, ${panY}) scale(${scale})`);
}

function el(tag, attrs = {}, text = null) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  if (text !== null) e.textContent = text;
  return e;
}

let lastBounds = { w: 800, h: 500 };

function render() {
  const { placed, edges } = layoutTree(TREE_DATA);
  viewport.innerHTML = "";

  let maxX = 0, maxY = 0;
  placed.forEach(p => {
    maxX = Math.max(maxX, p.x + p.w + 80);
    maxY = Math.max(maxY, p.y + p.h + 80);
  });
  lastBounds = { w: maxX, h: maxY };

  // Render edges
  const edgeG = el("g");
  edges.forEach(ed => {
    const midX = (ed.from.x + ed.to.x) / 2;
    const d = `M ${ed.from.x} ${ed.from.y} C ${midX} ${ed.from.y}, ${midX} ${ed.to.y}, ${ed.to.x} ${ed.to.y}`;
    edgeG.appendChild(el("path", { d, class: "link", stroke: ed.color }));
  });
  viewport.appendChild(edgeG);

  // Render nodes
  const nodeG = el("g");
  placed.forEach(p => {
    const { node, x, y, w, h, lines, lineH } = p;
    const isRoot = node.depth === 0;
    const color = branchColorById.get(node.id);
    const g = el("g", {
      class: `node-group${selectedId === node.id ? " selected" : ""}${matchedIds.has(node.id) ? " matched" : ""}`,
      transform: `translate(${x}, ${y})`
    });

    const fill = isRoot ? color : "var(--node-bg)";
    const stroke = color;
    g.appendChild(el("rect", { class: "node-box", width: w, height: h, fill, stroke }));

    if (!isRoot) {
      g.appendChild(el("rect", {
        x: 0, y: 0, width: 5, height: h, rx: 3, fill: color
      }));
    }

    const startY = (h - lines.length * lineH) / 2 + lineH * 0.76;
    lines.forEach((ln, idx) => {
      const t = el("text", {
        x: isRoot ? 22 : 16,
        y: startY + idx * lineH,
        class: isRoot ? "node-root-label" : "node-label"
      }, ln);
      g.appendChild(t);
    });

    if (node.note) {
      g.appendChild(el("circle", { cx: w - 10, cy: 10, r: 3.5, class: "note-dot" }));
    }

    g.addEventListener("click", (ev) => {
      ev.stopPropagation();
      selectedId = node.id;
      showInspector(node);
      render();
    });

    // Collapse/expand toggle badge for nodes with children
    const childCount = (node.children || []).length;
    if (childCount > 0 && !isRoot) {
      const isCol = collapsed.has(node.id);
      const tg = el("g", { class: "toggle-badge", transform: `translate(${w + 11}, ${h / 2})` });
      tg.appendChild(el("circle", { r: 9.5, class: "toggle-circle", stroke: color }));
      tg.appendChild(el("text", { class: "toggle-text", fill: color }, isCol ? String(childCount) : "−"));
      tg.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (collapsed.has(node.id)) collapsed.delete(node.id);
        else collapsed.add(node.id);
        render();
      });
      g.appendChild(tg);
    }

    nodeG.appendChild(g);
  });
  viewport.appendChild(nodeG);

  document.getElementById("statsPill").textContent =
    `可见节点 ${placed.length} / 总计 ${totalNodes} · 点击节点看详解 · 滚轮缩放拖拽`;
  applyTransform();
}

function fitView() {
  const rect = stage.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const sx = (rect.width - 48) / lastBounds.w;
  const sy = (rect.height - 48) / lastBounds.h;
  scale = Math.max(0.28, Math.min(1.15, Math.min(sx, sy)));
  panX = Math.max(20, (rect.width - lastBounds.w * scale) / 2);
  panY = Math.max(20, (rect.height - lastBounds.h * scale) / 2);
  applyTransform();
}

function showInspector(node) {
  const panel = document.getElementById("inspector");
  const crumbs = [];
  let cur = node;
  while (cur) {
    crumbs.unshift(cur.label);
    cur = parentById.get(cur.id);
  }
  document.getElementById("inspCrumb").textContent = crumbs.slice(0, -1).join(" › ") || "全书中心主题";
  document.getElementById("inspTitle").textContent = node.label;
  const body = document.getElementById("inspBody");
  body.innerHTML = "";

  if (node.note) {
    const div = document.createElement("div");
    div.className = "insp-note";
    div.textContent = node.note;
    body.appendChild(div);
  }
  const kids = node.children || [];
  if (kids.length) {
    const ul = document.createElement("ul");
    ul.className = "insp-children";
    kids.forEach(k => {
      const li = document.createElement("li");
      li.textContent = k.note ? `${k.label} — ${k.note}` : k.label;
      ul.appendChild(li);
    });
    body.appendChild(ul);
  } else if (!node.note) {
    const p = document.createElement("p");
    p.style.cssText = "font-size:13px;color:var(--muted);margin:0;";
    p.textContent = "叶节点：可对照精读手册对应章节深入理解。";
    body.appendChild(p);
  }
  panel.classList.add("open");
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 1800);
}

// Pan & Zoom
let dragging = false, startX = 0, startY = 0;
stage.addEventListener("mousedown", e => {
  if (e.target.closest(".node-group")) return;
  dragging = true; startX = e.clientX - panX; startY = e.clientY - panY;
  stage.classList.add("dragging");
});
window.addEventListener("mousemove", e => {
  if (!dragging) return;
  panX = e.clientX - startX; panY = e.clientY - startY;
  applyTransform();
});
window.addEventListener("mouseup", () => {
  dragging = false; stage.classList.remove("dragging");
});
stage.addEventListener("wheel", e => {
  e.preventDefault();
  const rect = stage.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;
  const factor = e.deltaY < 0 ? 1.1 : 0.9;
  const nextScale = Math.max(0.22, Math.min(2.6, scale * factor));
  panX = mx - (mx - panX) * (nextScale / scale);
  panY = my - (my - panY) * (nextScale / scale);
  scale = nextScale;
  applyTransform();
}, { passive: false });

// Controls
document.getElementById("btnDepth1").onclick = () => {
  collapsed.clear();
  nodeById.forEach(n => { if (n.depth >= 1 && (n.children || []).length) collapsed.add(n.id); });
  render(); fitView();
};
document.getElementById("btnDepth2").onclick = () => {
  collapsed.clear();
  nodeById.forEach(n => { if (n.depth >= 2 && (n.children || []).length) collapsed.add(n.id); });
  render(); fitView();
};
document.getElementById("btnExpandAll").onclick = () => {
  collapsed.clear(); render(); fitView();
};
document.getElementById("btnFit").onclick = fitView;
document.getElementById("btnZoomIn").onclick = () => { scale = Math.min(2.6, scale * 1.18); applyTransform(); };
document.getElementById("btnZoomOut").onclick = () => { scale = Math.max(0.22, scale / 1.18); applyTransform(); };
document.getElementById("btnCloseInsp").onclick = () => {
  document.getElementById("inspector").classList.remove("open");
  selectedId = null; render();
};
document.getElementById("btnTheme").onclick = () => {
  const cur = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
};
document.getElementById("btnCopyMd").onclick = async () => {
  try {
    await navigator.clipboard.writeText(RAW_MARKDOWN);
    showToast("已复制 Markdown 大纲（可直接导入 XMind / Obsidian / Markmap）");
  } catch {
    showToast("当前环境不支持剪贴板，请直接打开同目录 02-mindmap.md");
  }
};
document.getElementById("btnExportSvg").onclick = () => {
  const clone = svg.cloneNode(true);
  const vp = clone.querySelector("#viewport");
  vp.setAttribute("transform", "translate(20, 20) scale(1)");
  clone.setAttribute("width", String(Math.ceil(lastBounds.w)));
  clone.setAttribute("height", String(Math.ceil(lastBounds.h)));
  clone.setAttribute("viewBox", `0 0 ${Math.ceil(lastBounds.w)} ${Math.ceil(lastBounds.h)}`);
  const style = document.createElementNS("http://www.w3.org/2000/svg", "style");
  style.textContent = `
    .link{fill:none;stroke-width:2.2;stroke-opacity:.75}
    .node-box{rx:10;ry:10;stroke-width:1.8;fill:#ffffff}
    .node-label{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;font-size:13.5px;fill:#1c232b}
    .node-root-label{font-family:Georgia,"Songti SC",serif;font-size:17px;font-weight:700;fill:#ffffff}
    .toggle-badge{display:none}
  `;
  clone.insertBefore(style, clone.firstChild);
  const blob = new Blob([new XMLSerializer().serializeToString(clone)], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = "__SVG_FILENAME__"; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  showToast("已导出矢量 SVG 文件");
};

document.getElementById("searchInput").addEventListener("input", e => {
  const q = e.target.value.trim().toLowerCase();
  matchedIds.clear();
  if (q) {
    nodeById.forEach(n => {
      if ((n.label + " " + (n.note || "")).toLowerCase().includes(q)) {
        matchedIds.add(n.id);
        // Auto-expand ancestors so matches are visible
        let p = parentById.get(n.id);
        while (p) { collapsed.delete(p.id); p = parentById.get(p.id); }
      }
    });
  }
  render();
});

render();
fitView();
window.addEventListener("resize", fitView);
</script>
</body>
</html>
"""


def build_html(md_path: Path, output_path: Path, custom_title: str | None = None) -> Path:
    md_text = md_path.read_text(encoding="utf-8")
    parsed_title, tree = parse_markdown_mindmap(md_text, fallback_title=md_path.stem)
    page_title = custom_title or parsed_title
    svg_name = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff_-]+", "-", page_title).strip("-") or "mindmap"

    rendered = (
        HTML_TEMPLATE.replace("__PAGE_TITLE__", html.escape(page_title))
        .replace("__TREE_JSON__", json.dumps(tree, ensure_ascii=False))
        .replace("__RAW_MD_JSON__", json.dumps(md_text, ensure_ascii=False))
        .replace("__SVG_FILENAME__", f"{svg_name}.svg")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a zero-dependency offline interactive SVG mind map HTML from Markdown."
    )
    parser.add_argument("input", help="Input Markmap-compatible Markdown file")
    parser.add_argument("-o", "--output", help="Output HTML path (defaults to sibling .html)")
    parser.add_argument("--title", help="Optional custom page title")
    args = parser.parse_args()

    in_path = Path(args.input).expanduser()
    if not in_path.is_file():
        print(f"Error: input Markdown not found: {in_path}", file=sys.stderr)
        return 2

    out_path = Path(args.output).expanduser() if args.output else in_path.with_suffix(".html")
    result = build_html(in_path, out_path, custom_title=args.title)
    print(f"OK: {result.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
