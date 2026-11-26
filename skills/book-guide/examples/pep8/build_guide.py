#!/usr/bin/env python3
"""构建 PEP 8 环节的原稿：python3 build_guide.py  ->  同目录写出 guide.json

范围：Introduction、A Foolish Consistency…、Code Lay-out（Indentation 到
Module Level Dunder Names）。依据模式 source：依据停在 source_section 卡，
少数规则先建 rule 卡再连到出处。章节号只出现在这个脚本和 record.md 里。
"""
import json
from pathlib import Path

DOC = 'PEP 8 – Style Guide for Python Code'
cards, prov, edges = {}, {}, {}


def sec(key, section, locator, summary):
    cid = f'source_section/{key}'
    cards[cid] = {'id': cid, 'type': 'source_section', 'name': section,
                  'fields': {'document': DOC, 'section': section, 'locator': locator, 'summary': summary}}
    prov[cid] = {'origin': '人工整理自 PEP 8 原文（公有领域）', 'sources': ['pep8']}
    return cid


def rule(key, statement, conditions, exceptions, src):
    cid = f'rule/{key}'
    fields = {'statement': statement}
    if conditions:
        fields['conditions'] = conditions
    if exceptions:
        fields['exceptions'] = exceptions
    cards[cid] = {'id': cid, 'type': 'rule', 'name': key, 'fields': fields}
    prov[cid] = {'origin': '由原文出处归纳', 'sources': ['pep8']}
    eid = f'e-{key}'
    edges[eid] = {'from': cid, 'to': src, 'kind': 'derived', 'relation': 'summarizes',
                  'reason': '规则卡是对该处原文的归纳', 'trace': 'forward'}
    return cid


# ---------------------------------------------------------------- 出处
S = {}
for key, section, loc, summ in [
    ('intro-scope', 'Introduction', '第 1 段', '文档为标准库里的 Python 代码规定编码约定；C 实现里的 C 代码另有配套 PEP'),
    ('intro-origin', 'Introduction', '第 2 段', '与 PEP 257 都改编自早期的风格随笔，并吸收了另一份风格指南的内容'),
    ('intro-evolve', 'Introduction', '第 3 段', '约定随时间演变：新惯例被确立，被语言变化淘汰的旧惯例退场'),
    ('intro-precedence', 'Introduction', '第 4 段', '项目自有风格规范与本指南冲突时，该项目内以项目规范为准'),
    ('cons-why', 'A Foolish Consistency…', '第 1 段', '代码被读的次数远多于写；约定为提升可读性并让各类代码一致'),
    ('cons-levels', 'A Foolish Consistency…', '第 2 段', '一致性有三层：与指南、与项目、与同一模块或函数，越近越重要'),
    ('cons-judgement', 'A Foolish Consistency…', '第 3–4 段', '建议不适用时凭判断；尤其不要为遵守指南而破坏向后兼容'),
    ('cons-reasons', 'A Foolish Consistency…', '第 5 段及四项列表', '四类可忽略某条建议的理由：更难读、与周围一致、旧代码、兼容旧版本'),
    ('indent-four', 'Code Lay-out / Indentation', '第 1 段', '每级缩进 4 个空格'),
    ('indent-cont', 'Code Lay-out / Indentation', '第 2 段', '续行用括号内隐式续行做垂直对齐，或用悬挂缩进'),
    ('indent-hanging', 'Code Lay-out / Indentation', '第 2 段与正误示例', '悬挂缩进首行不放参数，并要多缩进以便区分'),
    ('indent-optional', 'Code Lay-out / Indentation', '「4 空格规则对续行是可选的」一段', '悬挂缩进可以不是 4 个空格'),
    ('indent-if', 'Code Lay-out / Indentation', 'multiline if-statements 一段', '多行 if 条件与代码块缩进冲突，指南不表态，列出可接受的做法'),
    ('indent-closing', 'Code Lay-out / Indentation', '闭括号两段与示例', '闭括号可对齐上一行首个非空白字符，或对齐起头行的首字符'),
    ('tabs', 'Code Lay-out / Tabs or Spaces?', '全节', '首选空格；制表符只为与既有代码一致；Python 不允许混用'),
    ('len-limit', 'Code Lay-out / Maximum Line Length', '前两段', '行长 79，docstring 与注释 72'),
    ('len-why', 'Code Lay-out / Maximum Line Length', '第 3–4 段', '限制宽度便于并排打开与评审；79/72 避免在 80 列窗口折行；工具默认折行破坏结构'),
    ('len-team', 'Code Lay-out / Maximum Line Length', '第 5–6 段', '团队一致同意可放宽到 99，注释与 docstring 仍 72；标准库仍 79/72'),
    ('len-wrap', 'Code Lay-out / Maximum Line Length', '第 7–8 段与 with 示例', '首选括号隐式续行；反斜杠在 3.10 前的多个 with 与 assert 上仍可能合适'),
    ('binop', 'Code Lay-out / Should a Line Break Before or After a Binary Operator?', '全节', '传统在运算符后断行有碍可读；数学排版在运算符前断行；新代码建议前断行'),
    ('blank-lines', 'Code Lay-out / Blank Lines', '全节', '顶层定义前后两空行，方法一空行；额外空行节制；换页符的用法与局限'),
    ('encoding', 'Code Lay-out / Source File Encoding', '全节', 'UTF-8 且不写声明；非 ASCII 节制；标识符只用 ASCII 并尽量用英文单词'),
    ('imp-lines', 'Code Lay-out / Imports', '第 1 条', '通常一行一个导入；from 导入多个名字可以'),
    ('imp-order', 'Code Lay-out / Imports', '第 2 条', '导入放文件顶部，分标准库、第三方、本地三组，组间空行'),
    ('imp-abs', 'Code Lay-out / Imports', '第 3 条', '推荐绝对导入；显式相对导入可接受；标准库一律绝对'),
    ('imp-class', 'Code Lay-out / Imports', '第 4 条', '导入类通常可直接写类名；名字冲突时改导入模块'),
    ('imp-star', 'Code Lay-out / Imports', '第 5 条', '避免通配符导入；唯一站得住的用法是重新发布内部接口'),
    ('dunder', 'Code Lay-out / Module Level Dunder Names', '全节', 'dunder 名放在 docstring 之后、除 future 之外的导入之前'),
]:
    S[key] = sec(key, section, loc, summ)

