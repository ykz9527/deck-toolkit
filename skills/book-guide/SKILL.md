---
name: book-guide
description: Use when someone wants to turn a book or a long technical document (a guide, a specification, a style guide, a manual chapter) into a multi-page, interactive web "book" that follows the document's underlying logic tree — pages, screens, linked terms, evidence panels, and a handful of interactive scenes — generated from a structured manuscript (guide.json) by a bundled renderer. Part of the deck family as the multi-page deck; the document supplies structure and knowledge points, the pages restate them in the author's own words. Not a single-screen slide deck (use paper-deck or showcase-deck), not a paragraph-by-paragraph transcription of the document.
---

# Book Guide

## 定位

把一本书或一份长文档做成多页、可交互的网页书。页按内容的包含关系排成一棵树（书 → 章 → 节），页尾「下一页」沿这棵树按文档的建议顺序串成一条线；知识之间的关系（前提、例子、同一机制）不靠挂靠表达，而用术语、横向链接和一张随环节生长的知识导图表达。

和 deck 家族其他 skill 的区别：

- **多页，不是单屏 deck。** 产物是一个目录的多页 HTML，由渲染器从结构化原稿 `guide.json` 生成，不是单文件，也不靠复制模板改 HTML。
- **不是逐段搬运。** 文档只作结构和知识点的参照；用自己的话意译，不搬运原文和原图。
- 一屏一个论点，交互只给静态讲不清的屏。

## 先读什么（渐进披露）

不要一次读完所有文件。

1. 先读这一页，再读 [references/workflow.md](references/workflow.md)：原则和九步流程。
2. 做到哪一步，再打开那一步的文件（见下表）；每个步骤文件末尾列出这一步最容易犯的偏差，全部偏差在 [references/common-pitfalls.md](references/common-pitfalls.md)。
3. 写原稿时查 [references/guide-contract.md](references/guide-contract.md)；选依据来源查 [references/evidence-sources.md](references/evidence-sources.md)。
4. 改页面呈现、导航或样式前读 [references/design.md](references/design.md)。
5. 给知识点标类型、选组件时查 [references/knowledge-types.md](references/knowledge-types.md)。
6. 内容逻辑（一屏一个结论、断言加证据）复用 `references/content-logic.md`；前六种交互机制的可操作参照是 `assets/interaction-patterns.html`；「操作」「输入」两种的模型样板是 `templates/scene-model.js`。

## 原则摘要

1. 页树只表示包含关系，留一条建议顺序；知识关系进横向链接和知识导图；先后的内容不并列。
2. 页面用主题名指路，不用章节编号；`platform` 模式下页面完全不露出参考了原文。
3. 知识点一个不少，原文里没有的不加。
4. 文字贴着原文的论证写，但自己组织结构，不逐句换词；保留原文的限定词。
5. 一屏一个论点：先写这句话，再定知识类型，最后选组件。
6. 组件按关系选；交互和讲稿都要有理由；现有组件不够用时先出草稿让用户选，不自造。
7. 界面只有故事线、页、屏三层，不写讲界面怎么用的句子。
8. 画风不另起：只用主题变量，字号六档，颜色只用模板变量，暗色与暖纸两套主题都验收。

完整原则及优先级见 [references/workflow.md](references/workflow.md)。

## 流程

| 步 | 做什么 | 打开 |
| --- | --- | --- |
| 开工前 | 整本书或长文档：预处理原文，拆环节，定上级页、知识关系、依赖、取舍和术语种子表（只做一章时跳过） | [references/book-plan.md](references/book-plan.md) |
| | **确认点**：全书规划给用户看 | |
| 0–2 | 读源定主线；拆知识点；标知识类型，写理解目标与检验问题；找难点 | [references/step-0-2-read-and-split.md](references/step-0-2-read-and-split.md) |
| 3 | 定依据来源（`source` 默认；`platform` 另记类型缺口） | [references/step-3-evidence-source.md](references/step-3-evidence-source.md) |
| 4 | 定上级页；排页与屏；承接、横向链接与知识导图 | [references/step-4-pages-and-screens.md](references/step-4-pages-and-screens.md) |
| | **确认点**：知识点、依据来源、大纲一次给用户看 | |
| 5 | 每屏写论点，按关系选组件；难点屏多想一种讲法 | [references/step-5-claims-and-components.md](references/step-5-claims-and-components.md) |
| 6 | 写原稿：正文、场景、依据 | [references/step-6-write-and-evidence.md](references/step-6-write-and-evidence.md) |
| 7 | 生成、自动检查、截图验收、对照原文复读、难点屏冷读 | [references/step-7-build-and-check.md](references/step-7-build-and-check.md) |
| | **确认点**：给用户可打开的网页 | |
| 8 | 复盘：组件、引导、依据 | [references/step-8-retrospective.md](references/step-8-retrospective.md) |

