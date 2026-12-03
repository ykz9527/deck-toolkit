# 原稿契约（guide.json）

原稿是 JSON，正文（`description`、`text` 等）接受普通文本与 `[[引用ID|显示文字]]` 标记，渲染器负责转义；`label`、`title`、`nav`、`subject` 按纯文字显示，不能写这个标记（校验会报错）。本文只覆盖按书组织（`organization: "book"`）和下面列出的通用组件；字段以 `scripts/render.py --check` 的校验为准，报错信息里一般直接写了改法。

渲染器不是完整的 JSON Schema 引擎，也不判断叙述是否正确。生成物内嵌数据，携带本地 CSS/JS，通过本地 HTTP 查看。呈现规则见 [design.md](design.md)，依据来源见 [evidence-sources.md](evidence-sources.md)，知识类型见 [knowledge-types.md](knowledge-types.md)。

## Guide 与 Page

Guide 必需字段：`version: 2`、`name`、`title`、`organization: "book"`、`sources`、`knowledge`、`concepts`、`pages`。可选：`evidence_mode`（见 [evidence-sources.md](evidence-sources.md)）、`terminology`、`references`、`mainline`、`map_page`、`models`（操作、输入两种场景的模型脚本，见下文 scene）。

可照抄的样板：`tests/book-guide/fixture.py`（源码仓库里，三页的最小原稿）和 `examples/pep8/`（`build_guide.py` 生成 `guide.json`，六页二十余屏，`record.md` 是对应的环节记录）。先抄样板再改，比从字段表拼起来快。

- 首页（`kind: home`，`id: index`，唯一屏 ID 为 `home`）是开场：`home_intro` 必填，是一段核心说明；`entries` 是数组，只放一个入口 `{title, description, target}`，指向第一页的首屏，渲染成「开始」按钮。不并列各节、不平铺目录。最小写法：

  ```json
  {"id": "index", "kind": "home", "title": "Python 代码风格指南", "subtitle": "开场",
   "home_intro": "代码被读的次数远多于被写的次数……",
   "entries": [{"title": "开始", "description": "从指南的定位读起", "target": {"page": "scope", "screen": "purpose"}}]}
  ```
- 页必需字段：`id`、`kind`、`title`、`subtitle`。`kind` 为 `home` 或 `detail`。其他页用 `parent` 指向有效父页面，整体无环。`parent` 决定页导航里的内容归属；实际访问记录只用于后退与前进，来源路径只用于「返回来源屏」，都不覆盖内容归属。
- 页可写 `next: {bridge, label, target}`：在该页最后一屏底部显示承接句和下一页入口。`bridge` 按原文里下一部分开头的承接意思写，讲前后内容之间的关系；`label` 写下一页的标题。
- 一页对应原文的一个小节（内容少的小节合成一页）。页的故事线 `{subject, screens, approach?}` 的 `subject` 写原文里的小标题意译；屏导航按故事线分组，只有一屏的故事线只列一项（显示 `subject`）。
- `mainline: [{label, start}]`：每个环节一组。`label` 写主题名，`start` 是这一组的第一页，必须在从首页「开始」沿 `next` 走出的主线上。页面顶部的主线进度按它分组；指向某组第一页首屏的普通链接显示为「深入」。一组第一页的上级页自动得到一条「深入」入口条，放在提到这一组的屏上，没有就放最后一屏；上级页里组件已直接链到这一组首屏的不再补。组里其他页挂在组外别的页下时，那一页也自动得到入口条。原稿不必手写入口条。
- `map_page` 指向独立的讲解纵览页：只含一个 `role: "navigation"`、`component: {type: "page-map"}` 的屏，`evidence` 为空。`Page.summary` 是纵览图里对该页内容的简练概括，图由 `pages` 的 `parent` 与首屏目标生成，每页只出现一次，排除纵览自身。纵览图随页增长，新环节只要给页写好 `parent` 和 `summary`，不用改纵览页。
- `mind_map: {page, nodes, links}` 是知识导图，和讲解纵览分开：纵览画页的包含关系，导图画知识。`page` 指向只含一个 `role: "navigation"`、`component: {type: "mind-map"}` 屏的页，`evidence` 为空；顶栏自动出现「知识导图」入口。`nodes: [{id, label, parent?, concept?, kind?, tag?}]` 排成一棵树，只有根没有 `parent`；`label` 是纯文字，术语和主题节点不超过 12 个汉字宽。`kind: "sentence"` 是句子节点：`label` 是一句话（不超过 40 个汉字宽，长了拆成两个），`tag` 标出它是「定义」「例子」「对比」「要点」，只能是叶子；句子取原文的话，可以略去插入语，不改意思，也不加原文没有的说法。每个术语节点下至少挂一个句子节点，通常是它的定义；`concept` 写术语 ID（`concepts` 或 `references` 里的），节点就链到讲清它的那一屏，不写的是不可点的主题节点。`links: [{from, to, label}]` 是跨枝的关系，`label` 用几个字写清关系（「是它的例子」「自动生成」）；画成虚线，悬停节点时亮出，说明列在角落的面板里。节点可以展开、收起：初始在约 28 个节点以内尽量多展开几整层，收起的节点标出藏了几个，里面术语的关系线改连到它身上。校验要求 `concepts` 里每个术语都在导图上，所以每个环节做完都要补导图。
- 首页入口与屏 ID：每个入口必须指向有效的屏。`home` 是保留屏 ID。
- `Page.summary` 在纵览节点里显示在页标题下面，最多两行（约 24 字），超出截断；写成对页内容的一句概括，不重复标题。
- 第一个环节还没有别的页可挂时，第一页挂在 `index` 下，同一环节的其余页挂在第一页或按原文层级互相挂。