R = {
    'line-limits': rule('line-limits', '标准库的代码行最多 79 个字符，成段的 docstring 与注释最多 72 个字符',
                        ['标准库保守，要求遵守'], ['团队一致同意且代码主要由该团队维护时，代码行可放宽到 99；注释与 docstring 仍为 72'], S['len-limit']),
    'continuation': rule('continuation', '超长的行首选括号、方括号、花括号内的隐式续行，而不是反斜杠',
                         None, ['Python 3.10 之前多个 with 语句、assert 语句，反斜杠仍可能合适'], S['len-wrap']),
    'break-before': rule('break-before', '新代码建议在二元运算符之前断行；前后都允许，但在局部要一致',
                         None, None, S['binop']),
    'dunder-order': rule('dunder-order', '模块级 dunder 放在模块 docstring 之后、除 from __future__ 外的所有导入之前',
                         ['future 导入必须在除 docstring 之外的任何代码之前'], None, S['dunder']),
}


def fact(text, root):
    """一句事实：root 可以是 source_section 卡（直接作终点）或 rule 卡（经边连到出处）。"""
    return (text, root)


def screen(sid, nav, title, role, objective, facts, component, link=None):
    desc = ''.join(t for t, _ in facts)
    evidence = []
    for i, (t, root) in enumerate(facts, 1):
        edge_ids = [f"e-{root.split('/')[1]}"] if root.startswith('rule/') else []
        evidence.append({'id': f'c{i}', 'quote': t, 'roots': [root], 'edges': edge_ids})
    s = {'id': sid, 'role': role, 'nav': nav, 'title': title, 'objective': objective,
         'description': desc, 'component': component, 'evidence': evidence}
    if link:
        s['link'] = link
    return s


def table(rows):
    return {'type': 'reference-table', 'rows': [{'label': a, 'text': b} for a, b in rows]}


def chk(label, passed, detail):
    return {'label': label, 'passed': passed, 'detail': detail}


# ---------------------------------------------------------------- 页：指南的定位与一致性
scope_screens_1 = [
    screen('purpose', '适用范围', '这份指南管什么', 'overview',
           '读者明白 PEP 8 是标准库的编码约定，会随语言演变，并让位于项目自己的规范',
           [fact('这份指南为 Python 主发行版的标准库代码规定编码约定，并会随语言的变化增删。', S['intro-evolve']),
            fact('项目有自己的风格规范时，两者冲突，以该项目的规范为准。', S['intro-precedence'])],
           table([('适用对象', '标准库里的 Python 代码；C 实现里的 C 代码另有配套的 PEP 7'),
                  ('来历', '与讲 docstring 的 PEP 257 同出一源：早期的一篇风格随笔，加上另一份风格指南的部分内容'),
                  ('演变', '新的惯例被确立；被语言自身的变化淘汰的旧惯例随之退场'),
                  ('与项目规范冲突', '在该项目内，以项目自己的规范为准')])),
]
scope_screens_2 = [
    screen('consistency-levels', '一致性的三层', '越近的一致越重要', 'rule',
           '读者明白一致性有范围之分：模块或函数内部最优先，其次项目，最后才是指南本身',
           [fact('指南的出发点是代码被阅读的次数远多于被编写的次数，所以各条约定都为可读性服务，并让各类 Python 代码保持统一。', S['cons-why']),
            fact('一致性分远近三层：与本指南一致很重要，与所在项目一致更重要，与同一个模块或函数内部一致最重要。', S['cons-levels'])],
           {'type': 'containment', 'states': [{
               'label': '一致性的范围', 'title': '范围越小，越要一致',
               'tree': {'label': '与本指南一致（重要）', 'children': [
                   {'label': '与所在项目一致（更重要）', 'children': [
                       {'label': '与同一模块或函数一致（最重要）', 'children': []}]}]}}]}),
    screen('when-to-deviate', '何时不必照办', '建议不适用时凭判断', 'rule',
           '读者知道指南不是机械条文：建议不适用时可以不照办，但不要为遵守它而破坏向后兼容',
           [fact('一致不等于死守：建议不适用时要凭判断，可以多看别处的例子，拿不准就开口问。', S['cons-judgement']),
            fact('但不要仅仅为了遵守本指南而破坏向后兼容。', S['cons-judgement']),
            fact('此外还有四类忽略某条建议的正当理由。', S['cons-reasons'])],
           table([('更难读', '照做会让代码更难读，即使读的人早已习惯遵循本指南的代码'),
                  ('与周围一致', '要与周围同样不符合建议的代码保持一致（可能出于历史原因）；这也是顺手清理他人遗留问题的机会'),
                  ('旧代码', '代码早于这条建议出现，又没有别的理由需要改动它'),
                  ('兼容旧版本', '代码必须兼容不支持该建议所推荐特性的较老 Python')])),
]

