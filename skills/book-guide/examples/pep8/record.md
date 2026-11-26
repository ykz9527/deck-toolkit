# 环节 1：PEP 8 的代码布局

- 原文范围：Introduction、A Foolish Consistency…、Code Lay-out 整节（Indentation 到 Module Level Dunder Names），`pep-0008.rst` 第 12–470 行；紧随其后的 String Quotes 是与 Code Lay-out 并列的一级标题，不在范围内
- 依据模式：`source`
- 进度：第 0–7 步做完；网页已生成到 `<输出目录>`（6 页 21 屏 + 首页 + 纵览页）；两个确认点自动通过，产出原样留在下面
- 原稿：`examples/pep8/guide.json`，由 `build_guide.py` 生成
- 源码快照：无（文档不涉及要核对的代码）

## 第 0 步：主线

文字是 rst，没有页码偏移问题，用行号定位。

| 节 | 承接什么 | 引出什么 | 页 |
| --- | --- | --- | --- |
| Introduction | 文档开头：说明这份指南管标准库代码，并让位于项目自己的规范 | 约定为什么要有、何时可不照办 | scope |
| A Foolish Consistency… | 上一节说项目规范优先；这一节说明一致性分层与可忽略的理由 | 带着「约定服务可读性」的前提进入具体布局 | scope |
| Code Lay-out / Indentation | 总则之后先定最基本的布局：缩进与续行 | 缩进之后要定一行多长 | indentation |
| Tabs or Spaces? | 缩进宽度之后讲缩进用什么字符 | 回到版面：行 | indentation |
| Maximum Line Length | 缩进讲完，约束一行的长度 | 超长怎样折行，运算符断在哪边 | line-length |
| Should a Line Break Before or After a Binary Operator? | 折行时碰到二元运算符的位置问题 | 行与行之间的空行 | line-length |
| Blank Lines | 行内之后讲行间空白 | 整个文件的编码 | blank-encoding |
| Source File Encoding | 文件级约定 | 文件顶部的导入 | blank-encoding |
| Imports | 文件顶部有固定秩序 | 夹在 docstring 与导入之间的 dunder | imports |
| Module Level Dunder Names | 接 Imports 的位置规则 | 下一部分 String Quotes（本环节不做） | imports |

通往下一环节的承接：文档在 Dunder 一节末尾直接转入 String Quotes，没有小结，也没有承接段；下一环节未生成，入口叫「回到开头」。

## 第 1 步：知识点

原文是规范类文档，知识点多为规则与它的理由。