### Screen

Screen 为 `{id, role, nav, title, objective, description, component, evidence, implementations, lecture}`：

- `id` 页内唯一，只含小写字母、数字和连字符，字母开头。
- `nav` 是简洁屏名，完整显示在目录里。
- `objective` 写这屏的理解目标（一句话论点），供生成和复核使用，不显示在页面上。标题、正文和组件共同服务这个目标。
- `description` 是一段完整的抽象说明：解释作用、关系或输入、结果、规则与边界，跳过实例也能读懂。动作主语是文档讲的软件或部件，不把能力标签写成模块。
- `component` 只有一个主组件。不同任务拆屏，不把多段解释藏进标签切换。可选 `link: {label, target: {page, screen}}` 提供下钻链接。
- `role` 有特殊含义的只有三个：`definition`（规范屏，概念指向它）、`navigation`（讲解纵览屏）、`architecture`（架构总览）；其他取值不限，按屏的知识类型写（如 `rule`、`process`、`capability`），只供生成和复核时分类。被引用成「能力」的屏不要标 `definition`。
- `evidence`、`implementations`、`lecture` 见后文。

`target` 是链接的保留键：任何带 `target` 键的字典都按链接 `{page, screen, focus?}` 校验，组件里的说明键不要叫 `target`。

## 导航与状态

渲染器生成顶部页导航与内容旁的垂直屏导航，没有其他侧栏。顶部页路径按 `parent` 展示内容归属，用路径标签与轻量连接符，不显示斜杠。根页固定指向 `index.html#home`。同页链接直接切屏并保留页路径。跨页 URL 的 `trail` 参数保留来源页与来源屏，供「返回来源屏」使用。

由链接打开概念屏时，顶部页路径整体换成「返回 来源屏名」按钮；无 `trail` 的深链接使用声明的 `parent` 路径。顶部后退、前进只记录实际 HTML 页面跳转，切屏和刷新不增加历史，后退后新跳转截断前进分支。跨页有方向过渡（先离场再入场，返回方向相反）；减少动态效果时直接导航；Ctrl/Meta 等修饰点击保留原生新页行为。完整规则见 [design.md](design.md)。

## 术语、概念与引用

`terminology: {术语ID: {label, aliases}}` 声明规范名称和不应混用的别名，例如 `"line-length": {"label":"行长","aliases":["每行宽度","行宽"]}`。术语 ID 与 `concepts` / `references` 的 ID 相同，只含小写字母、数字和连字符。生成前检查所有页面文案、组件的全部状态、概念链接别名、计算说明和卡片归纳文本；修改动态组件时同步核对运行时生成的标签、提示与无结果状态。源码、标识符、路径、URL 和外部资料原题保留原文，不参与术语替换。

`concepts: {概念ID: {label, page, screen, category, mentions?}}` 保存文档里的基础术语。`category` 目前只能是 `"foundation"`（基础领域术语）。每个概念指向讲清它的那一屏（规范屏），不集中到一个概念页。

`references: {引用ID: {label, kind, page, screen, mentions?, focus?}}` 是带类型的引用：`kind` 为 `component`（部件，指向其架构）、`capability`（能力，指向讲这项能力的屏）或 `see-also`（参见，横向链到另一条规则或另一处说明）。`focus` 可选，指向目标架构中的部件 ID，校验目标存在。

匹配规则：

- `concepts` 与 `references` 的 label / mentions 共同覆盖正文、动态组件和卡片归纳说明，最长匹配优先、英文词界匹配；同一匹配词只能有一个目标。显式 `[[id]]` 可引用两类目录，也可写 `[[id|显示文字]]`。
- `terminology` 里每个术语都需要有目标。`aliases` 是**禁用词**：页面上出现就报「术语不一致」，要求换成规范名。只把真会被混用、指的是同一个东西的旧称或另译放进去；原文里的普通说法（「请求方」之于「主体」）一放进去，全书的普通句子都会被拦下。`mentions` 是解释同一对象、允许出现并会被链接的表达；相关概念不能互作匹配词。
- 同一段里一个术语只链接第一次出现；规范屏上不链接自己；终端里的文字、源码与原始字段值不自动链接。
- 一个词只在 `concepts` 或 `references` 里登记一次，两边都登记报「术语匹配存在歧义」；两条引用用同一个标签同样报错，新登记前先查已有的。
- 能力引用不能指向 `role: "definition"` 的规范屏。给旧屏加反链时最容易犯：要链到概念屏，不登记引用，直接写 `[[术语id|文字]]`。

概念预览：显示目标屏组件的抽象 summary 或 reference-table；其他组件显示关系缩略图或首状态；定义取正文首条事实。**规范屏只能用预览支持的组件**：reference-table、containment、condition-matrix，或带 `summary` 的 scene 与场景组件（lane-timeline、placement-board、attachment-map、object-graph、message-sequence）（`summary: [{label,text}]` 不在屏上显示，预览取前两条）。process-map、layers 等不支持，选组件时就要考虑。