# ---------------------------------------------------------------- 页：缩进与续行
indent_screens_1 = [
    screen('four-spaces', '缩进宽度与续行', '每级 4 个空格，续行两种对齐法', 'rule',
           '读者记住缩进宽度，并分清续行的两种对齐方式',
           [fact('每级缩进用 4 个空格。', S['indent-four']),
            fact('续行有两种对齐法：借括号内的隐式续行做垂直对齐，或者采用[[hanging-indent|悬挂缩进]]。', S['indent-cont'])],
           table([('缩进宽度', '每一级缩进 4 个空格'),
                  ('垂直对齐', '续行对齐到开括号之后的第一个元素，括号、方括号、花括号内都靠隐式续行拼接成一行'),
                  ('悬挂缩进', '开括号后立刻换行，参数从下一行写起，并比外层再缩进一些')])),
    screen('hanging-rules', '悬挂缩进的要求', '首行不放参数，续行要缩得看得出', 'definition',
           '读者能判断一种写法是否合乎悬挂缩进的要求，并知道续行缩进宽度不必是 4 个空格',
           [fact('用悬挂缩进时有两条要求：首行不放任何参数，续行要多缩进一些，让它一眼就能看出是续行。', S['indent-hanging']),
            fact('续行的缩进是否取 4 个空格，则是可选的。', S['indent-optional'])],
           {'type': 'condition-matrix', 'layout': 'tabs', 'states': [
               {'label': '括号后换行，续行多缩进一级', 'title': '合乎要求的悬挂缩进', 'subject': '函数调用的参数',
                'checks': [chk('首行没有参数', True, '开括号后直接换行'),
                           chk('续行比外层多缩进一级', True, '参数与外层语句分得开')]},
               {'label': '首行带参数，续行又不对齐', 'title': '违反：首行带了参数', 'subject': '函数调用的参数',
                'checks': [chk('首行没有参数', False, '首行已有参数，又没有做垂直对齐')]},
               {'label': 'def 的续行与函数体同级', 'title': '违反：续行与函数体分不开', 'subject': '函数定义的参数',
                'checks': [chk('首行没有参数', True, '参数从下一行写起'),
                           chk('续行比外层多缩进一级', False, '缩进与函数体相同，看不出是续行')]},
               {'label': '悬挂缩进只用 2 个空格', 'title': '允许：不必是 4 个空格', 'subject': '函数调用的参数',
                'checks': [chk('首行没有参数', True, '开括号后直接换行'),
                           chk('续行比外层多缩进一级', True, '示例里用的是 2 个空格')]}]}),
    screen('if-continuation', '多行 if 条件', '续行缩进撞上代码块缩进', 'rule',
           '读者知道多行 if 条件为何会和代码块缩进冲突，以及指南没有指定唯一的解法',
           [fact('多行 if 条件有一个视觉冲突：关键字 if、一个空格再加开括号，天然让续行缩进 4 格，而这与 if 内部代码块的缩进相同。', S['indent-if']),
            fact('指南对此没有明确立场，下面三种做法都可以接受，但不限于此。', S['indent-if']),
            fact('断行位置与二元运算符的关系见[[binary-op-break|在二元运算符前还是后断行]]。', S['binop'])],
           table([('不额外缩进', '条件续行与代码块缩进相同，不做区分'),
                  ('加一行注释', '在代码块首行写一条注释，在支持语法高亮的编辑器里形成一点区分'),
                  ('条件续行多缩进', '给条件的续行再多缩进一些，与代码块拉开')])),
    screen('closing-bracket', '闭括号的位置', '闭括号对齐哪里都行', 'rule',
           '读者看出闭括号的两种放法各自对齐到哪一列，并知道两种都被认可',
           [fact('多行结构的闭括号有两种放法：对齐上一行的第一个非空白字符，或者对齐起头那一行的第一个字符。', S['indent-closing']),
            fact('指南认可这两种放法，没有要求二选一。', S['indent-closing'])],
           {'type': 'scene', 'machine': 'select',
            'argues': '闭括号的两种放法只差一列：一个与元素列对齐，一个与起头行对齐，哪种都合规。',
            'states': [{'key': 'under-last', 'label': '对齐上一行首字符', 'text': '闭括号与上一行第一个非空白字符同列，和元素排成一条竖线。'},
                       {'key': 'under-start', 'label': '对齐起头行', 'text': '闭括号回到起头那一行的第一个字符所在的列，与 my_list 排成一条竖线。'}],
            'svg': ('<svg viewBox="0 0 640 230" role="img" aria-label="闭括号的两种位置">'
                    '<rect class="sc-box" x="20" y="16" width="320" height="190" rx="10"/>'
                    '<text class="sc-sub sc-mono" x="44" y="62">my_list = [</text>'
                    '<text class="sc-sub sc-mono" x="84" y="94">1, 2, 3,</text>'
                    '<text class="sc-sub sc-mono" x="84" y="126">4, 5, 6,</text>'
                    '<path data-k="under-last" class="sc-hot-line" d="M 80 76 L 80 168"/>'
                    '<text data-k="under-last" class="sc-text sc-mono" x="84" y="158">]</text>'
                    '<path data-k="under-start" class="sc-hot-line" d="M 40 48 L 40 168"/>'
                    '<text data-k="under-start" class="sc-text sc-mono" x="44" y="158">]</text>'
                    '<text data-k="under-last" class="sc-text" x="370" y="78">对齐上一行</text>'
                    '<text data-k="under-last" class="sc-sub" x="370" y="106">与元素同一列</text>'
                    '<text data-k="under-start" class="sc-text" x="370" y="78">对齐起头行</text>'
                    '<text data-k="under-start" class="sc-sub" x="370" y="106">与 my_list 同一列</text>'
                    '</svg>'),
            'note': '示意：取自指南里的 my_list 示例'}),
]
indent_screens_2 = [
    screen('tabs-or-spaces', '制表符还是空格', '首选空格，制表符只为保持一致', 'rule',
           '读者知道缩进首选空格，制表符只有一种正当用途，混用则根本不被 Python 允许',
           [fact('缩进首选空格。', S['tabs']),
            fact('制表符只用来与已经用制表符缩进的代码保持一致。', S['tabs']),
            fact('Python 不允许在缩进里混用制表符和空格。', S['tabs'])],
           table([('首选', '空格'),
                  ('例外', '仅当代码已经用制表符缩进，为保持一致才用制表符'),
                  ('不允许', '同一处缩进里混用制表符和空格')])),
]