| # | 知识点 | 原文里的例子与数字 | 节 | 页 |
| --- | --- | --- | --- | --- |
| K1 | 指南为标准库代码立编码约定，C 代码另有 PEP 7 | PEP 7 | Introduction | scope |
| K2 | 与 PEP 257 同出一源，改编自早期随笔与另一份指南 | PEP 257 | Introduction | scope |
| K3 | 约定随时间演变，旧惯例被语言变化淘汰 | | Introduction | scope |
| K4 | 项目自有规范冲突时以项目规范为准 | | Introduction | scope |
| K5 | 代码被读的次数远多于写；约定为可读性与一致 | PEP 20 的 Readability counts（不单列） | Foolish Consistency | scope |
| K6 | 一致性三层：指南、项目、模块或函数，越近越重要 | | Foolish Consistency | scope |
| K7 | 建议不适用时凭判断；不为遵守而破坏向后兼容 | | Foolish Consistency | scope |
| K8 | 四类可忽略的理由：更难读、与周围一致、旧代码、兼容旧版本 | 四项列表 | Foolish Consistency | scope |
| K9 | 每级缩进 4 个空格 | 4 | Indentation | indentation |
| K10 | 续行两种对齐：垂直对齐或悬挂缩进 | | Indentation | indentation |
| K11 | 悬挂缩进：首行不放参数，续行多缩进以区分 | 正反示例 | Indentation | indentation |
| K12 | 续行的 4 空格规则可选 | 2 空格示例 | Indentation | indentation |
| K13 | 多行 if 的视觉冲突，指南不表态，三种可接受做法 | if + 空格 + 括号 = 4 | Indentation | indentation |
| K14 | 闭括号两种放法 | my_list 示例 | Indentation | indentation |
| K15 | 缩进首选空格；制表符只为一致；Python 禁止混用 | | Tabs or Spaces? | indentation |
| K16 | 行长 79，docstring 与注释 72 | 79、72 | Maximum Line Length | line-length |
| K17 | 限制宽度的理由：并排打开、评审两栏、80 列窗口、默认折行破坏结构、有的网页工具不折行 | 80 列 | Maximum Line Length | line-length |
| K18 | 团队一致同意可放宽到 99，注释与 docstring 仍 72；标准库仍 79/72 | 99 | Maximum Line Length | line-length |
| K19 | 折行首选括号隐式续行，优先于反斜杠 | | Maximum Line Length | line-length |
| K20 | 反斜杠仍可能合适：3.10 之前的多个 with、assert | Python 3.10 | Maximum Line Length | line-length |
| K21 | 传统在二元运算符后断行有碍可读（运算符散列、离操作数远） | income 示例 | Binary Operator | line-length |
| K22 | 数学排版在运算符前断行；新代码建议前断行，局部一致即可 | Knuth 引文 | Binary Operator | line-length |
| K23 | 顶层定义前后两空行，方法前后一空行 | 2、1 | Blank Lines | blank-encoding |
| K24 | 额外空行节制：成组函数、成串单行实现可省略、函数内分段 | | Blank Lines | blank-encoding |
| K25 | 换页符 ^L：当作空白，可作分页符，部分工具不识别 | | Blank Lines | blank-encoding |
| K26 | UTF-8、不写编码声明；非 UTF-8 只用于测试 | | Source File Encoding | blank-encoding |
| K27 | 非 ASCII 节制（地名、人名）；数据中避免花哨字符与字节序标记 | | Source File Encoding | blank-encoding |
| K28 | 标准库标识符只用 ASCII 并尽量用英文；全球开源项目鼓励类似规矩 | MUST / SHOULD | Source File Encoding | blank-encoding |
| K29 | 通常一行一个导入；from 导入多个名字可以 | os/sys，Popen/PIPE | Imports | imports |
| K30 | 导入在顶部（docstring 后、全局变量前），分三组、组间空行 | 三组 | Imports | imports |
| K31 | 推荐绝对导入；显式相对导入可接受；标准库一律绝对 | mypkg.sibling | Imports | imports |
| K32 | 导入类通常直接写类名；冲突时导入模块再限定 | myclass | Imports | imports |
| K33 | 避免通配符导入；唯一站得住的是重新发布内部接口，规则仍适用 | 加速模块 | Imports | imports |
| K34 | dunder 在 docstring 之后、除 future 外的导入之前；因 future 必须最先 | `__all__` 等 | Dunder | imports |

**与实际行为不同、代码比原文多出的**：无，本环节不涉及代码核对。原文前后不一处：未发现。

## 第 2 步：知识类型、理解目标和检验问题

### 知识类型

| 知识类型 | 知识点 |
| --- | --- |
| 定义 | K1–K4（适用范围）、K9–K10、K16（行长）、K33（通配符导入） |
| 规则 | K7、K11–K15、K19、K20、K23–K25、K26–K32、K34 |
| 约束 | K6（一致性层级对改动的约束）、K18 |
| 取舍 | K8、K13、K21–K22（演变式取舍） |
| 分类 | K17（理由并列） |

### 理解目标

1. 知道 PEP 8 管什么，并知道它让位于项目规范，且可以在不适用时不照办。
2. 能写出合乎要求的缩进与续行，包括悬挂缩进和闭括号位置。
3. 记住行长上限及放宽的条件，知道折行首选括号、运算符前断行。
4. 记住空行、编码与标识符的规矩。
5. 能写出模块开头：docstring、future、dunder、三组导入的先后。

### 检验问题

1. 一致性的三层按重要性怎样排？
2. 悬挂缩进有哪两条要求？
3. 团队想把行长放宽到 99，注释怎么办？
4. 在运算符前还是后断行？为什么？
5. `__all__` 应该写在 `from __future__` 之前还是之后？

## 第 3 步：定依据来源

`source` 模式：

