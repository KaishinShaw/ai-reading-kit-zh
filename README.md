# AI Reading Kit ZH · `#AI读书` 一两小时速通一本书

<p align="center">
  <img src="./assets/logo.svg" width="96" height="96" alt="AI Reading Kit ZH Logo" />
</p>

<p align="center">
  <strong>简体中文</strong> | <a href="./README_EN.md">English</a>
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

> 面向中文深度阅读工作流的 AI Agent 速通读书套件：把任何一本书（PDF / EPUB / 读书笔记 / 书名）转化为一套 **1~2 小时即可速通的离线可视化学习包**——目录骨干精读手册 + 交互式思维导图 + 三级语言降级延展书单 + 精准到集数/分钟的影视导看 + 双模式可玩知识闯关游戏 + 个人速通书架归档。

支持 **Google Antigravity Plugin**（含 `plugin.json`、矢量图标与一键开关管理），同时兼容 **Claude Code / Codex / Cursor / OpenCode** 等一切支持 Agent Skills (`SKILL.md`) 规范的 AI 助手。

---

## 核心特性（五步速通 × 多引擎协同）

| 步骤 | 核心产出 | 协同引擎 / 脚本 | 亮点 |
| :--- | :--- | :--- | :--- |
| **Step 0 · 骨架提取** | 真实目录（TOC）与分章文本 | 内置 `extract_book.py`（零依赖支持 PDF / EPUB / TXT / MD） | 先抓原书目录再精读，避免大部头 PDF 截断或凭空编造章节 |
| **Step 1 · 目录精读** | `01-handbook.html` | `answer-me-with-html`（`template: doc`） / `visual-explainer` | 带右侧大纲导航栏的线性精读页，融合结构树、因果流程图与反直觉对照表 |
| **Step 2 · 思维导图** | `02-mindmap.html` + `02-mindmap.md` | 内置 `build_mindmap.py` + 可选 `mindmap-zh` / `excalidraw-diagram` | 100% 离线可缩放/折叠/搜索/点击看详解/导出 SVG；源文件原生兼容 Markmap、XMind 与 Obsidian |
| **Step 3 · 延展三书** | 嵌入精读手册排序表 | `references/book-and-film-rules.md` | 严格遵守 **简体中文 → 繁体中文 → 英文原版** 降级顺序并核验真实版本 |
| **Step 4 · 精准影单** | 嵌入精读手册筛选表 | `references/book-and-film-rules.md` | 优先美/港/台/陆电影、剧集、纪录片，精确标注**看哪几集 / 哪几分钟或关键桥段**及对应知识点 |
| **Step 5 · 闯关游戏** | `03-quest-game.html` | `frontend-design` + `generative_ui` + `game-design-spec.md` | **未读速通模式**（关前 30 秒概念速览卡）+ **已读挑战模式**，混合 3+ 题型、原书坐标即时解析与通关复盘 |
| **Archive · 书架归档** | `index.html` + `bookshelf.html` | 内置 `archive_index.py` | 每本书生成独立学习封面页（含 120 分钟打卡进度条），并自动维护可搜索的个人书架 |

---

## 工作流架构

```mermaid
flowchart LR
    Book["PDF / EPUB / 笔记 / 书名"] --> Extract["extract_book.py\n提取真实目录与章节"]
    Extract --> Handbook["01-handbook.html\nanswer-me-with-html (doc)"]
    Extract --> Mindmap["02-mindmap.md / .html\nbuild_mindmap.py / mindmap-zh"]
    Extract --> Game["03-quest-game.html\nfrontend-design 双模式闯关"]
    Handbook --> Index["archive_index.py\nindex.html + bookshelf.html"]
    Mindmap --> Index
    Game --> Index
```

---

## 安装方式

### 1. Google Antigravity（推荐 · 作为 Plugin 安装）

```bash
git clone https://github.com/KaishinShaw/ai-reading-kit-zh.git
cd ai-reading-kit-zh
bash scripts/install.sh --antigravity-plugin
```

安装完成后，在 Antigravity 的 **Customizations** 页面中即可看到 **AI Reading Kit ZH · 速通一本书**（`ai-reading-kit-zh`），支持整体启用/停用。

### 2. 仅安装独立 Skill（Antigravity / Claude Code / Codex / Cursor）