# ---------------------------------------------------------------- 页：行长与折行
len_screens_1 = [
    screen('limit-reasons', '行长上限', '79 与 72 的由来', 'definition',
           '读者记住行长的两个数，并明白限制宽度的理由',
           [fact('标准库把行长限定为每行最多 79 个字符，成段的 docstring 与注释限定为 72 个字符。', R['line-limits']),
            fact('限制宽度，才能在屏幕上并排打开几个文件，评审工具也常把两个版本分成左右两栏。', S['len-why']),
            fact('这两个数还是为了在 80 列的窗口里不折行；工具默认的折行会打乱代码的视觉结构，有的网页工具甚至不提供动态折行。', S['len-why'])],
           table([('并排打开文件', '宽度受限，才能同时开几个文件'),
                  ('代码评审的两栏', '评审工具把新旧两个版本放在相邻的两栏里'),
                  ('80 列窗口', '即使工具在最后一列放折行标记，也不会折行'),
                  ('默认折行', '会破坏代码的视觉结构，让代码更难读'),
                  ('网页工具', '有些根本不提供动态折行')])),
    screen('limit-dial', '放宽到 99', '团队可以放宽，注释与 docstring 不放', 'rule',
           '读者看到一行的长度落在哪一段，代码行与注释各自是否合规，以及放宽要以团队一致同意为前提',
           [fact('有的团队更喜欢较长的行；只要代码主要由能就此达成一致的团队维护，可以把代码行的上限放宽到 99 个字符，但注释和 docstring 仍然按 72 个字符折行。', S['len-team']),
            fact('标准库保守，仍然要求代码行 79、docstring 与注释 72。', S['len-team'])],
           {'type': 'scene', 'machine': 'dial',
            'argues': '同一个长度对三种行的判定不同：注释最先超限，标准库的代码行次之，只有团队放宽后的代码行能走到 99。',
            'dial': {'label': '一行的字符数（示意取值）', 'min': 60, 'max': 110, 'step': 1, 'value': 72, 'unit': '个字符'},
            'bands': [
                {'upto': 72, 'key': 'a', 'tone': 'ok', 'text': '{v} 个字符：代码行、注释与 docstring 都在各自的上限之内。'},
                {'upto': 79, 'key': 'b', 'tone': 'warn', 'text': '{v} 个字符：代码行仍在 79 之内，但注释与 docstring 已超过 72。'},
                {'upto': 99, 'key': 'c', 'tone': 'warn', 'text': '{v} 个字符：已超过标准库的 79；只有团队一致同意放宽时才能用到 99，注释与 docstring 仍按 72。'},
                {'upto': 110, 'key': 'd', 'tone': 'bad', 'text': '{v} 个字符：连放宽后的 99 也超过了。'}],
            'svg': ('<svg viewBox="0 0 640 230" role="img" aria-label="三种行的判定">'
                    '<rect class="sc-box" x="20" y="14" width="370" height="54" rx="8"/>'
                    '<text class="sc-text" x="36" y="38">代码行（标准库）</text><text class="sc-sub" x="36" y="58">上限 79 个字符</text>'
                    '<rect class="sc-box" x="20" y="88" width="370" height="54" rx="8"/>'
                    '<text class="sc-text" x="36" y="112">注释与 docstring</text><text class="sc-sub" x="36" y="132">上限 72 个字符</text>'
                    '<rect class="sc-box" x="20" y="162" width="370" height="54" rx="8"/>'
                    '<text class="sc-text" x="36" y="186">代码行（团队放宽后）</text><text class="sc-sub" x="36" y="206">上限 99 个字符</text>'
                    '<g data-k="a b"><rect class="sc-ok" x="420" y="14" width="200" height="54" rx="8"/><text class="sc-text" x="450" y="47">在限内</text></g>'
                    '<g data-k="c d"><rect class="sc-bad" x="420" y="14" width="200" height="54" rx="8"/><text class="sc-text" x="450" y="47">超出上限</text></g>'
                    '<g data-k="a"><rect class="sc-ok" x="420" y="88" width="200" height="54" rx="8"/><text class="sc-text" x="450" y="121">在限内</text></g>'
                    '<g data-k="b c d"><rect class="sc-bad" x="420" y="88" width="200" height="54" rx="8"/><text class="sc-text" x="450" y="121">超出上限</text></g>'
                    '<g data-k="a b c"><rect class="sc-ok" x="420" y="162" width="200" height="54" rx="8"/><text class="sc-text" x="450" y="195">在限内</text></g>'
                    '<g data-k="d"><rect class="sc-bad" x="420" y="162" width="200" height="54" rx="8"/><text class="sc-text" x="450" y="195">超出上限</text></g>'
                    '</svg>'),
            'note': '示意：滑块取值只用来演示分段'}),
    screen('wrap-how', '怎样折行', '括号优先，反斜杠只剩几种情形', 'rule',
           '读者知道折行首选括号隐式续行，并认得反斜杠仍可能合适的情形',
           [fact('超长的行首选括号、方括号、花括号内的隐式续行，把表达式用括号包起来，优先于反斜杠。', R['continuation']),
            fact('反斜杠有时仍然合适：Python 3.10 之前，多个 with 语句无法隐式续行，assert 语句也是这样的一例；此时要把续行缩进到合适的位置。', R['continuation'])],
           {'type': 'condition-matrix', 'layout': 'grid', 'verdicts': {'yes': '可用', 'no': '不用', 'unknown': '原文未说'}, 'states': [
               {'label': '一般的长表达式', 'title': '一般情形', 'subject': '超长的行',
                'checks': [chk('括号隐式续行', True, '首选，优先于反斜杠'),
                           chk('反斜杠续行', False, '括号能解决时不用它')]},
               {'label': '3.10 之前的多个 with', 'title': '较早的 with', 'subject': '多个 with 语句',
                'checks': [chk('括号隐式续行', False, '当时的 with 无法隐式续行'),
                           chk('反斜杠续行', True, '这种情形下可以接受')]},
               {'label': 'assert 语句', 'title': 'assert', 'subject': 'assert 语句',
                'checks': [chk('括号隐式续行', None, '只说反斜杠可能合适'),
                           chk('反斜杠续行', True, '同样可能合适')]}]}),
]
len_screens_2 = [
    screen('binary-operator', '运算符前后断行', '新代码建议在运算符之前断行', 'rule',
           '读者看出在运算符之后断行为何费眼，以及为何转向运算符之前断行',
           [fact('几十年来惯例是在二元运算符之后断行，但这会伤害可读性：运算符散在不同的列，又离自己的操作数很远，眼睛得多花力气分辨哪些项相加、哪些项相减。', S['binop']),
            fact('数学排版的传统相反：行间公式总在二元运算之前断行，把它带进代码，运算符与操作数更容易对上。', S['binop']),
            fact('Python 里前后断行都允许，只要在局部保持一致；新代码建议采用前断行。', R['break-before'])],
           {'type': 'layers', 'relation': 'change',
            'rows': ['运算符所在的位置', '读代码时的负担', '做法的来由'],
            'stacks': [
                {'title': '传统：在运算符之后断行', 'layers': [
                    {'label': '位置', 'text': '运算符留在上一行末尾', 'tone': 'muted'},
                    {'label': '读起来', 'text': '运算符散在各列，离操作数远，要多花眼力分辨相加与相减', 'tone': 'muted'},
                    {'label': '来由', 'text': '几十年来推荐的写法', 'tone': 'muted'}]},
                {'title': '建议：在运算符之前断行', 'layers': [
                    {'label': '位置', 'text': '运算符排在新一行行首，紧贴它的操作数', 'tone': 'new', 'badge': '新代码'},
                    {'label': '读起来', 'text': '运算符与操作数容易对上', 'tone': 'new'},
                    {'label': '来由', 'text': '沿用数学排版：行间公式在二元运算之前断行', 'tone': 'new'}]}]}),
]