| 知识点 | 依据类型 | 来源定位 |
| --- | --- | --- |
| K1–K8 | 原文章节 | Introduction、A Foolish Consistency… 各段（`source_section/intro-*`、`cons-*`） |
| K9–K15 | 原文章节 | Indentation、Tabs or Spaces?（`indent-*`、`tabs`） |
| K16、K17 | 规则 + 原文章节 | Maximum Line Length 前几段（`rule/line-limits`、`len-limit`、`len-why`） |
| K18 | 原文章节 | `len-team` |
| K19、K20 | 规则 + 原文章节 | `rule/continuation` → `len-wrap` |
| K21、K22 | 原文章节 + 规则 | `binop`、`rule/break-before` |
| K23–K28 | 原文章节 | `blank-lines`、`encoding` |
| K29–K33 | 原文章节 | Imports 五条（`imp-*`） |
| K34 | 规则 + 原文章节 | `rule/dunder-order` → `dunder` |

无代码函数依据；整个环节没有 `implementations`。

## 第 4 步：页与屏

| 页（原文的小节） | 故事线 | 屏 | 先后 / 并列 |
| --- | --- | --- | --- |
| scope（Introduction、A Foolish Consistency…） | 这份指南管什么 | purpose | 先 |
| | 一致性比条文重要 | consistency-levels、when-to-deviate | 先后 |
| indentation（Indentation、Tabs or Spaces?） | 缩进与续行 | four-spaces、hanging-rules、if-continuation、closing-bracket | 先后（前一屏的术语后一屏定义） |
| | 制表符还是空格 | tabs-or-spaces | |
| line-length（Maximum Line Length、Binary Operator） | 行长上限 | limit-reasons、limit-dial、wrap-how | 先后 |
| | 在二元运算符前还是后断行 | binary-operator | |
| blank-encoding（Blank Lines、Source File Encoding） | 空行 | blank-lines | 并列的两节 |
| | 源文件编码 | encoding | |
| imports（Imports、Module Level Dunder Names） | 导入 | one-per-line、import-order、absolute-relative、class-import、wildcard | Imports 的五条是并列兄弟，按原文顺序排 |
| | 模块级 dunder 名 | dunder-position | 在导入之后 |

另有首页（index）与讲解纵览页（overview，1 屏）。统计：5 个内容页、21 屏（用脚本数过）。

**挂靠**：本环节是第一个环节，没有已生成的页可挂。scope 挂首页，其余四页都挂 scope（它们都是 scope 里「指南管什么」之下的布局细则，彼此不互为前提），读的顺序由 `next` 串成一条线。

**覆盖表**：K1、K3、K4 → scope#purpose；K2 → scope#purpose 表格行；K5、K6 → consistency-levels；K7、K8 → when-to-deviate；K9、K10 → four-spaces；K11、K12 → hanging-rules；K13 → if-continuation；K14 → closing-bracket；K15 → tabs-or-spaces；K16、K17 → limit-reasons；K18 → limit-dial；K19、K20 → wrap-how；K21、K22 → binary-operator；K23–K25 → blank-lines；K26–K28 → encoding；K29 → one-per-line；K30 → import-order；K31 → absolute-relative；K32 → class-import；K33 → wildcard；K34 → dunder-position。

**和原文不同的位置**：

- 没有「要点回顾」页：这部分原文没有小结，不为凑结构而加。
- String Quotes 与 Code Lay-out 是并列的一级标题，按任务范围不放进本环节。
- 页面不出现作者姓名与邮箱（原文头部、Introduction 里有人名），「来历」一行只说「早期的风格随笔与另一份风格指南」。
- Knuth 的引文只留意思，没有单列页面。
- 链接到 PEP 20 的「Readability counts」、PEP 257 的细节不展开。

**确认点（自动通过）**：知识点、依据来源、大纲如上，原样保留。

## 第 5 步：选组件