## 依据

`sources` 是底层出处字典，可以为空 `{}`；每项 `{kind, title, ...}`，`kind` 只取 `external`（外部资料，需要 `url`，只允许 https）、`calculation`（计算定义，需要 `note` 写完整规则）、`card`（平台卡片快照，需要 `card_id`、`snapshot`）。按文档生成时出处一般写在 `source_section` 卡里，不必用 `sources`。`knowledge` 是卡片库；每个内容屏的 `evidence` 是非空数组（讲解纵览的导航屏除外）。

- `knowledge.cards: {完整卡片ID: CardBase}`。卡片外层按类型字典的 `envelope`：默认字典要求 `id`、`type`、`fields`，可选 `name`、`locations`；换成平台字典时按平台的 envelope。ID 为 `类型/编号`。`fields` 严格按类型字典（默认 `templates/cards.json`，可用 `--cards` 替换）里该类型的 fields 填写，不能添加字典未定义的字段。
- `provenance: {卡ID: {origin, sources, snapshot?, file?, sha256?, notes?}}` 保存整理信息，与 CardBase 分离。`origin` 必填（如文档名），`sources` 是 `sources` 字典的键列表，可以为空。
- `edges: {边ID: {from, to, kind, relation, reason, trace}}` 保留原始关系方向；`trace` 取 `forward` 或 `reverse`。`prev/next` 只表示版本演进，不能塞引用边。
- 屏的 `evidence` 项：`{id, quote, roots, edges}`。`quote` 必须是 `description` 里的原句（含概念标记）；`roots` 是该句相关的最高层卡片；`edges` 精确选择支撑该句的所有分支。每条路径都要走到有出处的底层卡（`source` 模式下是 `source_section` 卡，源码类是 `code_function` 卡），不能停在中间归纳卡，不能省略根卡。一句话直接出自原文某处时，`roots` 直接写那张 `source_section` 卡、`edges` 留空即可；要经过概念或规则卡归纳时，才写 `roots: [概念或规则卡]` 并在 `edges` 里列出连到出处的边；多句依据不能重叠选取正文范围。
- `implementations: [{function_ref, summary, supports: [句子ID]}]`：关键实现定位。`function_ref` 必须是 `code_function` 卡，`supports` 必须指向本屏判断，且该函数在这些判断的完整引用图内。文档只讲概念、不涉及代码的屏可以没有 implementations。
- 代码证据 `{function_ref, quote, path, span}` 引用实际函数卡，摘录与行号会按 `--source-root` 下的源码快照核对（卡的 `provenance.file` 相对该目录，另有 `sha256`）。

校验能查结构，查不出结论对不对、来源真不真。构建脚本可以用 `facts: [{quote, basis, implementations}]` 这类中间结构生成 `evidence` 与 `implementations`，渲染器只消费生成后的字段，不依赖构建脚本的键名。

「依据」面板先按判断定位关键实现或出处，再进入完整知识链；见 [design.md](design.md)。

## 组件选型与参数

按要表达的关系选组件，只有真实过程才表达顺序；选型表见 [step-5-claims-and-components.md](step-5-claims-and-components.md)。所有 `states` / `steps` 项都含 `label`、`title`；不接受 `text` 解释段落。containment 允许只有一个完整树，不显示多余切换器；其余状态组件至少两个有效状态。状态必须改变可见的关系或数值，不能仅替换两组文字；并列关系尽量同时呈现，不为交互数量虚构状态。

| 关系 / type | 主要参数 | 操作与反馈 |
| --- | --- | --- |
| 静态说明与对照 / reference-table | rows: [{label,text}] | 同时展示几项并列事实，无切换器 |
| 包含 / containment | states（含递归 tree） | 切换状态、展开或折叠嵌套容器 |
| 条件 / condition-matrix | states、layout?、verdicts? | 网格（行是检查项、列是状态）或切换（每次一个状态） |
| 分层对照 / layers | stacks、rows?、relation、legend? | 一到三列分层逐行对齐，表达类比（≈）或前后变化（→） |
| 静态处理与分支 / process-map | height、nodes、edges、areas? | 主路径、失败分支、重试、职责边界；不要求操作 |
| 逻辑结构 / architecture-map | boundary、nodes、relations | 点选部件高亮直接关联，独立展开内部结构 |
| 页面层级 / page-map | 从 Page 元数据派生 | 从左到右一页一项，点击摘要跳转，可缩放 |
| 特性地图 / feature-map | subject、features、responsibilities | 能力目录：特性包着实现它的职责，点职责各处一起亮 |
| 执行资格 / lease-handoff | instances、resource、grantLabel?、workLabel?、workStates?、workStatus? | 交接一个排他资格，两个实例状态同步变化 |
| 场景 / scene | machine、argues、svg，以及机制字段 | 为这一屏单独画场景，八种机制之一驱动 |
| 命令终端 / terminal | machine、argues、svg，runs 或 tokens、details | 终端与场景图联动：执行回放、命令拆解 |
| 注释清单 / manifest | lines、notes、sections?、caption? | 左边清单原文，右边贴着行的旁注 |
| 代码对照 / code-compare | parts、listings、pair?、initial?、caption?、hint? | 同一件事的几种写法左右对照，选一个部分两栏一起亮 |
| 对象关系图 / object-graph | objects、relations，steps / notes / 关系 note | 对象卡片带字段，关系有名字，步进、涟漪、检视 |
| 分组摆放板 / placement-board | states、groups、steps、loop?、codes?、names?、notes?、budget? | 成员放在分组里，每步一份完整摆放，可带调和回路条 |
| 泳道时间线 / lane-timeline | domain、lanes、segments、steps、links?、unit?、ticks? | 几条泳道共用时间轴，游标步进 |
| 挂接图 / attachment-map | boundary、modes、members、resources、states、layout? | 边界里的成员接上资源，切换看挂接变化 |
| 消息时序图 / message-sequence | actors、steps（msgs、notes?）、layout?、pos? | 参与者按先后互传消息，每步更新状态说明 |