# ---------------------------------------------------------------- 页：空行与源文件编码
be_screens_1 = [
    screen('blank-lines', '空行', '空行数随嵌套层级而变', 'rule',
           '读者记住顶层定义与方法之间的空行数，并知道额外空行与换页符的用法与局限',
           [fact('顶层的函数和类定义前后各留两个空行，类里的方法定义前后各留一个空行。', S['blank-lines']),
            fact('相关函数成组时可以节制地多加空行，一连串相关的单行实现之间可以省略空行，函数内部用空行（同样要节制）划分逻辑段落。', S['blank-lines']),
            fact('Python 把换页符 control-L 当作空白，不少工具把它当分页符，可以用来给相关部分分页；但有的编辑器和网页代码查看器不认识它，会显示成别的符号。', S['blank-lines'])],
           {'type': 'containment', 'states': [{
               'label': '空行的层级', 'title': '越往里，空行越少',
               'tree': {'label': '源文件', 'children': [
                   {'label': '顶层函数、类定义：前后各 2 个空行', 'children': [
                       {'label': '类里的方法：前后各 1 个空行', 'children': []},
                       {'label': '函数内：少量空行分段', 'children': []}]}]}}]}),
]
be_screens_2 = [
    screen('encoding', '源文件编码', 'UTF-8，非 ASCII 要节制', 'rule',
           '读者知道核心发行版的编码、非 ASCII 字符和标识符各自的规矩',
           [fact('核心发行版里的代码一律用 UTF-8，且不写编码声明；标准库里只有测试才可以使用其他编码。', S['encoding']),
            fact('非 ASCII 字符要节制，最好只用来表示地名和人名；若把它当数据，要避免花哨的 Unicode 符号和字节序标记。', S['encoding']),
            fact('标准库里所有标识符必须只用 ASCII，并尽可能使用英文单词，缩写和技术术语常常不是英文；面向全球受众的开源项目也鼓励采用类似的规矩。', S['encoding'])],
           table([('文件编码', 'UTF-8，不写编码声明；非 UTF-8 只用于测试'),
                  ('非 ASCII 字符', '节制，最好只表示地名、人名；当数据时避免花哨符号与字节序标记'),
                  ('标识符', '标准库必须只用 ASCII，并尽量用英文单词'),
                  ('面向全球的项目', '鼓励采用类似的规矩')])),
]