全书规划用 [templates/book-plan.md](templates/book-plan.md)，每个环节用 [templates/segment-record.md](templates/segment-record.md) 开一份记录，第 0 步起就往里写；确认点之前的产出原样留在记录里。请别人独立对照原文时，提示词用 [templates/compare-prompts.md](templates/compare-prompts.md)。一个环节做完，回到全书规划更新状态和术语种子表，再做下一个。

## 依据来源

原稿顶层 `evidence_mode` 选择：

- `"source"`（默认）：依据链停在 `source_section` 卡（文档、章节、定位、摘要）；页面可以引用原文章节。
- `"platform"`：接外部知识平台。用 `--cards <平台类型字典.json>` 换类型字典，依据停在平台形状的卡片上，页面不露出参考了原文，并逐个知识点记平台类型缺口。

默认类型字典在 `templates/cards.json`。详见 [references/evidence-sources.md](references/evidence-sources.md)。

## 脚本

在 skill 目录下运行，Python 3.10+（仅标准库）。

| 脚本 | 用法 | 作用 |
| --- | --- | --- |
| `scripts/prepare_source.py` | `python3 scripts/prepare_source.py <书.pdf\|文档.md\|.rst> --out <目录> [--pages 57-88 \| --pdf-pages 80-112 \| --lines 12-470]` | 预处理原文：按页取文字并标出 PDF 页序与印刷页码，去掉每页重复的页眉、页脚和水印（原文不写进任何文件），去掉公共缩进，算页码偏移，导出书签目录；`--pages` 等按范围另出一个环节的文字，可用逗号写多段；两栏排版加 `--reading-order`。PDF 需要 poppler（`pdftotext`、`pdfinfo`），书签目录需要 `mutool` |
| `scripts/render.py` | `python3 scripts/render.py <guide.json> --check` | 校验原稿契约，不生成文件 |
| | `... --out <输出目录>` | 生成多页 HTML 及 `guide.css`、`guide.js` 等 |
| | `... --outline` | 列出已有的页（上级、下一页）、屏（组件）与术语规范屏，供定上级页 |
| | `... --cards <类型字典.json>` | 换知识卡类型字典（默认 `templates/cards.json`） |
| | `... --source-root <目录>` | 源码快照根目录，用来核对 `code_function` 卡的文件、`sha256`、摘录与行号 |
| `scripts/check_pages.js` | `node scripts/check_pages.js <guide.json> <输出目录> [--book] [--only 页#屏] [--shots 目录] [--theme warm]` | 1440×900 无头浏览器逐屏检查：屏高、文字重叠与越界、截断、点不到的控件、脚本错误；场景与终端走遍全部状态；导出截图与 `text.txt`。依赖 Playwright（`npm i playwright`，或设 `PLAYWRIGHT_MODULE`、`CHROMIUM_PATH`） |
| `scripts/check_tokens.py` | `python3 scripts/check_tokens.py` | 检查 `guide.css`、`guide.js`、`figures.py` 里的字号、色值与字体是否超出规范（见 [references/design.md](references/design.md)） |
| `scripts/serve_book.py` | `python3 scripts/serve_book.py <输出目录> [端口]` | 以目录为根起预览服务，监听 `0.0.0.0`，每个响应发 `Cache-Control: no-store`，避免浏览器显示旧页面 |

## 交付要求

- 交付整个输出目录（所有 HTML 与 `assets` 里的 CSS/JS）：HTML 内嵌数据，无 CDN 或远程字体，通过本地 HTTP 查看。除非用户另有指示，不发布到外部服务。
- 给用户的是可打开的网页地址，不是文字设计，也不录视频；确认点（全书规划后，每个环节的第 4 步后、第 7 步后）都要停下来给用户看。
- 先过 `render.py --check`、`check_pages.js`、`check_tokens.py`，再人工看截图，暗色与暖纸两套主题都看；程序量不出的问题（箭头指向空处、线压在文字上、框内文字被挤出）靠截图。
- 对照原文做一次文字复读，最好由没参与写稿的人或子 agent 做，只报丢了条件或例外、自加的论断、事实错三类。
- 不搬运原文和原图：自己的话意译，可短引；图自己画。原文里的真实姓名、邮箱、联系方式换成占位。
- 内容改动改原稿后重新渲染，不直接编辑生成的 HTML。