组件参数细节：

- **containment**：状态另含递归 `tree: {label, children: [...]}`，空 `children` 为叶子；节点可折叠，颜色表示包含层级。最多三层（外框、内框、叶子），更深时校验报错，拆成两屏或换组件。宜两层；叶子用短名（十字以内），例子和细节放标题和正文。一行放不下时框会折到下一行，屏容易高出一屏。
- **condition-matrix**：状态另含 `subject` 和 `checks: [{label, passed, detail}]`，`passed` 为 `true`、`false` 或 `null`（待检查）。判定词默认「✓ 通过 / × 未通过 / 待检查」；规则类矩阵（该不该、适不适用）写 `verdicts: {yes, no, unknown}` 换词，如 `{"yes":"推荐","no":"不推荐","unknown":"原文未说"}`。`title` 是 tabs 切换时显示的状态标题（一句话），`subject` 是检查对象：所有状态的 `subject` 相同时作表格标题，不同时在 grid 列头的 `label` 下补一行。`layout` 取 `grid`（一张表看全，格子保留色调与说明，最多五个状态）或 `tabs`（切换，每次一个状态）。不写时：各状态检查项名字完全相同、状态不超过四个、检查项不超过六行用 `grid`，否则用 `tabs`。候选逐个过条件、或要用讲稿按状态逐个讲的屏，写 `layout: 'tabs'`。格子的详情只写一短句；矩阵里的判定说明也算论断，原文没讲的事实不要为填格子补上。
- **layers**：`stacks` 每项 `{title, layers}`，各列 `layers` 等长且至少两层，每层为 `{label, text?, tone?, badge?, items?}` 或 `null`（画成「没有这一层」）；`tone` 取 `plain`、`core`、`new`、`muted`；`badge` 只给 `core` 或 `new` 层；`items` 为文字或 `{label, tone}`（`tone` 取 `plain`、`out`、`in`，`out` 表示职责移出，`in` 表示职责移入）；`relation` 为 `change` 时只对照两列；`rows` 是各行说明。 条目用了 `out`、`in` 色调时，图例文字由 `legend: {out, in}` 给出，缺省为「移出的职责」「新承担的职责」；按文档自己的说法改写。
- **process-map**：宽 1000、高 `height` 的坐标；`nodes` 为 `{id, label, detail?, field?, kind?, x, y, width, height}`，`kind` 为 `work`/`gate`/`wait`/`external`/`result`/`unconfirmed`（处理、条件、等待、外部处理、成功结果、未确认结果）；`edges` 为 `{from, to, path, label?, x?, y?, kind?}`，目标端有箭头，`kind` 为 `normal`/`failure`/`retry`，有 `label` 时须给位置。
- **architecture-map**：`nodes` 为 `[{id, label, detail, items?, target?, external?, x, y, width, height}]`，坐标宽 1000、高 `height`；`boundary_box` 指定边界区域；`relations` 为 `[{from, to, label, path, x, y, kind}]`。`path` 必须从 `from` 一侧走向 `to` 一侧，目标端显示箭头，端点与卡片边框留约 6 个坐标单位；`x/y` 是标签基线中心，必须避开部件和边界标题。边界内的部件 `y` 至少比 `boundary_box.y` 大 44，给边界标题留位置，否则校验报错。只有一张结构图、不往下展开的文档，可以单屏使用：所有部件都不写 `target`，也不另做展开页；部件多时配讲稿按顺序讲。`kind` 为 `event`/`read`/`write`/`call`/`lifecycle`（事件来源到接收方、读取者到被读取者、写入者到目标、调用者到被调用者、管理者到受控部件）；读取不是数据返回方向。包含关系只用边界；`items` 列内部组成；`target` 指向下一层结构，点击部件名称或空白处高亮直接关联，再次点击取消，独立的「展开部件」入口不触发选择。卡片为标题、说明、组成与入口留足空间，不缩小字号挤入固定框。
  - 总览页声明 `architecture_overview: "parts"`，只含这个总览屏，只讲边界、顶层部件与协作；展开页声明 `architecture_parent: {page, screen, part}`，`parent` 同时指向总览页。校验会核对总览部件的 `target` 与展开页互相对应。
  - 部件名称使用有代码或文本边界支撑的名词或名词短语；行为说明同时交代产出的接收方、使用方式与作用；业务实体具体命名，不用未定义的「对象」代替不同输入；裁剪图示时说明范围。
  - 只有展开页里的内部部件可声明 `capabilities: [{label, target: {page, screen}}]`，引用固定显示在部件旁，点选只高亮结构关系，不替换或隐藏链接；总览、外部对象和顶层不得声明。目标必须是讲这项能力的屏，不是架构。