# ---------------------------------------------------------------- 页：导入
imp_screens_1 = [
    screen('one-per-line', '一行一个导入', '分行导入，from 例外', 'rule',
           '读者记住 import 通常一行一个模块，而 from 导入多个名字没有问题',
           [fact('通常一行只导入一个模块，不过从同一个模块里导入几个名字，写在一行 from 语句里没有问题。', S['imp-lines'])],
           table([('分行写', 'import os 与 import sys 各占一行'),
                  ('不这样写', 'import sys, os'),
                  ('可以这样写', 'from subprocess import Popen, PIPE')])),
    screen('import-order', '导入的位置与分组', '放在顶部，分三组', 'rule',
           '读者知道导入放在文件的什么位置，以及三组导入的先后',
           [fact('导入永远放在文件顶部，在模块注释和 docstring 之后、模块全局变量和常量之前。', S['imp-order']),
            fact('导入按标准库、相关第三方库、本地应用或库自己的模块三组排列，每两组之间空一行。', S['imp-order']),
            fact('夹在 docstring 与导入之间的[[dunder-names|模块级 dunder 名]]另有位置规定。', S['dunder'])],
           table([('位置', '文件顶部：模块注释与 docstring 之后，全局变量与常量之前'),
                  ('第一组', '标准库导入'),
                  ('第二组', '相关的第三方导入'),
                  ('第三组', '本地应用或库自己的导入'),
                  ('组与组之间', '空一行')])),
    screen('absolute-relative', '绝对与相对导入', '首选绝对导入', 'rule',
           '读者能在绝对导入与显式相对导入之间按场合取舍，并知道标准库的要求',
           [fact('推荐绝对导入：它通常更易读，导入系统配置有误时（比如包里的某个目录落进了 sys.path）通常表现更好，或者至少报错更清楚。', S['imp-abs']),
            fact('显式相对导入是可接受的替代，在包布局复杂、绝对导入会冗长得没有必要时尤其合适。', S['imp-abs']),
            fact('标准库代码应避免复杂的包布局，并一律使用绝对导入。', S['imp-abs'])],
           {'type': 'condition-matrix', 'layout': 'grid', 'verdicts': {'yes': '可用', 'no': '避免'}, 'states': [
               {'label': '一般代码', 'title': '一般代码', 'subject': '包内的导入',
                'checks': [chk('绝对导入', True, '推荐'), chk('显式相对导入', True, '可接受的替代')]},
               {'label': '包布局复杂', 'title': '包布局复杂', 'subject': '包内的导入',
                'checks': [chk('绝对导入', True, '可能冗长得没有必要'), chk('显式相对导入', True, '尤其合适')]},
               {'label': '标准库代码', 'title': '标准库代码', 'subject': '标准库的导入',
                'checks': [chk('绝对导入', True, '一律使用'), chk('显式相对导入', False, '应避免复杂包布局')]}]}),
    screen('class-import', '导入类', '类名冲突时改导入模块', 'rule',
           '读者知道导入类通常可直接写类名，名字冲突时改为导入模块再限定',
           [fact('从包含类的模块里导入类时，通常可以直接写 from 模块 import 类名；若这样写造成本地名字冲突，就改为导入模块，再用「模块.类名」引用。', S['imp-class'])],
           table([('名字不冲突', 'from myclass import MyClass，from foo.bar.yourclass import YourClass'),
                  ('名字冲突', 'import myclass，import foo.bar.yourclass，再用 myclass.MyClass 与 foo.bar.yourclass.YourClass')])),
    screen('wildcard', '通配符导入', '避免，只有一种站得住的用法', 'definition',
           '读者知道为什么避免通配符导入，以及唯一说得过去的用法',
           [fact('应避免通配符导入（from <module> import *）：它让人看不清命名空间里有哪些名字，既让阅读代码的人困惑，也让许多自动化工具困惑。', S['imp-star']),
            fact('唯一说得过去的用法，是把内部接口重新发布成公开 API 的一部分，比如用可选加速模块里的定义覆盖纯 Python 实现，而事先并不知道会覆盖哪些定义。', S['imp-star']),
            fact('这样重新发布名字时，公有与内部接口的相关规则仍然适用。', S['imp-star'])],
           table([('为什么避免', '看不清命名空间里有哪些名字，阅读代码的人和许多自动化工具都会被迷惑'),
                  ('唯一站得住的用法', '把内部接口重新发布成公开 API 的一部分'),
                  ('仍然适用', '公有与内部接口的相关规则')])),
]
imp_screens_2 = [
    screen('dunder-position', '模块顶部的次序', 'dunder 夹在 docstring 与导入之间', 'rule',
           '读者能在一份模块顶部的清单里指出 docstring、future 导入、dunder 与普通导入各自的位置',
           [fact('模块级 dunder（前后各有两个下划线的名字，如 __all__、__author__、__version__）放在模块 docstring 之后、除 from __future__ 之外的所有导入语句之前。', R['dunder-order']),
            fact('原因是 Python 规定 future 导入必须出现在模块里除 docstring 之外的所有代码之前。', R['dunder-order'])],
           {'type': 'manifest',
            'caption': '示意：模块文件的开头，取自指南里的示例',
            'sections': [{'id': 'doc', 'label': 'docstring'}, {'id': 'future', 'label': 'future 导入'},
                         {'id': 'dunder', 'label': 'dunder 名'}, {'id': 'imports', 'label': '普通导入'}],
            'lines': [
                {'text': '"""This is the example module.', 'section': 'doc'},
                {'text': '', 'section': 'doc'},
                {'text': 'This module does stuff.', 'section': 'doc'},
                {'text': '"""', 'section': 'doc'},
                {'text': ''},
                {'text': 'from __future__ import barry_as_FLUFL', 'section': 'future'},
                {'text': ''},
                {'text': "__all__ = ['a', 'b', 'c']", 'section': 'dunder'},
                {'text': "__version__ = '0.1'", 'section': 'dunder'},
                {'text': "__author__ = 'Cardinal Biggles'", 'section': 'dunder'},
                {'text': ''},
                {'text': 'import os', 'section': 'imports'},
                {'text': 'import sys', 'section': 'imports'}],
            'notes': [
                {'id': 'doc', 'label': '最先是 docstring', 'text': '模块 docstring 在最前面，后面的一切都排在它之后。', 'from': 0, 'to': 3},
                {'id': 'future', 'label': 'future 导入紧随其后', 'text': 'Python 要求 future 导入出现在除 docstring 之外的任何代码之前，所以它排在 dunder 前面。', 'from': 5, 'to': 5},
                {'id': 'dunder', 'label': 'dunder 在导入之前', 'text': '__all__、__version__、__author__ 这类名字放在 docstring 之后，其余导入语句之前。', 'from': 7, 'to': 9},
                {'id': 'imports', 'label': '普通导入殿后', 'text': '其余导入排在 dunder 之后。', 'from': 11, 'to': 12}]}),
]