```bash
# Antigravity 独立 Skill
bash scripts/install.sh --antigravity-skill

# Claude Code
bash scripts/install.sh --claude

# Codex / Cursor / 跨 Agent 标准目录 (~/.agents/skills/)
bash scripts/install.sh --agents
```

也可以通过 Open Agent Skills CLI 一行命令直接安装：

```bash
npx skills add KaishinShaw/ai-reading-kit-zh --skill ai-book-speedrun -g
```

### 3. 推荐搭配的热门可视化与辅助技能

本技能独立运行也完整可用；搭配以下开源技能可获得最佳视觉体验：
- [`answer-me-with-html`](https://github.com/QingYunA/answer-me-with-html) — 负责渲染高可读性 `01-handbook.html` 精读手册
- [`visual-explainer`](https://github.com/nicobailon/visual-explainer) — 可选深度机制图与动效步进页
- [`frontend-design`](https://github.com/anthropics/skills) — 提升 `03-quest-game.html` 闯关游戏的排版与审美
- [`mindmap-zh`](https://github.com/galiacheng/mindmap-skills) — 可选 `markmap-cli` 交互导图渲染
- [`excalidraw-diagram`](https://github.com/coleam00/excalidraw-diagram-skill) — 可选生成可编辑手绘白板概念图
- [`pdf`](https://github.com/anthropics/skills) — 处理扫描版 OCR 或复杂 PDF

### 环境要求

- Python 3.9+（纯标准库，**零 pip 依赖**）
- 解析本地 PDF 推荐安装 `poppler-utils`（提供 `pdfinfo` 和 `pdftotext`）
- 联动 `answer-me-with-html` 需要 Node.js 20+

---

## 使用示例

在对话中直接提出需求即可自动触发 `ai-book-speedrun`：

- 「帮我用 1~2 小时速通这本 PDF 书 `~/Downloads/book.pdf`，生成精读手册、思维导图、延展书影单和闯关游戏并归档」
- 「用 `#AI读书` 速通《思考，快与慢》，输出可视化精读包」
- 「把这份读书笔记整理成速通学习包，顺便配三本优先简中的延展书和影视精准片段」

### 默认归档目录结构

- 有激活工作区时：`<workspace>/reading-archive/<book-slug>/`
- 无工作区时：`~/Documents/ai-reading-archive/<book-slug>/`

```text
reading-archive/
├── bookshelf.html              # 可搜索的个人 #AI读书 总书架
├── metadata.json               # 书籍归档元数据
└── <book-slug>/
    ├── index.html              # 单书总览封面与 120 分钟进度打卡
    ├── 01-handbook.html        # 全书精读 + 延展三书 + 精准影视导看
    ├── 02-mindmap.md           # Markmap / XMind / Obsidian 源大纲
    ├── 02-mindmap.html         # 离线交互式 SVG 思维导图
    └── 03-quest-game.html      # 双模式知识闯关游戏
```

---

## 项目目录结构

```text
ai-reading-kit-zh/
├── .github/workflows/ci.yml                      # GitHub Actions 自动化校验与单测
├── plugin.json                                   # Antigravity Plugin 清单
├── README.md                                     # 中文主说明文档
├── README_EN.md                                  # English README
├── LICENSE                                       # MIT 开源协议
├── assets/
│   └── logo.svg                                  # 插件高对比度矢量图标
├── scripts/
│   └── install.sh                                # 跨平台一键安装脚本
├── tests/
│   └── test_smoke.py                             # 清单、隐私脱敏与三支脚本端到端测试
├── evals/
│   ├── evals.json                                # 任务评测用例（skill-creator 规范）
│   └── trigger-eval.json                         # 16 组正/反触发边界评测集
└── skills/
    └── ai-book-speedrun/
        ├── SKILL.md                              # 核心技能指令
        ├── scripts/
        │   ├── extract_book.py                   # PDF / EPUB / TXT 目录与切片提取器
        │   ├── build_mindmap.py                  # 零依赖离线交互 SVG 导图编译器
        │   └── archive_index.py                  # 单书总览页与全局书架生成器
        └── references/
            ├── book-and-film-rules.md            # Step 3 书单降级与 Step 4 影视定位细则
            ├── visualization-routing.md          # 多可视化技能协同路由协议
            └── game-design-spec.md               # Step 5 双模式闯关游戏设计规范
```

---

## 本地测试

```bash
python3 tests/test_smoke.py
```

---

## 许可证

基于 [MIT License](./LICENSE) 开源，欢迎 Fork、Issue 与 PR。