- **lease-handoff**：`instances` 必须两个，当前持有者唯一；`grantLabel` 是资格名称，缺省为「执行资格」；`workLabel`、`workStates`（持有、未持有两种说法）、`workStatus` 描述持有资格后做什么，缺省为「独占工作」「正在执行 / 未执行」「执行工作」。用这些字段改成文档自己的用词。
- **feature-map**：`features: [{id, label, detail, target}]` 四到十项，前一半在上排、后一半在下排；`responsibilities: [{id, label, by, detail, features}]`，`by` 写执行者，`features` 列出它挂在哪几项特性下；每项特性包一到四项职责，同一职责出现几次就各处一起亮。条目里不用 `capabilities` 键（保留给架构部件旁的关联能力）。自带引导，讲稿目标为 `subject`、`feature:<id>`、`responsibility:<id>`。
- **manifest**：`lines: [{text, section?}]` 是清单原文，缩进写在 `text` 里，省略的行写 `...`；`sections: [{id, label}]` 可选，按顺序取四种色带；`notes: [{id, label, text, from, to}]` 一到十条，`from`、`to` 是行号（从 0 数，含两端），按 `from` 升序且互不重叠；同一旁注只标相连的几行，标在不相连的两行会把中间的旁注包进去，校验报重叠；`caption` 以等宽小字写在清单上方（可以是取得它的命令，也可以是「示意，删减」这类说明；manifest 没有 `note`）；`initial` 指定默认选中的旁注。清单删减到大致一屏（约 20 行）。清单原文是原始证据，不做术语替换，旁注与说明仍按规范术语写。自带引导，不配讲稿。
- **code-compare**：`parts: [{id, label, text}]` 一到八个，是几种写法共有的部分；`listings: [{id, label, lines: [{text, part?}]}]` 两到四种写法，每种一到四十行，缩进写在 `text` 里，`part` 指向它属于的部分，不属于任何部分的行不写；每个部分至少在两种写法里出现；`pair` 是默认放在左右两栏的两种写法（默认前两种）；`initial` 是默认选中的部分；`caption` 以等宽小字写在上方；`hint` 是没选部分时按钮下面那一行字。写法原文不做术语替换，`label` 和部分的说明照常检查。自带引导，不配讲稿。
- **page-map** 见上文。

### scene

每屏单独画的交互场景。字段：

- `machine`：`step`、`select`、`inspect`、`dial`、`ripple`、`bet`、`operate`、`input` 八选一（机制来历见 [design.md](design.md)，前六种参照 `assets/interaction-patterns.html`）。
- `argues`：一句话写明这屏让读者感受到的机制，只用于生成和审查，不显示。
- `svg`：内联 SVG，坐标用 viewBox，只允许基本图形和文字元素。颜色只能用样式类（`sc-box`、`sc-core`、`sc-ext`、`sc-ok`、`sc-warn`、`sc-bad`、`sc-muted`、`sc-line`、`sc-flow`、`sc-text`、`sc-sub`、`sc-tag`、`sc-dot`、`sc-hot`、`sc-hot-line`、`sc-zone`），不写 `fill`、`stroke`。数据图用 `sc-bar`（中性条）、`sc-bar-bad`（越线的条）、`sc-bar-hot`（正在讲的一根）、`sc-axis`（坐标轴）、`sc-grid`（网格线）。颜色只按 [design.md](design.md)「配色语义」取：强调只给此刻要看的一处，警示只给失效与越线。箭头用 `marker-end="url(#sc-arrow)"`，强调用 `url(#sc-arrow-hot)`，双向关系可再加 `marker-start`。`sc-ext` 是虚线的扩展点样式，读起来像淡出，不当强调用；要突出一个框用 `sc-ok`、`sc-warn` 或 `sc-hot`。
  SVG 会把文字里的连续空格折成一个：画代码缩进不能靠空格，每行单独一个 `<text>`，用 `x` 坐标表示缩进。等宽字（`sc-mono`）一个字符约 0.6 倍字号宽，14px 约 8.4px、12px 约 7.2px，用来算缩进和指示线的位置；指示线与文字至少留 4px，`check_pages.js` 量不到 SVG 里的压线，要看截图。