def page(pid, title, subtitle, parent, summary, storylines, nxt):
    return {'id': pid, 'kind': 'detail', 'title': title, 'subtitle': subtitle, 'parent': parent,
            'summary': summary, 'storylines': storylines, 'next': nxt}


def nxt(bridge, label, page_id, screen_id):
    return {'bridge': bridge, 'label': label, 'target': {'page': page_id, 'screen': screen_id}}


pages = [
    {'id': 'index', 'kind': 'home', 'title': 'Python 代码风格指南',
     'subtitle': '一份给标准库代码立的约定',
     'home_intro': '代码被阅读的次数远多于被编写的次数。这份指南为标准库里的 Python 代码规定编码约定，让各处的代码读起来更顺、更一致。\n它也提醒你，约定是为可读性服务的，什么时候可以不照办，同样要有判断。',
     'entries': [{'title': '开始', 'description': '从指南的定位与一致性原则读起',
                  'target': {'page': 'scope', 'screen': 'purpose'}}]},
    page('scope', '指南的定位与一致性', '它管哪些代码，以及什么时候可以不照办', 'index',
         '定位、一致性与何时不必照办',
         [{'subject': '这份指南管什么', 'screens': scope_screens_1},
          {'subject': '一致性比条文重要', 'screens': scope_screens_2}],
         nxt('弄清指南的定位之后，先看代码布局里最基本的一项：缩进。', '缩进与续行', 'indentation', 'four-spaces')),
    page('indentation', '缩进与续行', '每级缩进多宽，续行怎样对齐，制表符放在哪里', 'scope',
         '缩进、续行与制表符',
         [{'subject': '缩进与续行', 'screens': indent_screens_1},
          {'subject': '制表符还是空格', 'screens': indent_screens_2}],
         nxt('缩进定下来之后，还要约束一行写多长，以及超长时怎样折行。', '行长与折行', 'line-length', 'limit-reasons')),
    page('line-length', '行长与折行', '行长上限、放宽的条件、折行方式与运算符断行', 'scope',
         '行长、折行与运算符断行',
         [{'subject': '行长上限', 'screens': len_screens_1},
          {'subject': '在二元运算符前还是后断行', 'screens': len_screens_2}],
         nxt('行内的布局讲完，再看行与行之间的空行，以及整个文件的编码。', '空行与源文件编码', 'blank-encoding', 'blank-lines')),
    page('blank-encoding', '空行与源文件编码', '空行的数量与用法，文件编码与标识符', 'scope',
         '空行与源文件编码',
         [{'subject': '空行', 'screens': be_screens_1},
          {'subject': '源文件编码', 'screens': be_screens_2}],
         nxt('文件级的约定之外，文件顶部还有一块有固定秩序的区域：导入。', '导入与模块级 dunder 名', 'imports', 'one-per-line')),
    page('imports', '导入与模块级 dunder 名', '导入的写法、位置与分组，以及 dunder 名的位置', 'scope',
         '导入与 dunder 名的位置',
         [{'subject': '导入', 'screens': imp_screens_1},
          {'subject': '模块级 dunder 名', 'screens': imp_screens_2}],
         nxt('代码布局的这一部分到此为止，后面的内容还没有生成。', '回到开头', 'index', 'home')),
    {'id': 'overview', 'kind': 'detail', 'title': '讲解纵览', 'subtitle': '页面的归属关系', 'parent': 'index',
     'summary': '页面归属',
     'storylines': [{'subject': '讲解纵览', 'screens': [{
         'id': 'map', 'role': 'navigation', 'nav': '纵览', 'title': '讲解纵览',
         'objective': '读者能从全局看出各页的归属与先后',
         'description': '一页挂在讲清它前提的那一页下，同级的页按先后排列。',
         'component': {'type': 'page-map'}, 'evidence': []}]}]},
]

