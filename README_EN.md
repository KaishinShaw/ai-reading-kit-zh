# AI Reading Kit ZH · 1–2 Hour Visual Book Speedrun Kit

<p align="center">
  <img src="./assets/logo.svg" width="96" height="96" alt="AI Reading Kit ZH Logo" />
</p>

<p align="center">
  <a href="./README.md">简体中文</a> | <strong>English</strong>
</p>

<p align="center">
  <a href="https://github.com/KaishinShaw/ai-reading-kit-zh/actions/workflows/ci.yml">
    <img src="https://github.com/KaishinShaw/ai-reading-kit-zh/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <a href="./LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-0F766E.svg" alt="License: MIT" />
  </a>
  <a href="https://github.com/KaishinShaw/ai-reading-kit-zh/releases">
    <img src="https://img.shields.io/badge/version-v1.0.0-C2410C.svg" alt="Version v1.0.0" />
  </a>
</p>

> A Chinese-first AI Agent reading toolkit (`#AI读书`) that turns any book (PDF, EPUB, reading notes, or title) into a **1–2 hour offline visual speedrun kit**: a chapter-by-chapter HTML handbook anchored to the real Table of Contents, an interactive offline SVG mind map, curated follow-up books (Simplified Chinese → Traditional Chinese → English fallback), films/series/documentaries with exact episodes or timestamps, a dual-mode playable HTML knowledge quest game, and a searchable local bookshelf.

Ships natively as a **Google Antigravity Plugin** (`plugin.json` + vector logo + starter prompts) and works out of the box with **Claude Code, Codex, Cursor, OpenCode**, and any agent supporting the open `SKILL.md` standard.

---

## What It Builds (5-Step Pipeline)

| Stage | Artifact | Engine / Helper | Highlights |
| :--- | :--- | :--- | :--- |
| **Step 0 · Ingest** | Real TOC & chapter slices | `extract_book.py` (zero-dep PDF / EPUB / TXT / MD) | Reads actual book structure before summarizing to avoid fabricated chapters |
| **Step 1 · Handbook** | `01-handbook.html` | `answer-me-with-html` (`template: doc`) or `visual-explainer` | Linear reading layout with outline rail, TOC tree, flow diagrams, and myth-vs-book comparisons |
| **Step 2 · Mind Map** | `02-mindmap.html` + `02-mindmap.md` | `build_mindmap.py` + optional `mindmap-zh` / `excalidraw-diagram` | 100% offline zoomable/collapsible/searchable SVG mind map with node notes & SVG export; source `.md` compatible with Markmap, XMind, and Obsidian |
| **Step 3 · 3 Books** | Embedded sortable table | `references/book-and-film-rules.md` | Enforces **Simplified Chinese → Traditional Chinese → English** fallback with edition verification |
| **Step 4 · Films** | Embedded filterable table | `references/book-and-film-rules.md` | Prioritizes US / HK / Taiwan / Mainland China films, series, and documentaries with **exact episodes or minute ranges / scene anchors** |
| **Step 5 · Quest Game** | `03-quest-game.html` | `frontend-design` + `generative_ui` + `game-design-spec.md` | **Beginner Speedrun Mode** (30s pre-level concept cards) + **Deep Challenge Mode**, 3+ interactive mechanics, chapter citations, and mastery report |
| **Archive · Bookshelf** | `index.html` + `bookshelf.html` | `archive_index.py` | Per-book study cover with 120-minute checklist + searchable personal reading shelf |

---

## Installation

### 1. Google Antigravity Plugin (Recommended)

```bash
git clone https://github.com/KaishinShaw/ai-reading-kit-zh.git
cd ai-reading-kit-zh
bash scripts/install.sh --antigravity-plugin
```

Manage and toggle `ai-reading-kit-zh` directly in Antigravity's **Customizations** panel.

### 2. Standalone Agent Skill (Antigravity / Claude Code / Codex / Cursor)

```bash
# Antigravity standalone skill
bash scripts/install.sh --antigravity-skill

# Claude Code
bash scripts/install.sh --claude

# Cross-agent standard directory (~/.agents/skills/)
bash scripts/install.sh --agents
```

Or install directly via the Open Agent Skills CLI:

```bash
npx skills add KaishinShaw/ai-reading-kit-zh --skill ai-book-speedrun -g
```

### Recommended Companion Skills

- [`answer-me-with-html`](https://github.com/QingYunA/answer-me-with-html) — renders `01-handbook.html`
- [`visual-explainer`](https://github.com/nicobailon/visual-explainer) — optional animated mechanism diagrams
- [`frontend-design`](https://github.com/anthropics/skills) — intentional visual craft for `03-quest-game.html`
- [`mindmap-zh`](https://github.com/galiacheng/mindmap-skills) — optional Markmap CLI rendering
- [`excalidraw-diagram`](https://github.com/coleam00/excalidraw-diagram-skill) — optional editable whiteboard concept maps
- [`pdf`](https://github.com/anthropics/skills) — OCR and advanced PDF handling

### Requirements

- Python 3.9+ (**zero pip dependencies**, standard library only)
- `poppler-utils` (`pdfinfo` and `pdftotext`) recommended for large PDF books
- Node.js 20+ if pairing with `answer-me-with-html`

---

## Local Verification

```bash
python3 tests/test_smoke.py
```

---

## License

Released under the [MIT License](./LICENSE).