- `note`：可选，场景下方一行说明，用来标注「示意」。
- 元素靠 data 属性跟随状态：
  - `step`：`steps: [{label,text,ask?}]`。`data-s="i"` 的元素从第 i 步起出现，`data-only="i j"` 只在列出的步骤出现；步号从 0 数，按 1 数会报「步进元素指向不存在的步骤」；「到某步为止」用 `data-only` 列出出现的各步。有 `ask` 的步骤先只显示问题，点「揭晓」后才出现这一步的元素和说明。
  - `select`：`states: [{key,label,text}]`。`data-k` 等于当前 key 的元素才显示（可写多个键，空格分开）；不带 `data-k` 的是不变的骨架。
  - `inspect`：`details: {id: {title,text}}`。点 `data-x` 元素显示对应说明。
  - `dial`：`dial: {label,min,max,step,value,unit}` 与 `bands: [{upto,key?,tone?,mark?,text}]`。`tone` 取 `ok`、`warn`、`bad`、`neutral`，给滑轨分段着色；刻度默认标 `upto`，门槛按「少于 N」表述时用 `mark` 标 N。取值逐个都要换说法时（每个值一段），给不需要刻度的分段写 `tick: false`，只留几个整数刻度，免得刻度挤成一排。`data-min`/`data-max` 控制元素在哪个取值范围出现；`text` 里可写 `{v}`、`{v*N}`、`{v/N}`。参数跨几个数量级时写离散取值 `dial: {label, values: [...], labels?: [...], value}`（二到十二个递增的数，`labels` 是显示用的写法，如「3000 万」），滑块等距地走过这几个值，不写 `min`、`max`、`step`；`bands` 的 `upto` 仍按真实的值写，每个值一段时给不要刻度的写 `tick: false`。几种做法共用这个参数时，在 SVG 里并排画几栏，每栏的数字用 `data-min`、`data-max` 等于同一个值的元素逐个写出。
  - `ripple`：`notes: {id: text}`。点 `data-id` 节点后，沿 `data-from`/`data-to` 的边逐层点亮下游。
  - `bet`：`question`、`options`、`truth`（正确选项下标）、`reveal`。选一次即锁定并揭晓，`data-k="reveal"` 的元素揭晓后才出现。整份原稿最多一个，揭晓的数字必须有出处。
  - `operate`（操作）：`model` 是 `models` 里的名字；`actions: [{key, label, takes?}]` 一到六个，`takes: true` 的动作要选一个参数，参数从 `args: {label, options}`（二到十个）里点；不带参数的动作是单独的按钮。`plays: [{label, text, steps}]` 一到六段剧本，`steps` 是 `[动作]` 或 `[动作, 参数]` 的列表，参数可以不在 `options` 里（例如读一个不存在的键）；剧本从空状态跑，最后一步的过程记录留在图下面，`text` 显示在侧栏。`counters: [{key, label}]` 最多四个，值来自模型。`options` 原样传给模型的 `init`。
  - `input`（输入）：`model`；`input: {label, value, pattern?, max?}`，`pattern` 是单个字符允许的范围（如 `[a-z]`），不符合的字符直接去掉；`choice: {label, value, options: [{key, label}]}` 可选，二到六个选项；`presets` 二到八个预设输入；`counters`、`options` 同上。每次输入或换选项，运行时都从 `init` 重新开始，再调一次 `act(state, 'input', {text, choice})`。
  - 操作、输入的 `svg` 只写一个带 `viewBox` 的空框（宽度固定，高度可由模型给）；`note` 照常标示意。
- **模型脚本**：原稿顶层 `models: {名字: 相对原稿目录的 .js 路径}`，渲染时复制成 `models/<名字>.js`，只在用到它的页加载。脚本这样登记（样板见 `templates/scene-model.js`）：

  ```js
  self.BookGuideModels = self.BookGuideModels || {};
  BookGuideModels['名字'] = {
    init(options) { return state; },                     // 空状态
    act(state, action, arg) { return {lines, later}; },  // 改 state；lines 是 [[语气, 文字], ...]
    view(state) { return {svg, height, counters}; },     // svg 是 <g> 里的内容；height 可选
    pick(state, id) { return {title, text, table}; },    // 可选：点 data-x 元素时的说明
  };
  ```

  语气取 `head`（这一步的标题）、`ok`（发生了）、`miss`（没发生、跳过）、`bad`（失效、白做、丢失）。`later(state)` 可选，返回第二段 `lines`：运行时隔 1.4 秒（减少动效时立即）再调它，用来分两段演示合并、恢复这类要花时间的动作；剧本中间的步骤立即执行。`table` 是 `{head, rows, mark}`，`mark` 是要标亮的 `[行, 列]`。模型画的元素只能用基本图形和场景样式类，`data-x` 的元素可点。脚本不能用 `document`、`innerHTML`、`localStorage`、`fetch`、`eval`、`import`：校验会拦。
- 运行时统一提供：元素淡入，`sc-hot-line` 沿方向画出，`sc-flow` 虚线流动；步进有进度条（可跳回已看过的步骤）和方向键；滑块有分段滑轨、刻度和加减按钮；先猜后看可以重新作答；操作、输入有按钮、剧本、计数和过程记录；减少动态效果时直接切换。
- scene 自带引导，不配讲稿（讲稿语义目标只有 `component`）。作规范屏时另给 `summary`。
- 画框的坐标改了，就重看那屏截图：框里的副标题比框宽、条块画到相邻框上，程序量不出。

### terminal（命令终端）

讲命令：左边终端，右边按真实机制画的场景图，两边联动。`argues`、`svg`、`note` 同 scene；场景图里用 `data-p="部件 …"` 标出可联动的部件，漏了校验报「场景图里没有可联动的部件 data-p」。

