# 多可视化技能协同路由协议

`ai-book-speedrun` 并非孤立工作，而是作为总编排技能，把一本书的不同学习维度路由给本机最擅长的可视化引擎，最后统一收口到书本归档总览页。

---

## 一、技能分工矩阵

| 速通步骤 | 目标产物 | 首选引擎 | 备选 / 增强技能 | 选型原因 |
| :--- | :--- | :--- | :--- | :--- |
| **Step 0 书籍读取** | 目录骨架与分章文本 | 内置 `scripts/extract_book.py` + 系统 `pdfinfo`/`pdftotext` | `pdf` 技能（扫描版 OCR / 复杂表格 PDF） | 避免 300+ 页大 PDF 撑爆上下文，确保先抓真实目录再精读 |
| **Step 1 + 3 + 4 精读与书影** | `01-handbook.html` | **`answer-me-with-html`**（`template: doc`） | **`visual-explainer`**（需手绘机制图/动效步进时） | `answer-me-with-html` 的 `doc` 模板自动带大纲侧栏、无面板上限、组件丰富（`kv`/`callout`/`tree`/`flow`/`timeline`/可筛选表格），但禁用 `<script>` |
| **Step 2 思维导图** | `02-mindmap.md` + `02-mindmap.html` | 内置 `scripts/build_mindmap.py`（零依赖离线 SVG + 知识点弹窗） | **`mindmap-zh`**（需标准 `markmap-cli` 渲染时）；**`excalidraw-diagram`**（需手绘白板 `.excalidraw` 概念图时） | `02-mindmap.md` 采用 100% Markmap 兼容语法，两套渲染器无缝互通 |
| **Step 5 闯关游戏** | `03-quest-game.html` | **`frontend-design`** 美学规范 + **`generative_ui`** 交互规范 + `references/game-design-spec.md` | — | 需要完整 JS 状态机（双模式、关卡解锁、即时解析、得分雷达），不能放进禁用 `<script>` 的 `answer-me-with-html` |
| **统一归档入口** | `index.html` + `bookshelf.html` | 内置 `scripts/archive_index.py` | — | 确定性归档与跨书籍书架索引，免去重复手写入口页 |

---

## 二、与 `answer-me-with-html` 的联动规范

定位 `am.mjs` 路径（通常在 `~/.gemini/config/skills/answer-me-with-html/scripts/am.mjs`），在渲染 `01-handbook.html` 时遵守以下配置：

```markdown
---
template: doc
theme: auto
lang: zh
title: 《书名》1~2小时速通精读手册
subtitle: 一句话概括全书核心命题
file: <book-slug>-handbook
author: 原书作者
mode: 目录骨干精读 · 含延展书单与影视导看
---
```

### 必选章节骨架（在 `template: doc` 中无 8 面板限制）
1. **顶部 Lead（1–2 句）**：直接亮出全书核心结论与底层问题，不写“下面我将为你介绍”类寒暄。
2. **`## 全书档案与 120 分钟速通路线`**（`kv` + `timeline`）：书籍元信息、资料来源说明（原书 PDF 还是公开资料）、2 小时分段学习节奏（精读 45m → 导图复盘 20m → 闯关测验 30m → 延伸书影索引 25m）。
3. **`## 目录骨干全景图`**（`tree`）：完整映射原书目录大纲，每节点附 10–15 字核心主张。
4. **`## 逐章精讲（按原书目录）`**：按原书「篇/部分」或章节分组展开；有因果/演进/架构关系时优先用 `flow`、`state`、`timeline`、`annot` 表达，避免大段纯文字墙。
5. **`## 核心概念与反直觉洞见`**（`callout` + 对比表格）：提炼 3–5 个最易误解的观点，用「常见误解 vs 原书洞见」对照。
6. **`## 延展阅读：三本进阶书单`**（Markdown 表格 + `{table sort}`）：严格按 `references/book-and-film-rules.md` 填写版本语言降级阶梯、对应章节与理由。
7. **`## 延展观影：精准片段导看`**（Markdown 表格 + `{table sort filter}`）：列出影片产地、类型、精确集数/分钟区间、对应原书知识点与思考题。

### 执行命令（指定 `-o` 直接输出到书籍归档目录）
```bash
node "$HOME/.gemini/config/skills/answer-me-with-html/scripts/am.mjs" render - --no-open -o "<archive-dir>/01-handbook.html" <<'AM_EOF'
...
AM_EOF
```
> 跨宿主路径说明：在 Antigravity 中位于 `$HOME/.gemini/config/skills/answer-me-with-html/`；若在 Claude Code 或 Codex / Cursor 宿主中使用，替换为 `$HOME/.claude/skills/answer-me-with-html/` 或 `$HOME/.agents/skills/answer-me-with-html/`。
- 如果 `am render` 报 `✗` 语法错误，修改保存的草稿后重新渲染直到出现 `✓`；
- 如果报 `STE warnings`，修正冗长句、过多“的”字或空泛套话后最多重跑 2 轮。
- 若环境中未安装 `answer-me-with-html`，降级使用 `visual-explainer` 或直接生成结构清晰的语义化自包含 HTML 手册。

---

## 三、与 `mindmap-zh` / `excalidraw-diagram` 的可选联动

### 1. 默认离线导图（总是生成）
先写标准 Markmap 兼容大纲 `<archive-dir>/02-mindmap.md`（遵循 `mindmap-zh` 格式：`title` + `markmap` frontmatter + 唯一 `#` 中心主题 + `##` 一级章节 + `-` 子节点；并支持在节点末尾追加 ` :: 精要解析` 供交互弹窗显示），然后运行：
```bash
python3 "<skill-dir>/scripts/build_mindmap.py" "<archive-dir>/02-mindmap.md" -o "<archive-dir>/02-mindmap.html"
```

### 2. 追加标准 Markmap 渲染（当用户要求 Markmap 风格时）
如果已安装 `mindmap-zh`（如 `$HOME/.gemini/config/skills/mindmap-zh/scripts/render.sh`）且有网络/缓存支持 `npx markmap-cli`，可额外生成 `<archive-dir>/02-mindmap-markmap.html`：
```bash
bash "$HOME/.gemini/config/skills/mindmap-zh/scripts/render.sh" "<archive-dir>/02-mindmap.md"
```
> 注意：`mindmap-zh` 的 `render.sh` 默认输出同名 `.html`，若不想覆盖 `02-mindmap.html`，可先复制一份不含 `::` 注释的纯净 `.markmap.md` 再渲染。

### 3. 追加手绘概念图（当用户要求 Excalidraw 白板图时）
读取 `excalidraw-diagram` 技能，提炼全书最核心的一个视觉隐喻/机制图（不要把全书目录塞进一张图），生成 `<archive-dir>/02-concept-map.excalidraw`。

---

## 四、与 `visual-explainer` 的增强联动（按需触发）
当满足以下任一条件时，可额外调用 `visual-explainer` 生成专题深度机制页 `<archive-dir>/01b-mechanism.html`：
- 书籍核心是一个多阶段动态系统、经济/物理/计算机制或复杂历史演化；
- 用户明确要求“画机制图”“带步进动画讲解”或“做一页幻灯片 / 讲解视频”。