guide = {
    'version': 2, 'name': 'pep8-layout', 'title': 'Python 代码风格指南', 'organization': 'book',
    'evidence_mode': 'source', 'map_page': 'overview',
    'sources': {'pep8': {'kind': 'external', 'title': 'PEP 8 – Style Guide for Python Code',
                         'url': 'https://peps.python.org/pep-0008/'}},
    'knowledge': {'cards': cards, 'provenance': prov, 'edges': edges},
    'terminology': {
        'line-length': {'label': '行长', 'aliases': ['行宽', '每行宽度']},
        'hanging-indent': {'label': '悬挂缩进', 'aliases': ['悬垂缩进', '悬挂式缩进']},
        'wildcard-import': {'label': '通配符导入', 'aliases': ['星号导入']},
    },
    'concepts': {
        'line-length': {'label': '行长', 'page': 'line-length', 'screen': 'limit-reasons', 'category': 'foundation'},
        'hanging-indent': {'label': '悬挂缩进', 'page': 'indentation', 'screen': 'hanging-rules', 'category': 'foundation'},
        'wildcard-import': {'label': '通配符导入', 'page': 'imports', 'screen': 'wildcard', 'category': 'foundation'},
    },
    'references': {
        'binary-op-break': {'label': '在二元运算符前还是后断行', 'kind': 'see-also', 'page': 'line-length', 'screen': 'binary-operator'},
        'dunder-names': {'label': '模块级 dunder 名', 'kind': 'see-also', 'page': 'imports', 'screen': 'dunder-position'},
    },
    'mainline': [{'label': '代码布局', 'start': 'scope'}],
    'pages': pages,
}

out = Path(__file__).resolve().parent / 'guide.json'
out.write_text(json.dumps(guide, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
n_pages = sum(1 for p in pages if p.get('storylines'))
n_screens = sum(len(s['screens']) for p in pages for s in p.get('storylines', []))
print(f'wrote {out}: {n_pages} pages, {n_screens} screens')