| 屏 | 论点（一句话） | 关系 | 组件 | 复用 / 微调 / 新增 |
| --- | --- | --- | --- | --- |
| purpose | 指南管标准库代码，会演变，让位于项目规范 | 并列事实 | reference-table | 复用 |
| consistency-levels | 一致性越近越重要 | 包含 | containment（三层） | 复用 |
| when-to-deviate | 四类理由可不照办 | 并列 | reference-table | 复用 |
| four-spaces | 缩进宽度与续行两种对齐 | 并列 | reference-table | 复用 |
| hanging-rules | 悬挂缩进的判定条件 | 条件 | condition-matrix（tabs） | 复用；规范屏 |
| if-continuation | 多行 if 的三种可接受做法 | 并列 | reference-table | 复用 |
| closing-bracket | 闭括号只差一列，哪种都合规 | 同一结构的两种视角 | scene（select） | 新画 |
| tabs-or-spaces | 空格优先、制表符例外 | 并列 | reference-table | 复用 |
| limit-reasons | 79/72 的由来 | 并列 | reference-table | 复用；规范屏 |
| limit-dial | 同一长度对三种行判定不同 | 规则（数量） | scene（dial） | 新画 |
| wrap-how | 括号优先，反斜杠剩几种情形 | 条件 | condition-matrix（grid） | 复用 |
| binary-operator | 传统断行改为前断行 | 演变 | layers（change） | 复用 |
| blank-lines | 空行数随嵌套层级而变 | 包含 | containment | 复用 |
| encoding | 编码、非 ASCII、标识符三项规矩 | 并列 | reference-table | 复用 |
| one-per-line | 一行一个导入 | 并列 | reference-table | 复用 |
| import-order | 位置与三组次序 | 有先后的分组 | reference-table | 复用 |
| absolute-relative | 不同场合的取舍 | 条件 | condition-matrix（grid） | 复用 |
| class-import | 名字冲突时改导入模块 | 条件 | reference-table | 复用 |
| wildcard | 避免，只有一种站得住的用法 | 并列 | reference-table | 复用；规范屏 |
| dunder-position | 模块顶部的次序 | 清单上的位置 | manifest | 复用 |

**交互**：closing-bracket 用切换（两种放法只差一列，要并排比较列线）；limit-dial 用滑块（同一长度对三种行的判定不同，拖动才看得出各自在哪里越线）。其他屏静态图已讲完整，不加交互。

**讲稿**：无。表格与矩阵屏正文短，scene 与 manifest 自带引导。

**回流候选**：无。

## 第 6 步：正文与依据

- 代码类判断 0 条。
- 原文论述 共 48 句（21 个内容屏）：直接停在 `source_section` 卡的其余句，另有 4 张 `rule` 卡（line-limits、continuation、break-before、dunder-order）经边连到出处，共 6 句挂在规则卡上。
- 正文先定每屏论点再组织句子，术语按 `terminology` 统一（行长、悬挂缩进、通配符导入）。

## 第 7 步：生成与验收

- 生成命令：`python3 build_guide.py`；`python3 <skill>/scripts/render.py guide.json --check`；`... --out <输出目录>`
- `render.py --check`：通过。
- `check_tokens.py`：通过。
- `check_pages.js --book`（1440×900，22 屏含场景状态）：首次 1 处「读者」被当作章节说法（正文里是「迷惑读者」，指读代码的人），改写后重跑 22 屏全过。
- 截图：暗色看过首页、purpose、consistency-levels、hanging-rules、closing-bracket、limit-dial、wrap-how、binary-operator、dunder-position、纵览；暖纸看过首页、purpose、closing-bracket、limit-dial、wrap-how、blank-lines、dunder-position、纵览。修了：闭括号的指示线压在首字符上（左移 4 个坐标）；纵览里各页摘要越出框（缩短到约 12 字）。
- 对照原文复查：本次由写稿的同一个 agent 自查，没有另请一个人；逐条过了常见偏差：限定词「通常」「可能」「首选」保留；没有补原文没有的情节；dial 的取值标「示意」；manifest 里的示例直接取自原文并标「示意」。遗留：「assert」一格在矩阵里是「待检查」，因为原文没有说括号对 assert 的情形。

## 第 8 步：复盘

- 组件：reference-table 用了 11 屏，偏多——规范类文档的并列规则最适合它，但描述与表格内容必然部分重叠；condition-matrix 的「通过 / 未通过」判定词对「该不该这样写」类的规则不贴切，见 skill 问题清单。
- 引导：一页一节、一屏一条规则的节奏可读；dial 与 select 两个 scene 比表格更能让人比较。
- 依据：规范类文档的依据都停在 `source_section`，规则卡只在有「条件 / 例外」时才有价值。

## 复盘后的改动

本环节暴露的问题已回到 skill：
- 「读者」不再算露出原文的说法。
- condition-matrix 加 `verdicts` 换判定词；本例两张规则矩阵改用「可用 / 不用 / 避免 / 原文未说」，grid 列头只放 `label`。
- 横向链到规则屏用新的 `see-also` 引用类型。
- 纵览节点显示页标题，下面是 `summary`。
- manifest 的 `caption` 不再加 `$`。
- `check_pages.js` 加 `--theme warm`。
- 契约补了首页、`sources`、`provenance.origin`、`category`、`role`、直接以出处卡为根的写法，以及 SVG 空格折叠。