- 执行回放 `machine: step`：`runs: [{label?, lines: [{input?, text, source, parts, note}]}]`。`input` 行前加提示符；`source` 写产生这行输出的部件；`parts` 列出点亮的 `data-p`；`note` 是图下的一句说明，**每一行**都要写，只给要点行写会报「每行输出需要 text、source 与 note」。第二次起的执行要给按钮文字 `label`（「再执行一次」）。行号按所有执行连续编号：`data-s`、`data-until`、`data-only` 控制元素从第几行出现、到第几行为止、只在哪几行出现；`data-until` 只有执行回放支持。输出不清屏，累积在终端里。
- 命令拆解 `machine: inspect`：`tokens: [{text, key?}]` 按顺序拼出命令，有 `key` 的段可点；`details: {key: {title, text, without?}}`，`without` 写不写这一段时的默认行为。点一段时，`data-p` 含这个 key 的元素点亮，其余变淡；`data-k` 的元素只在选中这一段时出现；每段可点的命令都要在图里标出结果。
- 终端输出标「示意」。只查状态、背后没有分工的命令不用终端，放进对照表。自带引导，不配讲稿。命令与输出是原始证据，不做术语替换。

### 场景组件

只写数据，渲染器算布局、画成场景，交互沿用 scene 的机制。共同约定：

- `argues` 同 scene；`note` 可选，写「示意」；作规范屏时另给 `summary`。
- 状态色调只用 `ok`（完成）、`wait`（等待）、`bad`（失败）、`act`（进行中）、`idle`（空闲，不着色）。
- 不写坐标；超过数量上限时校验报错，拆屏。自带引导，不配讲稿。
- 步进的步骤写 `{label,text,ask?}`；切换的状态写 `{key,label,text}`。

**lane-timeline**：`domain: [起, 止]` 时间范围；`unit` 写在刻度左边（如「秒（示意）」）；`ticks: [{at,label}]` 可选，默认取约十个整数刻度。`lanes: [{id,label,sub?}]` 两到六条。`segments: [{id,lane,from,to,state,label}]`，同一泳道的段不能重叠、可以留空。`links: [{from,to}]` 连两个段，表示因果。`steps` 每步另有 `at`（递增），游标推到这个时刻；`from` 小于这一步 `at` 的段才显示（正好在游标处开始的段到下一步才出现，所以一步要讲的事件，`at` 取得比它的开始稍晚），跨过游标的段只画到游标；连线在目标段出现的那一步描画；`cursor` 可改游标上的字。名称放不下时截断并悬停显示全文，短段的名称要写短，或把时间范围取窄。

**placement-board**：`groups: [{id,label,sub?}]` 一到四个；`states: {key: {label,tone,dashed?}}` 是成员状态，`dashed` 画虚线框（如终止中）。`steps` 每步另有 `members: [{id,label,group,state,note?}]`，是这一步的完整摆放，按列出的顺序排；`groups: {id: {tone?,note?}}` 给分组着色。`loop: {want?,have?}` 打开回路条并给两个数的名字（默认「期望」「实际」），之后每步要有 `loop: {want,have,phase,action?}`，`phase` 取 `observe`、`compare`、`act`、`done`。
  - **简码**：成员多、状态相近时，板级写 `codes: {字符: 状态键}` 与 `names: {分组id: [名字]}`，步骤写 `place`：按分组顺序用 `|` 隔开的字符串（`'RRT|N'`），或 `{分组id: 字符串}`；每个字符是一个成员，`-` 是空位。成员 id 是分组 id 加位置序号，同一位置跨步稳定。`place` 与 `members` 不能同写。步骤可写 `names`、`notes` 临时覆盖。
  - **回路条的 `have`**：可省略；省略时动作步取上一步还在的成员数（这一轮开始时观察到的数），其余步取本步还在的成员数；状态上写 `live: false` 的成员不计入；要写动作后的数时显式覆盖并在标签里说清。
  - **budget**：`budget: {replicas, surge?, unavailable?}` 打开逐步校验：合计（`live` 不为 false 的成员数）不得超过 `replicas + surge`；可用数（状态标 `available: true` 的成员数）不得低于 `replicas − unavailable`；含 `fault: true` 状态的步骤不查可用下限。
  - **预设**：状态名、简码字符、分组名这类领域词不进组件，放在构建脚本的共用模块里，展开后得到上面这些通用字段。

**attachment-map**：`boundary` 是边界名，`members: [{id,label,sub?}]` 一到四个画在上排，`resources: [{id,label,sub?,outside?}]` 一到五项画在下排，`outside: true` 的画在边界外右侧（`outsideLabel` 是那一侧的名字）。`modes: {key: {label,tone,dashed?}}` 是挂接方式。`states` 每个场景另有 `attach: [{m,r,mode,at?}]`（`at` 写位置，显示在线上）、`show: [id]`、`faded: [id]`、`badges: {id: 文字}`；每个场景都要改变图。有先后、要先问后揭晓时写 `machine: 'step'`，把 `states` 换成 `steps`。`layout: 'matrix'`：行是成员、列是资源（各最多六个），格子写方式和位置。

