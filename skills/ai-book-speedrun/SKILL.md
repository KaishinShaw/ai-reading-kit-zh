---
name: ai-book-speedrun
description: >-
  Use when the user wants to speed-read or deeply unpack a book within 1-2 hours from a PDF, EPUB, text/notes, or book title — including requests mentioning "#AI读书", "速通一本书", "拆书", turning a book into visual study pages, mind maps, follow-up books/films with exact segments, or a playable book quest game.
---

# AI Book Speedrun（`#AI读书` 一两小时速通一本书）

Turn any book into an offline-ready visual learning kit that takes 1–2 hours to master: a structured chapter-by-chapter handbook, an interactive mind map, curated follow-up books and films with precise viewing segments, and a dual-mode playable quest game—all archived on a local bookshelf.

## Core Principles

- **Anchor to the real Table of Contents (TOC)**: Always build the explanation around the book's actual directory skeleton (correcting the common Chinese prompt typo “以这本书的目前为骨干” → **“以这本书的目录为骨干”**). If a source has no formal TOC, reconstruct a clean logical chapter skeleton first and state that clearly.
- **Route each deliverable to the right visual engine**: `answer-me-with-html` blocks `<script>` tags by design, so use it for the reading handbook (Steps 1, 3, 4), while routing the interactive mind map (Step 2) to the bundled SVG builder / `mindmap-zh` and the playable quest game (Step 5) to standalone HTML guided by `frontend-design` and `generative_ui`.
- **Zero fabricated citations**: Verify book editions (Simplified Chinese → Traditional Chinese → English fallback) and film episodes/timestamps whenever web search is available. Never invent fake Chinese publishers or exact timestamps you have not checked.

## Quick Reference: Deliverables & Paths

Default archive root (unless the user specifies another directory):
- Active workspace present → `<workspace>/reading-archive/<book-slug>/`
- No active workspace → `~/Documents/ai-reading-archive/<book-slug>/`

| Output File | Covers | Engine / Spec |
| :--- | :--- | :--- |
| `01-handbook.html` | Step 1 (TOC精讲) + Step 3 (三本延展书) + Step 4 (影视精准导看) | `answer-me-with-html` (`template: doc`) or `visual-explainer` |
| `02-mindmap.md` | Step 2 思维导图源文件（兼容 Markmap / XMind / Obsidian） | Standard Markmap Markdown (`mindmap-zh` compatible) |
| `02-mindmap.html` | Step 2 离线交互式思维导图（折叠/搜索/节点解析/导SVG） | `python3 "<skill-dir>/scripts/build_mindmap.py"` |
| `03-quest-game.html` | Step 5 双模式知识闯关游戏（未读速通 / 已读深挖） | `frontend-design` + `generative_ui` + `references/game-design-spec.md` |
| `index.html` & `../bookshelf.html` | 单书总览入口、120分钟进度清单与个人速通书架 | `python3 "<skill-dir>/scripts/archive_index.py"` |

> Locate `<skill-dir>` as the directory containing this `SKILL.md` (e.g., `~/.gemini/config/plugins/ai-reading-kit-zh/skills/ai-book-speedrun` or `~/.gemini/config/skills/ai-book-speedrun`). Always invoke bundled scripts through `python3` or `bash`, never by bare path.

---

## Workflow

### Phase 0: Ingest Source & Lock the TOC Skeleton

1. **Determine input type**:
   - **PDF / EPUB / TXT / MD file**: Run the bundled inspector first to capture metadata and the real TOC without flooding context:
     ```bash
     python3 "<skill-dir>/scripts/extract_book.py" inspect "<book-file>"
     ```
     - If `scanned_warning: true`, inform the user the PDF is image-based and consult the `pdf` skill (OCR) or read key pages natively.
     - Read chapters in targeted page/spine slices as needed:
       ```bash
       python3 "<skill-dir>/scripts/extract_book.py" chunk "<book-file>" --start 1 --end 30
       ```
   - **Book title only (no file uploaded)**: Use web search (if available) to verify the real TOC, author, publication details, and core arguments. Explicitly tag `资料来源：公开目录与联网核验（未上传原书全文）` in the handbook and archive metadata.
2. **Choose `<book-slug>`**: Short kebab-case English or pinyin identifier (e.g., `thinking-fast-and-slow`, `santi-1`). Create the target directory `<archive-root>/<book-slug>/`.

### Phase 1: Research Follow-Up Books (Step 3) & Films (Step 4)

Read [references/book-and-film-rules.md](./references/book-and-film-rules.md) before drafting Steps 3 and 4.

- **3 Follow-up Books**: Cover complementary roles (prerequisite/contrast, deeper dive, practical transfer). Enforce strict language fallback: **Simplified Chinese → Traditional Chinese (only if no Simplified edition exists) → English (only if neither Chinese edition exists)**. State the edition language and reason explicitly for every book.
- **3–5 Follow-up Films / Series / Documentaries**: Prioritize **US, Hong Kong, Taiwan, and Mainland China** productions across movies, TV series, and documentaries. Every entry MUST specify **which episodes** (for series) or **which minute range / concrete scene anchors** (for films/documentaries) illuminate which exact chapter/concept in the book.