**object-graph**：`objects: [{id,kind,name,col,fields:[{key,value}],tone?}]` 两到七个，`col` 取 0–3，每列最多四个，每个最多四个字段，画布宽 660。`relations: [{id,type,from,to,label?}]`，`type` 取 `select`、`owner`（从被拥有者指向属主）、`ref`、`bind`、`create`；`label` 改线上的名字。`machine` 默认 `step`：
  - step：`steps` 每步另有 `add`、`remove`（对象或关系 id）、`set: {"对象id.字段": 新值}`（按第一个点分开，字段名本身带点也行）、`tone: {对象id: 色调}`。`add` 的对象和关系从那一步才出现；`set` 的那一步显示「旧值 → 新值」，之后只显示新值；`tone` 保持到再改。
  - ripple：`notes: {对象id: 说明}`；点一个对象，沿属主关系从属主到被拥有者逐层点亮（其他类型的关系标 `ripple: true` 才传播）。
  - inspect：关系写 `note`（和可选 `field`），点线上的名字看它由哪个字段表达。
  - 名字不能为空，名字与关系标签要短；同一对对象之间最多两条连线，三条以上标签叠成一团，合并成一条。

**message-sequence**：`actors: [{id,label,sub?}]`，经典时序 3–7 个、沿通路 3–8 个。`steps` 两到八步，每步 `{label,text,ask?,msgs,notes?}`：`msgs: [{from,to,label,kind?}]` 至少一条，发出方与接收方不同，`kind` 取 `call`（默认，实线）或 `notify`（虚线）；`notes: {参与者id: 文字}` 是这一步之后的状态说明，只写有变化的，没写的沿用最近一次（从未写过显示「—」）；`ask` 先猜，揭晓前这一步的消息与状态变化都不显示。不写坐标、`payload`、`src`。
  - 经典时序（默认）：参与者成列，消息自上而下一行一条，所有步合计至多 16 条；窄列里状态说明至多三行，写短；消息超过 10–12 条先想想能否拆屏。
  - 沿通路（`layout: 'path'`）：`pos: {参与者id: [列, 行]}` 列、行各 0–2，每个参与者一格，不给则自动排；消息合计至多 14 条；通路穿过别的参与者时校验报错，用 `pos` 调开；线上标签至多两行、约十四个汉字。
  - 适合「几个参与者按顺序传消息」是论点的屏；一对多的扇出、只讲结构与包含的屏不用它。

### 按需实例

任一合适的主组件可声明 `example: {title, context}`，默认视图在 `abstract: {type, ...}` 与 `summary: [{label, text}]` 中二选一。`abstract` 目前支持 process-map 静态图；`summary` 只用于合适的规则或职责对照，不是实例的必备格式，不要把正文拆行重复。默认图必须覆盖当前认知目标的关键关系与边界；实例展开后呈现独立情境和原组件，收起恢复抽象图。`context` 补齐初始对象、输入、条件和适用范围；主正文始终保留完整抽象说明。实例必须能独立进入和跳过，展开状态与内部操作状态可跨页恢复。没有 `example` 时直接渲染原组件。

## 讲稿与组件联动

内容多、需要按顺序对照着看的屏才声明 `lecture: {steps: [...]}`：通常正文有三个以上判断、组件有多个要依次对照的部位（架构图、多步流程图）。表格、两态对照、短正文的屏不配讲稿；自带步进、切换、滑块的场景、终端、清单、各场景组件自带引导，也不配讲稿。首页和页面纵览保持直接导航。讲稿遵守本屏 `objective`、事实、实例情境和边界，不另造知识范围；抽象说明仍须独立完整。

每步字段：

- `text`：一个完整语义分句或短段，术语继续自动链接；讲解时替代原正文显示，结束恢复。
- `claims`：非空的本屏 evidence ID 数组，指出支撑当前讲述的判断；全部步骤须覆盖本屏正文判断与边界。
- `focus`：非空语义目标数组，同一步可同时突出部件和连线。架构用 `part:core`、`edge:core:framework`；流程图用 `node:select`、`edge:select:deliver`；包含图用 `tree:标签`；对照表用 `row:0`；条件矩阵 tabs 用 `check:i`，grid 另有 `case:j`、`check:i:j`；具体词表见 `assets/lecture-adapters.js` 与 `render.py` 的 lecture_targets。
- `view`：默认 `abstract`；有可选实例时可用 `example`。
- `state`：动态组件每一步声明完整状态，便于回退、重播时确定性恢复，静态步骤不声明。例：执行资格用 `{holder: 0|1}`，条件矩阵、包含图的状态用 `{index}`。

播放器在浏览器会话内每屏首次进入时自动开始；已结束或主动退出的屏返回时不强制重播。上一步、下一步、结束、重新讲解与方向键可用，Escape 结束；实例步骤提供跳过实例；讲解不增加页历史。增加组件时同步语义目标和状态接口，不通过查询页面其他区域制造高亮。

## 校验范围

`render.py --check` 覆盖：ID、组件与跳转目标、概念归属、架构展开、页面层级、术语、`objective`、单段正文、实例情境、实现定位与支撑判断、组件数据、卡片与类型字段、源码摘录和行号、正文原句映射、引用图无环、最高层根卡完整、链路到达底层卡、讲稿的依据 ID 与语义目标。`evidence_mode: "platform"` 时另拦「书中」「本书」等露出来源的说法。内容是否正确、模板的内容要求仍由 agent 复核。