### Phase 2: Render Handbook (`01-handbook.html`)

Read [references/visualization-routing.md](./references/visualization-routing.md) for the exact `answer-me-with-html` (`template: doc`) draft skeleton and optional `visual-explainer` / `excalidraw-diagram` branches.

- Write the complete book handbook covering:
  1. Core thesis lead + book metadata `kv` + 120-minute speedrun `timeline`;
  2. Full TOC `tree` overview;
  3. Chapter-by-chapter deep walkthrough aligned to the real TOC (using `flow`, `timeline`, `callout`, or comparison tables wherever structure beats prose);
  4. High-value counter-intuitive insights (Myth vs Book);
  5. Verified Step 3 book table (`{table sort}`) and Step 4 film table (`{table sort filter}`).
- Render directly to `<archive-root>/<book-slug>/01-handbook.html` via `answer-me-with-html`'s `am.mjs render - --no-open -o ...`. Fix any `✗` draft errors and tighten excessive STE warnings.

### Phase 3: Build Interactive Mind Map (`02-mindmap.md` & `02-mindmap.html`)

1. Write `<archive-root>/<book-slug>/02-mindmap.md` in Markmap-compatible format (`title` + `markmap` frontmatter, single `#` root, `##` chapter branches, concise 3–4 level phrases). Append ` :: <1-sentence explanation>` to key nodes so learners see rich notes on click.
2. Compile the offline interactive SVG mind map:
   ```bash
   python3 "<skill-dir>/scripts/build_mindmap.py" "<archive-root>/<book-slug>/02-mindmap.md" -o "<archive-root>/<book-slug>/02-mindmap.html"
   ```
3. *(Optional)* If the user specifically requests Markmap.js style or an editable whiteboard diagram, also invoke `mindmap-zh` (`render.sh`) or `excalidraw-diagram` as documented in [references/visualization-routing.md](./references/visualization-routing.md).

### Phase 4: Build Dual-Mode Knowledge Quest Game (`03-quest-game.html`)

Read [references/game-design-spec.md](./references/game-design-spec.md) and apply `frontend-design` visual principles before writing HTML.

- Ground the color palette and typography in the book's subject matter (never generic purple-gradient AI templates).
- Build a 100% offline self-contained `<archive-root>/<book-slug>/03-quest-game.html` featuring:
  - **Two modes**: *速通启蒙模式* (unopened-book readers get a 30-second concept briefing card before each level) and *深度挑战模式* (readers who finished the book jump straight into high-distractor scenarios & myth-busting);
  - **4–6 chapter levels + 1 capstone Boss level** mixing at least **3 mechanic types** (scenario decision, myth vs truth, sequence/matching, multi-round Boss);
  - **Immediate learning feedback** on every answer citing the exact chapter/concept + takeaway note collection;
  - **Completion dashboard** with per-chapter mastery bars, retry-wrong-only mode, Markdown review copy, and links back to `./index.html`.

### Phase 5: Archive & Generate Bookshelf Index

Run the archiver to create `<archive-root>/<book-slug>/index.html` and update `<archive-root>/bookshelf.html`:

```bash
python3 "<skill-dir>/scripts/archive_index.py" \
  --archive-root "<archive-root>" \
  --slug "<book-slug>" \
  --title "书名" \
  --author "作者" \
  --subtitle "副标题" \
  --takeaway "一句话核心命题" \
  --source-type "PDF 原书 / 公开资料" \
  --tags "标签1,标签2"
```

---

## Quality Gate & Common Mistakes

Verify every item before replying to the user:

| Failure Mode | Why It Breaks the Experience | Required Fix |
| :--- | :--- | :--- |
| Summarizing from memory when a PDF was provided | Misses the author's real chapter structure and specific cases | Run `extract_book.py inspect` + `chunk` before writing |
| Putting interactive game JS inside `answer-me-with-html` | `am` strips/disables inline `<script>`, yielding a dead page | Keep handbook in `01-handbook.html` and game in standalone `03-quest-game.html` |
| Recommending 3 English books without checking Chinese editions | Violates Step 3 priority tiers | Explicitly check Simplified → Traditional → English and record version status |
| Vague film tips ("worth watching") or fabricated timestamps | Users cannot jump to the relevant scene or lose trust on wrong times | Give exact episode numbers or verified minute ranges / concrete scene anchors |
| Flat 5-question multiple-choice quiz with no briefing cards | People who haven't read the book cannot learn from playing | Include 30s concept briefing cards in beginner mode + 3+ mechanics + chapter explanations |
| Forgetting to run `archive_index.py` | Artifacts scatter without a unified entry or bookshelf record | Always finish with `archive_index.py` and share clickable `file://` links to `index.html`, handbook, mind map, game, and `bookshelf.html` |
