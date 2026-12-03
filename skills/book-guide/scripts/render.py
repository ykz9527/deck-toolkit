#!/usr/bin/env python3
"""Validate a book-guide source (guide.json) and compile it into offline multi-page HTML. Python standard library only."""
import argparse
import copy
import html
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 不在安装目录里留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import figures  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
# 类型字典与源码快照的位置由命令行指定（--cards、--source-root），不依赖仓库布局
CARDS = ROOT / 'templates' / 'cards.json'
SOURCE_ROOT = Path.cwd()
GUIDE_DIR = Path.cwd()  # 原稿所在目录：模型脚本 models 的路径相对它
ID = re.compile(r"^[a-z][a-z0-9-]*$")
TERM = re.compile(r"\[\[([a-z][a-z0-9-]*)(?:\|([^\]]+))?\]\]")
BOOK_WORDS = re.compile(r'(?<!证)书(?:中|里|写作|的作者|附带|上说)|本书|这本书')
COMPONENTS = {'process-map', 'reference-table', 'page-map', 'mind-map', 'architecture-map', 'lease-handoff', 'containment', 'condition-matrix', 'scene', 'terminal', 'layers', 'feature-map', 'manifest', 'code-compare'} | figures.FIGURES
# 术语规范屏可用的组件（术语预览能画出它们的摘要）
CONCEPT_COMPONENTS = {'reference-table', 'containment', 'condition-matrix'}
SUMMARY_COMPONENTS = {'scene', 'lane-timeline', 'placement-board', 'attachment-map', 'object-graph', 'message-sequence'}
SCENE_MACHINES = {'step', 'select', 'inspect', 'dial', 'ripple', 'bet', 'operate', 'input'}
# 「操作」「输入」两种机制的规则写在项目自带的模型脚本里：只算状态、画 SVG，不碰页面
MODEL_MACHINES = {'operate', 'input'}
MODEL_FORBIDDEN = re.compile(r'\b(document|localStorage|sessionStorage|fetch|XMLHttpRequest|eval|Function|import)\b|innerHTML')
TRACE_TONES = ('head', 'ok', 'miss', 'bad')
SCENE_TAGS = {'svg', 'g', 'rect', 'circle', 'ellipse', 'line', 'path', 'polyline', 'polygon', 'text', 'tspan', 'title'}
SCENE_ATTRS = {'viewBox', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'width', 'height', 'd', 'points', 'class', 'transform', 'text-anchor', 'dominant-baseline', 'font-size', 'font-weight', 'stroke-dasharray', 'marker-end', 'marker-start', 'opacity', 'aria-label', 'role', 'data-s', 'data-only', 'data-k', 'data-x', 'data-min', 'data-max', 'data-id', 'data-from', 'data-to', 'data-p', 'data-until'}
SCENE_CLASSES = {'sc-box', 'sc-core', 'sc-ext', 'sc-ok', 'sc-warn', 'sc-bad', 'sc-muted', 'sc-zone', 'sc-line', 'sc-flow', 'sc-text', 'sc-sub', 'sc-tag', 'sc-dot', 'sc-hot', 'sc-hot-line',
                 # 场景组件（figures.py）统一画法用到的样式
                 'sc-lane', 'sc-tick', 'sc-cursor', 'sc-cursor-tag', 'sc-cursor-text', 'sc-t-ok', 'sc-t-wait', 'sc-t-bad', 'sc-t-act', 'sc-num', 'sc-pill', 'sc-pill-on', 'sc-pill-text-on',
                 'sc-ln', 'sc-ln-ok', 'sc-ln-wait', 'sc-ln-bad', 'sc-ln-act', 'sc-ln-idle', 'sc-ln-dash', 'sc-mono', 'sc-veil', 'sc-cell', 'sc-rel', 'sc-rel-select', 'sc-rel-owner', 'sc-rel-ref',
                 'sc-rel-bind', 'sc-rel-create', 'sc-rel-text', 'sc-kind', 'sc-kind-text', 'sc-key', 'sc-chg', 'sc-strike', 'sc-new', 'sc-t-idle', 'sc-fs12', 'sc-fs14', 'sc-fs16', 'sc-fs20',
                 'sc-band', 'sc-halo', 'sc-halo-act', 'sc-note',
                 # 数据图：中性条、警示条、强调条、刻度线与刻度字
                 'sc-bar', 'sc-bar-bad', 'sc-bar-hot', 'sc-axis', 'sc-grid'}

def card_schema():
    return json.loads(CARDS.read_text(encoding='utf-8'))


def trace_ends(edge):
    return (edge.get('to'), edge.get('from')) if edge.get('trace') == 'reverse' else (edge.get('from'), edge.get('to'))


def validate_terminology(guide, check):
    """Check authored reader-facing copy, never source evidence or identifiers."""
    terms = guide.get('terminology', {})
    concepts = {**guide.get('concepts', {}), **guide.get('references', {})}
    rules = []
    for key, term in terms.items():
        label = term.get('label')
        aliases = term.get('aliases', [])
        check(isinstance(label, str) and bool(label), f'{key}: 术语缺少规范名称')
        check(isinstance(aliases, list) and all(isinstance(v, str) and v for v in aliases), f'{key}: 术语别名必须为文字数组')
        if not label or not isinstance(aliases, list):
            continue
        if key in concepts:
            check(concepts[key].get('label') == label, f'{key}: 概念名称必须统一为 {label}')
        for alias in aliases:
            if not isinstance(alias, str) or not alias:
                continue
            # ASCII names inside paths, node-a and API identifiers are not prose aliases.
            pattern = re.escape(alias)
            if alias.isascii():
                pattern = r'(?<![A-Za-z0-9_./-])' + pattern + r'(?![A-Za-z0-9_./-])'
            rules.append((re.compile(pattern), alias, label))

    def text(value, path):
        value = TERM.sub(lambda m: m.group(2) or concepts.get(m.group(1), {}).get('label', ''), value)
        for pattern, alias, label in rules:
            check(not pattern.search(value), f'{path}: 术语不一致，请用“{label}”替代“{alias}”')

    copy_keys = {'title', 'subtitle', 'home_intro', 'description', 'nav', 'label', 'detail', 'bridge',
                 'objective', 'context', 'text', 'summary', 'subject', 'input', 'output', 'action', 'name', 'pod', 'rounding', 'formula', 'contract', 'boundary', 'scope'}
    def walk(value, path, keys=copy_keys):
        if isinstance(value, dict):
            for key, child in value.items():
                # 清单原文和终端里的命令与输出是原始证据，保留原文（如清单里的字段名），不查术语
                if value.get('type') == 'manifest' and key == 'lines':
                    continue
                if value.get('type') == 'code-compare' and key == 'listings':
                    walk(child, f'{path}.{key}', keys - {'text'})
                    continue
                if value.get('type') == 'terminal' and key == 'runs':
                    walk(child, f'{path}.{key}', keys - {'text'})
                    continue
                if isinstance(child, str) and key in keys:
                    text(child, f'{path}.{key}')
                elif key == 'items' and isinstance(child, list):
                    for item in child:
                        if isinstance(item,str): text(item, f'{path}.{key}')
                elif isinstance(child, (dict, list)) and key not in {'target', 'evidence'}:
                    walk(child, f'{path}.{key}', keys)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f'{path}[{index}]', keys)

    walk(guide.get('pages', []), 'pages')
    for key, card in guide.get('knowledge', {}).get('cards', {}).items():
        if card.get('type') != 'code_function':
            walk(card, key, copy_keys | {'purpose', 'mechanism', 'observable_effect', 'scope', 'verification_basis'})
    for key, source in guide.get('sources', {}).items():
        if source.get('kind') == 'calculation':
            walk(source, f'sources.{key}', {'title', 'note'})
    walk(guide.get('knowledge', {}).get('provenance', {}), 'provenance', {'notes'})
    walk(guide.get('knowledge', {}).get('edges', {}), 'edges', {'reason'})


def validate_cards(knowledge, sources, check):
    schema = card_schema()
    types = {t['id']: t for t in schema['card_types']}
    cards = knowledge.get('cards', {})
    provenance = knowledge.get('provenance', {})
    aliases = {'text':'string', 'markdown':'string', 'code':'string', 'url':'string', 'file_path':'string', 'timestamp':'string', 'string_list':'string[]', 'object_list':'object[]'}
    def fields(value, definitions, label):
        if not isinstance(value, dict):
            check(False, f'{label}: 必须为对象')
            return
        allowed = {f['name'] for f in definitions}
        check(not set(value) - allowed, f'{label}: 出现字典未定义字段 {set(value)-allowed}')
        for spec in definitions:
            name = spec['name']
            if name not in value:
                check(not spec.get('required'), f'{label}.{name}: 缺少必填字段')
                continue
            item = value[name]
            kind = aliases.get(spec['type'], spec['type'])
            def matches(item, kind):
                if kind.endswith('[]'):
                    return isinstance(item, list) and all(matches(v, kind[:-2]) for v in item)
                return {'string':isinstance(item,str), 'number':isinstance(item,(int,float)) and not isinstance(item,bool), 'integer':isinstance(item,int) and not isinstance(item,bool), 'boolean':isinstance(item,bool), 'object':isinstance(item,dict)}.get(kind,False)
            valid = matches(item,kind)
            check(valid, f'{label}.{name}: 字段类型必须为 {kind}')
            if valid and spec.get('item_fields'):
                for child in item if isinstance(item,list) else [item]:
                    fields(child,spec['item_fields'],f'{label}.{name}')
    for key, card in cards.items():
        fields(card, schema['envelope'], key)
        check(card.get('id') == key, f'{key}: 卡 ID 与索引不一致')
        check(bool(re.fullmatch(r'[a-z_]+/[^/\s]+', key)), f'{key}: 卡 ID 必须为 类型/编号')
        type_spec = types.get(card.get('type'))
        check(type_spec is not None, f'{key}: 未定义的知识卡类型')
        if type_spec:
            check(key.split('/')[0] == card['type'], f'{key}: 卡 ID 类型不一致')
            fields(card.get('fields'),type_spec['fields'],f'{key}.fields')
        meta = provenance.get(key,{})
        check(bool(meta.get('origin')), f'{key}: 缺少来源信息 origin')
        for source in meta.get('sources',[]):
            check(source in sources,f'{key}: 未知依据 {source}')
        for location in card.get('locations',[]):
            if location.get('url'):
                check(location['url'].startswith('https://'),f'{key}: 位置链接必须为 HTTPS')
        if card.get('type') == 'code_function':
            body = card.get('fields',{}).get('function_body','')
            check(bool(body),f'{key}: 底层函数卡缺少源码')
            check(hashlib.sha256(body.encode()).hexdigest() == meta.get('sha256'),f'{key}: 源码快照哈希不一致')
            root = SOURCE_ROOT.resolve()
            file = (root / meta.get('file','')).resolve()
            if file.is_relative_to(root) and file.is_file():
                span = card['fields'].get('span',{})
                if all(isinstance(span.get(k),int) for k in ('start_line','end_line')):
                    excerpt = '\n'.join(file.read_text().splitlines()[span['start_line']-1:span['end_line']])
                    check(body == excerpt,f'{key}: 函数源码与快照文件不一致')
    for key,card in cards.items():
        for evidence in card.get('fields',{}).get('evidence',[]):
            target = cards.get(evidence.get('function_ref'),{})
            check(target.get('type') == 'code_function',f'{key}: 证据必须引用真实函数卡')
            body = target.get('fields',{}).get('function_body','')
            quote = evidence.get('quote','')
            check(bool(quote) and quote in body,f'{key}: 证据摘录与源码不一致')
            span = evidence.get('span',{})
            target_span = target.get('fields',{}).get('span',{})
            check(evidence.get('path') == target.get('fields',{}).get('path'),f'{key}: 证据路径不一致')
            if all(isinstance(span.get(k),int) for k in ('start_line','end_line')):
                start=span['start_line']-target_span.get('start_line',0)
                end=span['end_line']-target_span.get('start_line',0)+1
                check(0 <= start < end <= len(body.splitlines()) and quote in '\n'.join(body.splitlines()[start:end]),f'{key}: 证据行号不一致')
            else:
                check(False,f'{key}: 证据缺少行号')
def screens(page):
    return [screen for story in page.get("storylines", []) for screen in story["screens"]]


def home_entries(page):
    return page.get('entries', []) if page.get('kind') == 'home' else []


def page_links(page, references):
    """一页正文里经引用链接到别的页：{目标页: 链接数}。术语链接不算，讲解纵览聚焦时画出。"""
    out = {}
    for rid in re.findall(r'\[\[([^\]|]+)', json.dumps(page.get('storylines', []), ensure_ascii=False)):
        target = (references.get(rid) or {}).get('page')
        if target and target != page['id']:
            out[target] = out.get(target, 0) + 1
    return out


def mainline(guide):
    """按书组织时，从首页「开始」沿每页的 next 走出主线；返回页 id 列表和分组。"""
    pages = {p['id']: p for p in guide['pages']}
    entries = home_entries(pages.get('index', {}))
    if guide.get('organization') != 'book' or len(entries) != 1:
        return [], []
    line, pid = [], entries[0]['target']['page']
    while pid in pages and pid != 'index' and pid not in line:
        line.append(pid)
        pid = (pages[pid].get('next') or {}).get('target', {}).get('page')
    groups = [g for g in guide.get('mainline', []) if g.get('start') in line]
    if line and (not groups or groups[0]['start'] != line[0]):
        groups.insert(0, {'label': guide['title'], 'start': line[0]})
    groups.sort(key=lambda g: line.index(g['start']))
    return line, groups


def lecture_targets(component, view='abstract'):
    """Semantic vocabulary shared with lecture-adapters.js; never accept CSS selectors."""
    c = component
    if c.get('example') and view == 'abstract':
        return lecture_targets(c['abstract']) if c.get('abstract') else {'component'} | {f'row:{i}' for i in range(len(c.get('summary', [])))}
    result = {'component'}
    kind = c.get('type')
    if kind == 'architecture-map':
        result |= {'boundary'} | {f"part:{n['id']}" for n in c['nodes']} | {f"edge:{e['from']}:{e['to']}" for e in c['relations']}
    elif kind == 'process-map':
        result |= {f"node:{n['id']}" for n in c['nodes']} | {f"edge:{e['from']}:{e['to']}" for e in c['edges']}
    elif kind == 'feature-map': result |= {'subject'} | {f"feature:{f['id']}" for f in c['features']} | {f"responsibility:{r['id']}" for r in c['responsibilities']}
    elif kind == 'reference-table': result |= {f'row:{i}' for i in range(len(c['rows']))}
    elif kind == 'layers': result |= {f'row:{i}' for i in range(len(c['stacks'][0]['layers']))}
    elif kind == 'containment':
        def walk(n):
            result.add(f"tree:{n['label']}")
            for child in n.get('children', []): walk(child)
        for state in c['states']: walk(state['tree'])
    elif kind == 'condition-matrix':
        result |= {f'check:{i}' for i in range(len(c['states'][0]['checks']))}
        if c.get('layout') == 'grid':
            result |= {f'case:{j}' for j in range(len(c['states']))} | {f'check:{i}:{j}' for i in range(len(c['states'][0]['checks'])) for j in range(len(c['states']))}
    elif kind == 'lease-handoff': result |= {'holder','connections'} | {f'instance:{i}' for i in range(len(c['instances']))}
    return result


BOUNDARY_TITLE = 44  # 架构图边界标题占的高度（坐标单位）
LAYER_TONES = ('plain', 'core', 'new', 'muted')
ITEM_TONES = ('plain', 'out', 'in')

def validate_layers(sid, c, check):
    """分层对照：一到三列分层，同一行的层左右对齐，表达类比或前后变化。"""
    stacks = c.get('stacks') or []
    rows = c.get('rows') or []
    check(1 <= len(stacks) <= 3, f'{sid}: 分层对照需要一到三列')
    check(c.get('relation') in ('analogy', 'change', None) and (len(stacks) > 1 or not c.get('relation')), f'{sid}: 多列分层要说明列间关系：analogy（类比）或 change（前后变化）')
    check(not rows or all(isinstance(r, str) and r for r in rows), f'{sid}: 行说明必须是非空文字')
    heights = {len(st.get('layers') or []) for st in stacks}
    check(len(heights) == 1 and min(heights or {0}) >= 2, f'{sid}: 各列层数相同且至少两层，才能逐行对齐')
    check(not rows or heights == {len(rows)}, f'{sid}: 行说明数与层数不一致')
    for st in stacks:
        check(bool(st.get('title')), f'{sid}: 每列需要标题')
        filled = [l for l in st.get('layers') or [] if l is not None]
        check(bool(filled), f'{sid}: 列「{st.get("title")}」没有任何一层')
        for l in filled:
            check(bool(l.get('label')) and l.get('tone', 'plain') in LAYER_TONES, f'{sid}: 每层需要名称，tone 只能是 {"、".join(LAYER_TONES)}')
            check(not l.get('badge') or l.get('tone') in ('core', 'new'), f'{sid}: 只有 core 或 new 层可以带标记')
            for it in l.get('items') or []:
                label, tone = (it, 'plain') if isinstance(it, str) else (it.get('label'), it.get('tone', 'plain'))
                check(bool(label) and tone in ITEM_TONES, f'{sid}: 层内条目需要名称，tone 只能是 {"、".join(ITEM_TONES)}')
    if c.get('relation') == 'change':
        check(len(stacks) == 2, f'{sid}: 前后变化只对照两列')


def scene_svg(sid, c, check):
    """A scene is authored SVG: allow only plain shapes, palette classes and machine data attributes."""
    import xml.etree.ElementTree as ET
    check(isinstance(c.get('argues'), str) and bool(c['argues'].strip()), f'{sid}: 场景需要一句论点 argues')
    try:
        root = ET.fromstring(c.get('svg', ''))
    except ET.ParseError:
        check(False, f'{sid}: 场景 SVG 无法解析'); return None
    nodes = list(root.iter())
    local = lambda t: t.split('}')[-1]
    check(local(root.tag) == 'svg' and bool(root.get('viewBox')), f'{sid}: 场景 SVG 需要 viewBox')
    for n in nodes:
        check(local(n.tag) in SCENE_TAGS, f'{sid}: 场景不允许元素 {local(n.tag)}')
        for a, v in n.attrib.items():
            check(local(a) in SCENE_ATTRS, f'{sid}: 场景不允许属性 {local(a)}')
            if local(a) == 'class': check(set(v.split()) <= SCENE_CLASSES, f'{sid}: 场景只能用规定的样式类：{v}')
            if local(a) in ('marker-end', 'marker-start'): check(v in ('url(#sc-arrow)', 'url(#sc-arrow-hot)'), f'{sid}: 场景箭头只能用 sc-arrow')
    return nodes


def validate_terminal(sid, c, check):
    """Command terminal: a terminal linked to an authored scene, driven by the step or inspect machine (DESIGN.md「命令终端」)."""
    m = c.get('machine')
    check(m in ('step', 'inspect'), f'{sid}: 命令终端只用步进（执行回放）或检视（命令拆解）')
    nodes = scene_svg(sid, c, check)
    if nodes is None: return
    attr = lambda k: [n.get(k) for n in nodes if n.get(k) is not None]
    parts = {p for v in attr('data-p') for p in v.split()}
    check(bool(parts), f'{sid}: 场景图里没有可联动的部件 data-p')
    if m == 'step':
        runs = c.get('runs', [])
        lines = [l for r in runs for l in r.get('lines', [])]
        check(bool(runs) and all(r.get('lines') for r in runs) and len(lines) >= 2, f'{sid}: 执行回放至少一次执行、两行输出')
        check(all(r.get('label') for r in runs[1:]), f'{sid}: 第二次起的执行需要按钮文字 label')
        check(all(l.get('text') is not None and l.get('source') and l.get('note') for l in lines), f'{sid}: 每行输出需要 text、source 与 note')
        check(all(set(l.get('parts', [])) <= parts for l in lines), f'{sid}: 输出行指向场景图里不存在的部件')
        check(all(v.lstrip('-').isdigit() and int(v) < len(lines) for v in attr('data-s') + attr('data-until') + [x for o in attr('data-only') for x in o.split()]), f'{sid}: 场景元素指向不存在的输出行')
    else:
        tokens, details = c.get('tokens', []), c.get('details', {})
        keys = [t['key'] for t in tokens if t.get('key')]
        check(len(keys) >= 2 and len(set(keys)) == len(keys) and all(t.get('text') for t in tokens), f'{sid}: 命令拆解至少两段可点的命令')
        check(set(keys) == set(details) and all(d.get('title') and d.get('text') for d in details.values()), f'{sid}: 可点的命令段与说明必须一一对应')
        lit = parts | {k for v in attr('data-k') for k in v.split()}
        check(lit == set(keys), f'{sid}: 每段命令都要在场景图里标出结果')


def validate_manifest(sid, c, check):
    """注释清单：YAML 原文加贴着行的旁注（DESIGN.md「注释清单」）。"""
    lines, notes, sections = c.get('lines', []), c.get('notes', []), c.get('sections', [])
    check(len(lines) >= 2 and all(isinstance(l, dict) and isinstance(l.get('text'), str) for l in lines), f'{sid}: 注释清单至少两行原文')
    check(len(sections) <= 4 and len({x.get('id') for x in sections}) == len(sections) and all(ID.fullmatch(x.get('id') or '') and x.get('label') for x in sections), f'{sid}: 清单分段需要唯一 id 与 label，最多四段')
    ids = {x.get('id') for x in sections}
    check(all(l.get('section') in ids for l in lines if isinstance(l, dict) and 'section' in l), f'{sid}: 清单行指向不存在的分段')
    check(1 <= len(notes) <= 10 and len({n.get('id') for n in notes}) == len(notes) and all(ID.fullmatch(n.get('id') or '') and n.get('label') and n.get('text') for n in notes), f'{sid}: 注释清单需要一到十条旁注，各有 id、label、text')
    spans = [(n.get('from'), n.get('to')) for n in notes]
    valid = all(isinstance(a, int) and isinstance(b, int) and 0 <= a <= b < len(lines) for a, b in spans)
    check(valid, f'{sid}: 旁注的行号超出清单')
    if valid: check(all(spans[i][1] < spans[i + 1][0] for i in range(len(spans) - 1)), f'{sid}: 旁注须按行号升序且互不重叠')
    check(c.get('initial') is None or c['initial'] in {n.get('id') for n in notes}, f'{sid}: 默认旁注不存在')


def validate_code_compare(sid, c, check):
    """代码对照：同一件事的两到四种写法，按部分对应（design.md「代码对照」）。"""
    parts, listings = c.get('parts', []), c.get('listings', [])
    check(1 <= len(parts) <= 8 and len({x.get('id') for x in parts}) == len(parts) and all(ID.fullmatch(x.get('id') or '') and x.get('label') and x.get('text') for x in parts), f'{sid}: 代码对照需要一到八个部分，各有 id、label、text')
    check(2 <= len(listings) <= 4 and len({x.get('id') for x in listings}) == len(listings) and all(ID.fullmatch(x.get('id') or '') and x.get('label') for x in listings), f'{sid}: 代码对照需要两到四种写法，各有 id 与 label')
    ids = {x.get('id') for x in parts}
    for l in listings:
        lines = l.get('lines', [])
        check(1 <= len(lines) <= 40 and all(isinstance(x, dict) and isinstance(x.get('text'), str) for x in lines), f'{sid}: 写法 {l.get("id")} 需要一到四十行')
        check(all(x.get('part') in ids for x in lines if isinstance(x, dict) and 'part' in x), f'{sid}: 写法 {l.get("id")} 的行指向不存在的部分')
    used = [{x.get('part') for x in l.get('lines', []) if isinstance(x, dict)} for l in listings]
    check(all(sum(pid in u for u in used) >= 2 for pid in ids), f'{sid}: 每个部分至少要在两种写法里出现，才谈得上对照')
    pair = c.get('pair')
    check(pair is None or (isinstance(pair, list) and len(pair) == 2 and pair[0] != pair[1] and set(pair) <= {x.get('id') for x in listings}), f'{sid}: pair 须是两种不同写法的 id')
    check(c.get('initial') is None or c['initial'] in ids, f'{sid}: 默认部分不存在')


def validate_catalog(sid, c, check):
    """能力目录：特性地图（references/design.md「能力目录」）。"""
    kind = c['type']
    unique = lambda items: len({i.get('id') for i in items}) == len(items) and all(ID.fullmatch(i.get('id') or '') for i in items)
    if kind == 'feature-map':
        features, duties = c.get('features', []), c.get('responsibilities', [])
        check(bool(c.get('subject')), f'{sid}: 特性地图需要居中的软件 subject')
        check(4 <= len(features) <= 10 and unique(features) and all(f.get('label') and f.get('detail') and f.get('target') for f in features), f'{sid}: 特性地图需要四到十项可探索的特性，各有 id、label、detail、target')
        check(bool(duties) and unique(duties) and all(r.get('label') and r.get('by') and r.get('detail') for r in duties), f'{sid}: 职责需要 id、label、执行者 by 与做法 detail')
        ids = {f.get('id') for f in features}
        check(all(r.get('features') and set(r['features']) <= ids for r in duties), f'{sid}: 每项职责至少挂在一项已有特性下')
        check(all(sum(f['id'] in r.get('features', []) for r in duties) in range(1, 5) for f in features), f'{sid}: 每项特性包裹一到四项职责')


def validate_scene(sid, c, check):
    m = c.get('machine')
    check(m in SCENE_MACHINES, f'{sid}: 场景需要八种交互机制之一')
    nodes = scene_svg(sid, c, check)
    if nodes is None: return
    attr = lambda k: [n.get(k) for n in nodes if n.get(k) is not None]
    if m == 'step':
        steps = c.get('steps', [])
        check(len(steps) >= 2 and all(s.get('label') and s.get('text') for s in steps), f'{sid}: 步进场景至少两步，每步有 label 与 text')
        check(all(v.isdigit() and int(v) < len(steps) for v in attr('data-s') + [x for o in attr('data-only') for x in o.split()]), f'{sid}: 步进元素指向不存在的步骤')
        check(bool(attr('data-s') + attr('data-only')), f'{sid}: 步进场景没有随步骤变化的元素')
    elif m == 'select':
        keys = [s.get('key') for s in c.get('states', [])]
        check(len(keys) >= 2 and len(set(keys)) == len(keys) and all(s.get('label') and s.get('text') for s in c['states']), f'{sid}: 切换场景至少两个状态')
        check(bool(attr('data-k')) and all(set(v.split()) <= set(keys) for v in attr('data-k')), f'{sid}: 切换元素指向不存在的状态')
        check(all(any(k in v.split() for v in attr('data-k')) for k in keys), f'{sid}: 每个状态都要改变场景')
    elif m == 'inspect':
        details = c.get('details', {})
        check(bool(details) and set(attr('data-x')) == set(details) and all(d.get('title') and d.get('text') for d in details.values()), f'{sid}: 检视元素与说明必须一一对应')
    elif m == 'dial':
        d, bands = c.get('dial', {}), c.get('bands', [])
        values = d.get('values')
        if values is not None:
            # 离散取值：滑块等距地走过这几个值（适合跨好几个数量级的参数），labels 是显示用的写法
            ok = isinstance(values, list) and 2 <= len(values) <= 12 and all(isinstance(v, (int, float)) for v in values) and all(a < b for a, b in zip(values, values[1:]))
            check(ok, f'{sid}: 滑块 values 需要二到十二个递增的数')
            check(d.get('labels') is None or (isinstance(d['labels'], list) and len(d['labels']) == len(values or []) and all(isinstance(x, str) and x for x in d['labels'])), f'{sid}: 滑块 labels 要与 values 一一对应')
            check(ok and d.get('value') in values and bool(d.get('label')), f'{sid}: 滑块需要 label，value 须是 values 之一')
            if ok: d = {**d, 'min': values[0], 'max': values[-1]}
        else:
            check(all(isinstance(d.get(k), (int, float)) for k in ('min', 'max', 'value')) and d['min'] < d['max'] and d['min'] <= d['value'] <= d['max'] and bool(d.get('label')), f'{sid}: 滑块需要 label、min、max、value')
        check(len(bands) >= 1 and all(isinstance(b.get('upto'), (int, float)) and b.get('text') for b in bands) and [b['upto'] for b in bands] == sorted(b['upto'] for b in bands) and bands[-1]['upto'] >= d.get('max', 0), f'{sid}: 滑块分段需要递增的 upto 并覆盖最大值')
        check(all(isinstance(b.get('mark', 0), (int, float)) and d.get('min', 0) <= b.get('mark', d.get('min', 0)) <= d.get('max', 0) for b in bands), f'{sid}: 滑块刻度 mark 需在取值范围内')
        check(all(set(v.split()) <= {b.get('key') for b in bands} for v in attr('data-k')), f'{sid}: 滑块元素指向不存在的分段')
        check(all(b.get('tone', 'neutral') in ('ok', 'warn', 'bad', 'neutral') for b in bands), f'{sid}: 滑块分段 tone 只能是 ok、warn、bad、neutral')
        check(all(isinstance(b.get('tick', True), bool) for b in bands), f'{sid}: 滑块分段 tick 只能是 true 或 false')
        check(bool(attr('data-min') + attr('data-max') + attr('data-k')), f'{sid}: 滑块场景没有随取值变化的元素')
    elif m == 'ripple':
        ids = set(attr('data-id'))
        check(len(ids) >= 2 and bool(attr('data-from')) and all(n.get('data-from') in ids and n.get('data-to') in ids for n in nodes if n.get('data-from')), f'{sid}: 涟漪的边必须连接已有节点')
    elif m in MODEL_MACHINES:
        validate_model_scene(sid, c, m, check)
    elif m == 'bet':
        options = c.get('options', [])
        check(bool(c.get('question')) and len(options) >= 2 and isinstance(c.get('truth'), int) and 0 <= c['truth'] < len(options) and bool(c.get('reveal')), f'{sid}: 先猜后看需要问题、选项、正确答案与揭晓说明')


def validate_model_scene(sid, c, m, check):
    """操作、输入：通用外壳（按钮、输入框、剧本、计数、过程记录）配项目自带的模型脚本（design.md「操作与输入」）。"""
    check(ID.fullmatch(c.get('model') or '') is not None, f'{sid}: {m} 场景需要 model，指向原稿 models 里的模型脚本')
    unique = lambda items, free=False: isinstance(items, list) and len({i.get('key') for i in items}) == len(items) and all((isinstance(i.get('key'), str) and i['key'] if free else ID.fullmatch(str(i.get('key') or ''))) and i.get('label') for i in items)
    counters = c.get('counters', [])
    check(counters == [] or (unique(counters) and len(counters) <= 4), f'{sid}: 计数 counters 最多四个，各有 key 与 label')
    if m == 'operate':
        actions, args, plays = c.get('actions', []), c.get('args'), c.get('plays', [])
        check(1 <= len(actions) <= 6 and unique(actions), f'{sid}: 操作场景需要一到六个动作，各有 key 与 label')
        takes = [a for a in actions if a.get('takes')]
        if takes:
            check(isinstance(args, dict) and bool(args.get('label')) and isinstance(args.get('options'), list) and 2 <= len(args['options']) <= 10 and all(isinstance(o, str) and o for o in args['options']), f'{sid}: 带参数的动作需要 args：label 与二到十个可选值')
        keys = {a.get('key') for a in actions}
        check(1 <= len(plays) <= 6 and all(p.get('label') and p.get('text') and p.get('steps') for p in plays), f'{sid}: 操作场景需要一到六个剧本，各有 label、text、steps')
        for p in plays:
            check(all(isinstance(st, list) and 1 <= len(st) <= 2 and st[0] in keys and isinstance(st[-1], str) for st in p.get('steps', [])), f'{sid}: 剧本「{p.get("label")}」的步骤要写成 [动作] 或 [动作, 参数]，动作须已声明')
    else:
        box, choice, presets = c.get('input', {}), c.get('choice'), c.get('presets', [])
        check(bool(box.get('label')) and isinstance(box.get('value'), str) and bool(box['value']) and isinstance(box.get('max', 20), int), f'{sid}: 输入场景需要 input：label 与默认 value')
        check(box.get('pattern') is None or (isinstance(box['pattern'], str) and _compiles(box['pattern'])), f'{sid}: input.pattern 是单个字符允许的范围，例如 [a-z]')
        if choice is not None:
            check(bool(choice.get('label')) and unique(choice.get('options', []), free=True) and 2 <= len(choice['options']) <= 6 and choice.get('value') in {o.get('key') for o in choice['options']}, f'{sid}: choice 需要 label、二到六个选项与默认 value')
        check(2 <= len(presets) <= 8 and all(isinstance(x, str) and x for x in presets), f'{sid}: 输入场景需要二到八个预设 presets，读者先点预设再自己输入')


def _compiles(pattern):
    try:
        re.compile(pattern); return True
    except re.error:
        return False


def validate_models(guide, used, check):
    """模型脚本：原稿顶层 models: {名字: 相对原稿目录的 .js 路径}。脚本只算状态、返回 SVG 字符串，不碰页面。"""
    models = guide.get('models', {})
    check(isinstance(models, dict), 'models 须是 {名字: 路径}')
    for name, rel in (models or {}).items():
        check(ID.fullmatch(name) is not None and isinstance(rel, str) and rel.endswith('.js'), f'模型 {name}: 名字须是小写 id，路径须是 .js')
        path = GUIDE_DIR / str(rel)
        if not path.is_file():
            check(False, f'模型 {name}: 找不到 {rel}'); continue
        text = path.read_text(encoding='utf-8')
        check(f"BookGuideModels['{name}']" in text or f'BookGuideModels.{name.replace("-", "_")}' in text, f"模型 {name}: 脚本要登记为 BookGuideModels['{name}']")
        bad = MODEL_FORBIDDEN.search(text)
        check(not bad, f'模型 {name}: 模型只算状态、画 SVG，不能用 {bad.group(0) if bad else ""}')
    for sid, name in used:
        check(name in (models or {}), f'{sid}: 模型 {name} 没有在 models 里登记')


def validate_mind_map(guide, by_page, check):
    """知识导图：术语与主题组成的一棵树，加上带说明的横向关系。每个环节做完都补，所以要求覆盖全部概念。"""
    mind = guide.get('mind_map')
    if not mind:
        return
    page = by_page.get(mind.get('page'), {})
    ss = screens(page) if page else []
    check(len(ss) == 1 and ss[0]['component']['type'] == 'mind-map' and ss[0].get('role') == 'navigation', '知识导图页不存在，或不是只含一个 mind-map 导航屏的页')
    nodes = mind.get('nodes', [])
    ids = [n.get('id') for n in nodes]
    check(len(ids) == len(set(ids)) and all(ids), '知识导图节点缺 id 或 id 重复')
    by_id = {n.get('id'): n for n in nodes}
    roots = [n for n in nodes if not n.get('parent')]
    check(len(roots) == 1, '知识导图只能有一个根节点')
    terms = set(guide.get('concepts', {})) | set(guide.get('references', {}))
    for n in nodes:
        nid = n.get('id')
        label = n.get('label')
        check(isinstance(label, str) and label.strip() and '[[' not in label and '\n' not in label, f'知识导图 {nid}: label 是纯文字且不能为空')
        width = sum(1 if ord(ch) < 128 else 2 for ch in label) if isinstance(label, str) else 0
        if n.get('kind') == 'sentence':  # 句子节点：一句话（定义、例子……），只能是叶子，不链术语
            check(width <= 80, f'知识导图 {nid}: 句子不超过 40 个汉字宽，长了就拆成两个句子节点')
            check(not n.get('concept'), f'知识导图 {nid}: 句子节点不写 concept')
            tag = n.get('tag')
            check(tag is None or (isinstance(tag, str) and tag.strip() and len(tag) <= 4), f'知识导图 {nid}: tag 是不超过 4 个字的标签（定义、例子、对比……）')
        else:
            check(n.get('kind') is None, f'知识导图 {nid}: kind 只能是 sentence')
            check(width <= 24, f'知识导图 {nid}: 术语和主题的 label 不超过 12 个汉字宽；要说明就挂一个句子节点')
        check(not n.get('parent') or n['parent'] in by_id, f'知识导图 {nid}: 上级节点 {n.get("parent")} 不存在')
        check(not n.get('concept') or n['concept'] in terms, f'知识导图 {nid}: 术语 {n.get("concept")} 不在 concepts 或 references 里')
        seen, cur = set(), n
        while cur and cur.get('parent'):
            check(cur['id'] not in seen, f'知识导图 {nid}: 上级关系成环')
            if cur['id'] in seen:
                break
            seen.add(cur['id'])
            cur = by_id.get(cur['parent'])
    for n in nodes:
        parent = by_id.get(n.get('parent'), {})
        check(parent.get('kind') != 'sentence', f'知识导图 {n.get("id")}: 句子节点下面不能再挂节点')
        if n.get('concept'):
            check(any(c.get('parent') == n.get('id') and c.get('kind') == 'sentence' for c in nodes),
                  f'知识导图 {n.get("id")}: 术语节点下至少挂一个句子节点（通常是它的定义）')
    mapped = {n.get('concept') for n in nodes}
    missing = sorted(set(guide.get('concepts', {})) - mapped)
    check(not missing, f'知识导图缺少这些术语：{"、".join(missing)}（每个环节做完都要把新术语放进导图）')
    for link in mind.get('links', []):
        check(link.get('from') in by_id and link.get('to') in by_id and link.get('from') != link.get('to'), f'知识导图关系 {link.get("from")} → {link.get("to")}: 两端必须是不同的已有节点')
        check(isinstance(link.get('label'), str) and link['label'].strip(), f'知识导图关系 {link.get("from")} → {link.get("to")}: 缺少说明')


def validate_lecture(screen, check):
    sid, c = screen['id'], screen['component']
    lecture = screen.get('lecture')
    # Lectures are optional: only screens with much to follow in order carry one (DESIGN.md「讲稿」).
    applicable = c.get('type') not in ('page-map','mind-map','scene','terminal','manifest','code-compare') and screen.get('role') != 'navigation'
    check(not lecture or applicable, f'{sid}: 该屏自带引导，不配讲稿')
    if not lecture: return
    steps = lecture.get('steps', [])
    check(isinstance(steps, list) and len(steps) >= 2, f'{sid}: 讲解至少需要两个有效步骤')
    claims = {e['id'] for e in screen.get('evidence', [])}
    covered = set()
    for step in steps:
        check(isinstance(step.get('text'), str) and bool(step['text'].strip()) and '\n' not in step['text'], f'{sid}: 讲稿需要单段文字')
        refs = step.get('claims', [])
        check(bool(refs) and all(r in claims for r in refs), f'{sid}: 讲稿引用未知判断')
        covered.update(refs)
        view = step.get('view', 'abstract')
        check(view in ('abstract','example') and (view != 'example' or bool(c.get('example'))), f'{sid}: 无效的讲解视图')
        focus = step.get('focus', [])
        check(isinstance(focus, list) and bool(focus) and all(f in lecture_targets(c, view) for f in focus), f'{sid}: 讲解语义目标不存在')
        state = step.get('state')
        dynamic = not (c.get('example') and view == 'abstract')
        kind = c['type']
        def integer(k, maximum): return isinstance(state.get(k), int) and not isinstance(state[k], bool) and 0 <= state[k] <= maximum
        fields, valid = None, True
        if dynamic:
            if kind == 'condition-matrix' and c.get('layout') != 'grid': fields = {'index'}
            elif kind == 'lease-handoff': fields = {'holder'}
        if fields:
            check(isinstance(state, dict) and set(state) == fields, f'{sid}: 讲解需要完整的组件状态')
            if not isinstance(state, dict) or set(state) != fields: continue
            if 'index' in fields: valid = integer('index', len(c['states']) - 1)
            if 'holder' in fields: valid = integer('holder', len(c['instances']) - 1)
            check(valid, f'{sid}: 讲解组件状态超出契约')
        else: check(state is None, f'{sid}: 静态讲解不能声明无效状态')
    check(claims <= covered, f'{sid}: 讲解遗漏正文判断与边界')


def expand_figures(guide, check):
    """场景组件（泳道时间线等）先按数据校验，再换成渲染器算好的场景（DESIGN.md「场景组件」）。"""
    for page in guide.get('pages', []):
        for screen in screens(page):
            c = screen.get('component') or {}
            if c.get('type') in figures.FIGURES:
                problems = figures.check(c)
                for problem in problems:
                    check(False, f"{screen.get('id')}: {problem}")
                if not problems:
                    screen['component'] = figures.compile(c)


MATRIX_GRID_MAX_STATES = 4   # 自动选网格的状态数上限；显式 grid 最多 5 个
MATRIX_GRID_MAX_CHECKS = 6

def matrix_layout(c):
    """没写 layout 的条件矩阵用哪种版式：见 resolve_matrix_layouts。"""
    states = c.get('states') or []
    names = {tuple(x.get('label') for x in s.get('checks', [])) for s in states}
    rows = max([len(s.get('checks', [])) for s in states] or [0])
    return 'grid' if len(names) == 1 and len(states) <= MATRIX_GRID_MAX_STATES and rows <= MATRIX_GRID_MAX_CHECKS else 'tabs'


def resolve_matrix_layouts(guide, check):
    """条件矩阵：layout 为 grid（行是检查项、列是状态）或 tabs（切换）。
    没写时：各状态检查项名字完全相同、状态不超过四个、检查项不超过六行用 grid，否则用 tabs。"""
    for page in guide.get('pages', []):
        for screen in screens(page):
            c = screen.get('component') or {}
            if c.get('type') != 'condition-matrix': continue
            sid = screen.get('id')
            check('comparison' not in c, f"{sid}: comparison 已并入 layout: 'grid'")
            states = c.get('states') or []
            same = len({tuple(x.get('label') for x in s.get('checks', [])) for s in states}) == 1
            rows = max([len(s.get('checks', [])) for s in states] or [0])
            layout = c.get('layout')
            check(layout in (None, 'grid', 'tabs'), f"{sid}: layout 只能是 grid 或 tabs")
            if layout is None:
                layout = matrix_layout(c)
            elif layout == 'grid':
                check(same and len(states) <= MATRIX_GRID_MAX_STATES + 1 and rows <= MATRIX_GRID_MAX_CHECKS, f"{sid}: 网格要求各状态检查项名字相同、状态不超过 {MATRIX_GRID_MAX_STATES + 1} 个、检查项不超过 {MATRIX_GRID_MAX_CHECKS} 行")
            c['layout'] = layout


def validate(guide):
    errors = []
    def check(ok, message):
        if not ok:
            errors.append(message)
    # book-guide 只按书组织；按仓库组织（object）不在这个 skill 里
    check(guide.get('organization') == 'book', 'organization 必须是 book')
    book = True
    mode = guide.get('evidence_mode', 'source')
    check(mode in ('source', 'platform'), 'evidence_mode 只能是 source 或 platform')
    validate_terminology(guide, check)
    check(guide.get("version") == 2, "version 必须为 2")
    check(bool(guide.get('title')) and bool(guide.get('name')), '讲解需要 title 和 name')
    pages = guide.get("pages", [])
    check(bool(pages), "pages 不可为空")
    expand_figures(guide, check)
    resolve_matrix_layouts(guide, check)
    if mode == 'platform':
        # platform 模式：知识来自外部平台，页面上的文字不露出参考了书：「书中的例子」「书写作时」「书的作者」等。
        # 依据（evidence）另由构建脚本保证；objective、argues 不显示。
        def leaked(value):
            if isinstance(value, dict):
                return next((m for k, v in value.items() if k not in ('evidence', 'implementations', 'objective', 'argues') for m in [leaked(v)] if m), None)
            if isinstance(value, list):
                return next((m for v in value for m in [leaked(v)] if m), None)
            m = BOOK_WORDS.search(value) if isinstance(value, str) else None
            return m and value[max(0, m.start()-12):m.end()+12]
        for page in pages:
            for part in [{k: v for k, v in page.items() if k != 'storylines'}, *[s for line in page.get('storylines', []) for s in line.get('screens', [])], *[{k: v for k, v in line.items() if k != 'screens'} for line in page.get('storylines', [])]]:
                found = leaked(part)
                check(not found, f"{page.get('id')}{'#' + part['id'] if 'nav' in part else ''}: 页面文字露出参考了书「{found}」")
    page_ids = [p["id"] for p in pages]
    check(len(set(page_ids)) == len(page_ids), "页面 id 重复")
    check("index" in page_ids, "缺少 index 入口页")
    sources = guide.get("sources", {})
    knowledge = guide.get('knowledge', {})
    cards, edges = knowledge.get('cards', {}), knowledge.get('edges', {})
    check(bool(cards) and bool(edges), '缺少知识卡片与引用边')
    validate_cards(knowledge, sources, check)
    outgoing = {key: [] for key in cards}
    incoming = {key: [] for key in cards}
    for key, edge in edges.items():
        valid = edge.get('from') in cards and edge.get('to') in cards
        check(valid, f'{key}: 引用边指向未知知识卡')
        check(bool(edge.get('relation')) and bool(edge.get('reason')), f'{key}: 引用边缺少关系或理由')
        if valid:
            origin, target = trace_ends(edge)
            outgoing[origin].append(target)
            incoming[target].append(origin)
    visited, visiting = set(), set()
    def visit_card(key):
        if key in visiting:
            check(False, '知识卡引用成环')
            return
        if key in visited:
            return
        visiting.add(key)
        for child in outgoing[key]:
            visit_card(child)
        visiting.remove(key)
        visited.add(key)
    provenance = knowledge.get('provenance', {})
    def book_leaf(key):
        # 代码追不到的判断，链路停在非代码卡上：source 模式是原文出处卡，platform 模式是平台形状的知识卡。
        return book and key in cards and cards[key].get('type') != 'code_function'
    for key, card in cards.items():
        visit_card(key)
        if not outgoing[key]:
            check((card.get('type') == 'code_function' and bool(card.get('locations'))) or book_leaf(key), f'{key}: 底层知识卡必须是带源码位置的函数卡或非代码知识卡')
    concepts = guide.get("concepts", {})
    targets = set()
    bets = []
    model_uses = []
    for page in pages:
        check(bool(ID.fullmatch(page["id"])), f"非法页面 id: {page['id']}")
        if page.get('kind') == 'home':
            targets.add((page['id'], 'home'))
        check(bool(page.get("title")), f"{page['id']}: 缺少 title")
        if page.get('kind') == 'home':
            entries = home_entries(page)
            check(not page.get('storylines'), '首页只包含入口，不承载讲解屏')
            # 首页是开场说明加入口；一个入口对应一组内容，可列出其下各页
            check(1 <= len(entries) <= 4, '首页需要一到四个入口（entries）')
            check(bool(page.get('home_intro')), '首页需要 home_intro（开场的一段核心说明）')
            for entry in entries:
                for item in entry.get('items', []):
                    check(bool(item.get('label')) and bool(item.get('target', {}).get('page')) and bool(item.get('target', {}).get('screen')), '目录条目缺少名称或目标')
            for entry in entries:
                check(bool(entry.get('title')) and bool(entry.get('description')), '首页入口缺少名称或说明')
                check(bool(entry.get('target', {}).get('page')) and bool(entry.get('target', {}).get('screen')), '首页入口缺少有效目标')
                check(entry.get('target', {}).get('page') != page['id'], '首页入口必须跳到其他页面')
            continue
        check(bool(page.get("storylines")), f"{page['id']}: 缺少故事线")
        nxt = page.get('next')
        if nxt is not None:
            check(bool(nxt.get('bridge')) and bool(nxt.get('label')), f"{page['id']}: 下一页需要承接句和名称")
            check(bool(nxt.get('target', {}).get('page')) and bool(nxt.get('target', {}).get('screen')), f"{page['id']}: 下一页缺少有效目标")
        ids = []
        for story in page["storylines"]:
            # 故事线是一页里按原文小标题分的一组屏；subject 是组名
            check(bool(story.get("subject")), "故事线需要 subject")
            check(bool(story.get("screens")), "故事线至少需要一屏")
            for s in story["screens"]:
                sid = s["id"]
                check(sid != 'home', 'home 保留给对象首页入口视图')
                ids.append(sid)
                check(bool(ID.fullmatch(sid)), f"非法屏 id: {sid}")
                targets.add((page["id"], sid))
                check(bool(s.get("title")) and bool(s.get("description")), f"{sid}: 缺标题或描述")
                check(isinstance(s.get('objective'),str) and bool(s['objective'].strip()), f'{sid}: 缺少明确理解目标 objective')
                check(isinstance(s.get('description'), str) and '\n' not in s['description'], f'{sid}: 正文只能有一段')
                component = s.get("component", {})
                kind = component.get("type")
                check(bool(s.get('role')), f'{sid}: 缺少本屏在故事线中的 role')
                check(kind in COMPONENTS, f'{sid}: 未实现的组件 {kind}')
                check(not component.get('note') or kind in ('scene', 'terminal'), f'{sid}: 组件不能附加解释段落')
                evidence = s.get('evidence', [])
                check(bool(evidence) or (s.get('role')=='navigation' and kind in ('page-map', 'mind-map')), f'{sid}: 缺少句子依据')
                check(len({c.get('id') for c in evidence}) == len(evidence), f'{sid}: 句子 ID 重复')
                ranges = []
                for claim in evidence:
                    check(bool(ID.fullmatch(claim.get('id', ''))), f'{sid}: 非法句子 ID')
                    quote = claim.get('quote', '')
                    check(bool(quote) and quote in s.get('description', ''), f'{sid}: 依据原句不在正文中')
                    if quote and quote in s.get('description', ''):
                        start = s['description'].index(quote)
                        end = start + len(quote)
                        check(all(end <= a or start >= b for a, b in ranges), f'{sid}: 依据原句范围重叠')
                        ranges.append((start, end))
                    selected = claim.get('edges', [])
                    roots = claim.get('roots', [])
                    check(bool(roots) and all(r in cards for r in roots), f'{sid}: 未知根卡片')
                    if not selected and roots and all(book_leaf(r) and not outgoing.get(r) for r in roots):
                        # 代码追不到的判断：根卡片本身就是链路终点（原文出处卡可以同时被别的卡引用）。
                        claim['_code'] = False
                        continue
                    check(bool(selected) and all(e in edges for e in selected), f'{sid}: 未知引用边或空链路')
                    if not selected or any(e not in edges for e in selected) or any(r not in cards for r in roots):
                        continue
                    used = {v for e in selected for v in trace_ends(edges[e])}
                    children = {trace_ends(edges[e])[1] for e in selected}
                    parents = {trace_ends(edges[e])[0] for e in selected}
                    check(set(roots) == used - children, f'{sid}: 根卡片遗漏或链路成环')
                    check(all(not incoming.get(r) for r in roots), f'{sid}: 链路必须从相关最高层卡片开始')
                    for leaf in used - parents:
                        check(not outgoing.get(leaf) and (cards.get(leaf, {}).get('type') == 'code_function' or book_leaf(leaf)), f'{sid}: 引用链未到达底层卡片')
                    claim['_code'] = any(cards.get(leaf, {}).get('type') == 'code_function' for leaf in used - parents)
                    reached = set()
                    def trace(node):
                        if node in reached:
                            return
                        reached.add(node)
                        for eid in selected:
                            origin, target = trace_ends(edges[eid])
                            if origin == node:
                                trace(target)
                    for root in roots:
                        trace(root)
                    check(used == reached, f'{sid}: 引用链存在不可达分支')
                if s.get('role') != 'navigation':
                    implementations=s.get('implementations',[])
                    coded=[c for c in evidence if c.pop('_code', True)]
                    check(bool(implementations) or not coded, f'{sid}: 缺少关键实现概览')
                    for item in implementations:
                        ref=item.get('function_ref'); supported=item.get('supports',[])
                        check(cards.get(ref,{}).get('type')=='code_function' and bool(item.get('summary')), f'{sid}: 实现入口需要函数卡与支撑说明')
                        check(bool(supported) and all(cid in {c['id'] for c in evidence} for cid in supported), f'{sid}: 实现入口引用未知判断')
                        for cid in supported:
                            claim=next((c for c in evidence if c['id']==cid),{})
                            traced={node for eid in claim.get('edges',[]) if eid in edges for node in trace_ends(edges[eid])}
                            check(ref in traced, f'{sid}: 实现入口不在对应判断的完整链路中')
                    check(all(any(c['id'] in item.get('supports',[]) for item in implementations) for c in coded), f'{sid}: 正文判断缺少实现定位')
                validate_lecture(s, check)
                if 'summary' in component:
                    check(isinstance(component['summary'],list) and bool(component['summary']) and all(isinstance(r,dict) and r.get('label') and r.get('text') for r in component['summary']), f'{sid}: 抽象说明需要有效条目')
                if 'abstract' in component:
                    check(bool(component.get('example')), f'{sid}: abstract 用于可选实例的默认视图，独立图应直接作主组件')
                    check(not component.get('summary'), f'{sid}: 抽象图与摘要条目不能重复展示')
                    check(component['abstract'].get('type') == 'process-map' and not component['abstract'].get('example'), f'{sid}: 抽象视图需要已支持的静态图组件')
                if 'example' in component:
                    check(bool(component.get('summary') or component.get('abstract')) and all(component['example'].get(k) for k in ('title','context')), f'{sid}: 可选实例需要完整抽象说明与独立情境')
                for diagram in [component, component.get('abstract', {})]:
                    if diagram.get('type') == 'process-map':
                        nodes=diagram.get('nodes',[]); ids_in_map=[n.get('id') for n in nodes]
                        check(len(nodes)>=2 and len(set(ids_in_map))==len(nodes), f'{sid}: 流程图需要不同的处理对象')
                        check(all(isinstance(n.get('id'),str) and ID.fullmatch(n['id']) for n in nodes), f'{sid}: 流程图对象 ID 无效')
                        check(isinstance(diagram.get('height'), (int,float)) and diagram['height']>0, f'{sid}: 流程图缺少有效画布高度')
                        for node in nodes+diagram.get('areas',[]):
                            check(bool(node.get('label')) and all(isinstance(node.get(k),(int,float)) for k in ('x','y','width','height')) and node.get('width',0)>0 and node.get('height',0)>0, f'{sid}: 流程图对象缺少名称或布局')
                        for node in nodes:
                            check(node.get('kind','work') in ('work','gate','wait','external','result','unconfirmed'), f'{sid}: 未知流程对象形态')
                        check(bool(diagram.get('edges')), f'{sid}: 流程图需要明确的路径与分支')
                        for edge in diagram.get('edges',[]):
                            check(edge.get('from') in ids_in_map and edge.get('to') in ids_in_map and bool(re.fullmatch(r'[MLHVQCAZmlhvqcaz0-9 .,\-]+',edge.get('path',''))), f'{sid}: 流程图关系指向未知对象或缺少路径')
                            check(edge.get('kind','normal') in ('normal','failure','retry'), f'{sid}: 未知流程关系类型')
                            if edge.get('label'):check(all(isinstance(edge.get(k),(int,float)) for k in ('x','y')), f'{sid}: 流程分支缺少条件标签位置')
                # 标签、标题按纯文字显示，[[术语|文字]] 只在正文 text 里解析；写进标签会原样露出方括号
                def plain_fields(node):
                    if isinstance(node, dict):
                        for key, value in node.items():
                            if key in ('label', 'title', 'nav', 'subject') and isinstance(value, str):
                                yield value
                            yield from plain_fields(value)
                    elif isinstance(node, list):
                        for item in node:
                            yield from plain_fields(item)
                check(not any('[[' in v for v in plain_fields({'title': s.get('title', ''), 'nav': s.get('nav', ''), 'component': component})), f'{sid}: 标签与标题不解析 [[术语|文字]]，链接只写在正文 text 里')
                if kind == 'reference-table':
                    rows=component.get('rows',[])
                    check(bool(rows) and all(r.get('label') and r.get('text') for r in rows), f'{sid}: 静态说明需要明确的关系或规则')
                elif kind in ("containment", "condition-matrix"):
                    states = component.get("states", [])
                    check(len(states) >= (1 if kind == "containment" else 2), f"{sid}: 需要有效的关系状态")
                    for state in states:
                        check(all(state.get(k) for k in ("label", "title")), f"{sid}: 状态缺少字段")
                        check(not state.get('text'), f'{sid}: 状态不能包含第二段正文')
                        if kind == 'containment':
                            def valid_tree(node):
                                return isinstance(node, dict) and bool(node.get('label')) and all(valid_tree(child) for child in node.get('children', []))
                            check(valid_tree(state.get('tree')), f'{sid}: 包含树无效')
                            def depth(node):
                                return 1 + max((depth(c) for c in node.get('children', [])), default=0)
                            check(not valid_tree(state.get('tree')) or depth(state['tree']) <= 3, f'{sid}: 包含树最多三层（外框、内框、叶子），更深的层次拆成两屏或改用别的组件')
                        elif kind == 'condition-matrix':
                            check(bool(state.get('subject')) and bool(state.get('checks')) and all(x.get('label') and (x.get('passed') is None or isinstance(x.get('passed'), bool)) for x in state.get('checks', [])), f'{sid}: 条件矩阵无效')
                    if kind == 'condition-matrix' and 'verdicts' in component:
                        v = component['verdicts']
                        check(isinstance(v, dict) and set(v) <= {'yes', 'no', 'unknown'} and all(isinstance(x, str) and x for x in v.values()), f'{sid}: verdicts 只能含 yes、no、unknown 三个非空文字')
                elif kind == 'architecture-map':
                    nodes = component.get('nodes', [])
                    part_ids = [n.get('id') for n in nodes]
                    check(len(part_ids) >= 2 and len(set(part_ids)) == len(part_ids), f'{sid}: 架构部件 ID 必须唯一')
                    check(bool(component.get('boundary')), f'{sid}: 架构图缺少边界')
                    for node in nodes:
                        check(bool(node.get('label')) and bool(node.get('detail')), f'{sid}: 架构部件缺少名称或职责')
                        check(all(isinstance(node.get(k), (int,float)) and node[k] >= 0 for k in ('x','y','width','height')), f'{sid}: 架构部件缺少有效布局')
                    box = component.get('boundary_box') or {'x': 200, 'y': 0, 'width': 800}
                    for node in nodes:
                        inside = not node.get('external') and box['x'] <= node.get('x', -1) < box['x'] + box['width']
                        check(not inside or node.get('y', 0) >= box['y'] + BOUNDARY_TITLE, f"{sid}: 部件 {node.get('id')} 会压住边界标题，y 至少为边界 y + {BOUNDARY_TITLE}")
                    check(bool(component.get('relations')), f'{sid}: 架构图缺少部件关系')
                    for edge in component.get('relations', []):
                        check(edge.get('from') in part_ids and edge.get('to') in part_ids and edge.get('from') != edge.get('to'), f'{sid}: 架构关系指向未知部件')
                        check(bool(edge.get('label')) and bool(re.fullmatch(r'[MLHVQCAZmlhvqcaz0-9 .,\-]+',edge.get('path',''))) and all(isinstance(edge.get(k),(int,float)) for k in ('x','y')), f'{sid}: 架构关系缺少语义或路径')
                        check(edge.get('kind') in ('event','call','read','write','lifecycle'), f'{sid}: 架构连线需要关系类型')
                elif kind == 'layers':
                    validate_layers(sid, component, check)
                elif kind == 'terminal':
                    validate_terminal(sid, component, check)
                elif kind == 'feature-map':
                    validate_catalog(sid, component, check)
                elif kind == 'manifest':
                    validate_manifest(sid, component, check)
                elif kind == 'code-compare':
                    validate_code_compare(sid, component, check)
                elif kind == 'scene':
                    validate_scene(sid, component, check)
                    if component.get('machine') == 'bet': bets.append(sid)
                    if component.get('machine') in MODEL_MACHINES: model_uses.append((sid, component.get('model')))
                elif kind == 'lease-handoff':
                    check(len(component.get('instances', [])) == 2 and bool(component.get('resource')), f'{sid}: 执行资格交接需要两个实例与共享资格')
        check(len(ids) == len(set(ids)), f"{page['id']}: 屏 id 重复")
        check(bool(ids), f"{page['id']}: 页面不可为空")
    by_page = {p['id']: p for p in pages}
    def belongs_to_capabilities(pid):
        return pid in by_page  # 按书组织时能力出现在讲到它的地方，不归属单独主线
    for page in pages:
        check(not page.get('object_nav'), f"{page['id']}: 架构不再提供部件级双入口")
        for screen in screens(page):
            c=screen['component']
            if c['type'] == 'architecture-map':
                check('capabilities' not in c,f"{page['id']}: 关联能力必须固定在展开页的具体部件旁，不能使用公共能力栏")
                for part in [*c.get('nodes',[]),*c.get('points',[])]:
                    if not isinstance(part,dict) or not part.get('capabilities'):continue
                    check(bool(page.get('architecture_parent')) and not part.get('external'),f"{page['id']}: 关联能力只放在部件展开页的内部部件或扩展点旁")
            for item in [c,*c.get('nodes',[]),*c.get('points',[])]:
                if not isinstance(item,dict):continue
                for ref in item.get('capabilities',[]):
                    target=ref.get('target',{});target_page=by_page.get(target.get('page'),{})
                    target_screen=next((s for s in screens(target_page) if s['id']==target.get('screen')),{})
                    check(bool(ref.get('label')) and belongs_to_capabilities(target.get('page')) and target_screen.get('role') not in (None,'architecture','definition','navigation'), f"{page['id']}: 关联能力必须引用另一主线的具体能力")
    for page in pages:
        overview_id = page.get('architecture_overview')
        if overview_id:
            check(len(screens(page)) == 1 and screens(page)[0]['id'] == overview_id and screens(page)[0]['component']['type'] == 'architecture-map', f"{page['id']}: 软件架构需要唯一总览屏")
        origin = page.get('architecture_parent')
        if origin:
            parent = by_page.get(origin.get('page'), {})
            overview = next((s for s in screens(parent) if s['id'] == origin.get('screen')), {})
            part = next((n for n in overview.get('component', {}).get('nodes', []) if n['id'] == origin.get('part')), {})
            check(page.get('parent') == parent.get('id') and parent.get('architecture_overview') == origin.get('screen') and part.get('target') == {'page': page['id'], 'screen': screens(page)[0]['id']}, f"{page['id']}: 架构展开页必须对应总览中的部件入口")
        for screen in screens(page):
            if screen['component']['type'] == 'architecture-map':
                for part in screen['component']['nodes']:
                    if part.get('target'):
                        child = by_page.get(part['target']['page'], {})
                        check(child.get('architecture_parent') == {'page': page['id'], 'screen': screen['id'], 'part': part['id']}, f"{page['id']}: 部件展开入口必须声明所属总览")
    line, _ = mainline(guide)
    for group in guide.get('mainline', []):
        check(bool(group.get('label')), 'mainline 分组缺少 label')
        check(group.get('start') in line, f"mainline 分组 {group.get('label')} 的 start 不在主线上")
    map_page = guide.get('map_page')
    if map_page:
        check(map_page in by_page and len(screens(by_page[map_page])) == 1 and screens(by_page[map_page])[0]['component']['type'] == 'page-map', '讲解纵览目标不存在或不是单屏页面图')
    validate_mind_map(guide, by_page, check)
    concept_page = None
    if 'index' in by_page:
        check(by_page['index'].get('kind') == 'home', '最高层入口必须是对象首页')
    for p in pages:
        check(p.get('kind') in ('home', 'detail'), f"{p['id']}: 未知页面 kind")
    for page in pages:
        parent = page.get("parent")
        check(page['id'] != 'index' or parent is None, 'index 不能有父页')
        check(page['id'] == 'index' or parent in page_ids, f"{page['id']}: 缺少有效父页")
        seen = {page['id']}
        while parent in by_page:
            if parent in seen:
                check(False, f"{page['id']}: 页面父子关系成环")
                break
            seen.add(parent)
            parent = by_page[parent].get('parent')
    for key, source in sources.items():
        check(source.get("kind") in ("external", "calculation", "card"), f"{key}: 非法依据类型")
        check(bool(source.get("title")), f"{key}: 缺少依据标题")
        if source.get('kind') == 'external':
            check(source.get('url', '').startswith('https://'), f"{key}: 外部依据需要 HTTPS URL")
        if source.get('kind') == 'calculation':
            check(bool(source.get('note')), f'{key}: 计算定义需要完整规则')
        if source.get('url'):
            check(source['url'].startswith('https://'), f'{key}: 只允许 HTTPS 依据链接')
        if source.get('kind') == 'card':
            check(bool(source.get('card_id')) and bool(source.get('snapshot')), f"{key}: 卡片需要编号和快照")
    for cid, c in concepts.items():
        check(bool(ID.fullmatch(cid)), f"非法概念 id: {cid}")
        check((c.get("page"), c.get("screen")) in targets, f"{cid}: 概念目标不存在")
        check(bool(c.get('label')), f"{cid}: 缺少概念名称")
        check(c.get('category') == 'foundation', f'{cid}: 核心概念只能是基础领域术语')
        check(isinstance(c.get('mentions', []), list) and all(isinstance(v, str) and v for v in c.get('mentions', [])), f'{cid}: 术语匹配词必须为文字数组')
        found = next((s for p in pages if p['id'] == c.get('page') for s in screens(p) if s['id'] == c.get('screen')), None)
        if found:
            # 场景与场景组件没有固定形状，用作概念屏时由 summary 条目提供术语预览（契约「场景组件」：作规范屏时另给 summary）。
            check(found['component']['type'] in CONCEPT_COMPONENTS or (found['component']['type'] in SUMMARY_COMPONENTS and bool(found['component'].get('summary'))), f'{cid}: 当前概念预览不支持目标组件')
    concept_targets = [(c.get('page'), c.get('screen')) for c in concepts.values()]
    mentions = {}
    references = guide.get('references', {})
    check(not set(concepts).intersection(references), '概念和其他引用 ID 不得重叠')
    for rid, ref in references.items():
        check(ref.get('kind') in ('component','capability','see-also'), f'{rid}: 引用类型只能是 component、capability 或 see-also')
        check((ref.get('page'),ref.get('screen')) in targets, f'{rid}: 部件或能力目标不存在')
        target_screen = next((s for p in pages if p['id'] == ref.get('page') for s in screens(p) if s['id'] == ref.get('screen')), {})
        if ref.get('kind') == 'capability':
            check(target_screen.get('role') not in ('definition','architecture'), f'{rid}: 能力引用需要能力说明（目标 {ref.get("screen")} 是术语规范屏或架构屏；改用术语链接 [[术语 id|文字]]，或只写文字不加链接）')
        if ref.get('focus'):
            component = target_screen.get('component', {})
            check(ref['focus'] in {n['id'] for n in component.get('nodes', [])}, f'{rid}: 部件聚焦目标不存在')
    for cid, c in {**concepts, **references}.items():
        for mention in [c['label'], *c.get('mentions', [])]:
            check(mention not in mentions or mentions[mention] == cid, f'{mention}: 术语匹配存在歧义')
            mentions[mention] = cid
    for cid in guide.get('terminology', {}):
        check(cid in concepts or cid in references, f'{cid}: 术语缺少分类引用目标')
    check(len(set(concept_targets)) == len(concept_targets), '每个概念需要独立的规范屏')
    def walk(value):
        if isinstance(value, dict):
            if "target" in value:
                t = value['target']
                check((t.get('page'), t.get('screen')) in targets, f"链接目标不存在: {t}")
            for v in value.values():
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)
        elif isinstance(value, str):
            for cid, _ in TERM.findall(value):
                check(cid in concepts or cid in references, f"未知概念引用: {cid}")
    walk(pages)
    check(len(bets) <= 1, f'先猜后看整份讲解最多一次：{bets}')
    validate_models(guide, model_uses, check)
    if errors:
        raise ValueError("\n".join(errors))
    return guide


def e(value):
    return html.escape(str(value), quote=True)


def render(guide, out):
    validate(guide)
    out.mkdir(parents=True, exist_ok=True)
    for asset in ("guide.css", "guide.js", "navigation.js", "lecture-adapters.js", "lecture.js"):
        shutil.copyfile(ROOT / "assets" / asset, out / asset)
    if guide.get('models'):
        (out / 'models').mkdir(exist_ok=True)
        for name, rel in guide['models'].items():
            shutil.copyfile(GUIDE_DIR / rel, out / 'models' / f'{name}.js')
    pages = {p['id']: p for p in guide['pages']}
    line, line_groups = mainline(guide)
    all_screens = {(p['id'], s['id']): s for p in guide['pages'] for s in screens(p)}
    concepts = {cid: {**c, 'title': all_screens[c['page'], c['screen']]['title'],
                         'description': all_screens[c['page'], c['screen']]['evidence'][0]['quote'],
                         'component': all_screens[c['page'], c['screen']]['component']}
                for cid, c in guide['concepts'].items()}
    references = {**{cid:{**c,'kind':'concept'} for cid,c in concepts.items()}, **guide.get('references', {})}
    # 深入入口：一组主线页挂在组外的每一页（组的第一页总挂在组外），那一页都给出一个入口，
    # 指向组里挂在它下面的第一页。放在已经链到这页的那一屏；没有这样的屏就放在最后一屏。
    deep_entries = {}
    for i, g in enumerate(line_groups[1:], 1):
        end = line.index(line_groups[i+1]['start']) if i + 1 < len(line_groups) else len(line)
        group = line[line.index(g['start']):end]
        outside = {}
        for x in group:
            parent = pages[x].get('parent')
            if parent in pages and parent != 'index' and parent not in group:
                outside.setdefault(parent, x)
        for parent, target in outside.items():
            page = pages[target]
            parent_screens = screens(pages[parent])
            # 页里的组件已经直接链到这页开头（行内术语之外），那里就是深入入口，不再重复
            first_screen = screens(page)[0]['id']
            plain = re.sub(r'\[\[[^\]]*\]\]', '', json.dumps(parent_screens, ensure_ascii=False))
            if f'"page": "{target}", "screen": "{first_screen}"' in plain or any(
                    c.get('page') == target and c.get('screen') == first_screen and f'"{rid}"' in plain
                    for rid, c in guide.get('references', {}).items()):
                continue
            linked = [x['id'] for x in parent_screens
                      if any(references.get(r, {}).get('page') == target for r in re.findall(r'\[\[([^|\]]+)\|', json.dumps(x, ensure_ascii=False)))]
            where = linked[0] if linked else parent_screens[-1]['id']
            if target == g['start']:
                # 概括这组页面讲什么：列出这组里挂在入口页下的页；只有第一页挂着时，列第一页下的页；
                # 第一页下也没有（按页定上级，其余页挂在别处）时，按读的顺序列前几页（都不含回顾页）
                heads = [x for x in group[:-1] if pages[x].get('parent') == parent]
                if len(heads) < 2:
                    heads = [x for x in group[:-1] if pages[x].get('parent') == target] or group[:-1][:4] or [target]
                title, outline = g['label'], ' · '.join(pages[x]['title'] for x in heads)
            else:
                # 组里其余页单独挂在组外时，入口写页名，概括列它下面的页，并注明属于哪组
                kids = [pages[x]['title'] for x in group if pages[x].get('parent') == target]
                title, outline = page['title'], ' · '.join([g['label'], *kids])
            html = f'''<a class="deep-entry" href="{target}.html#{first_screen}"><span class="deep-entry-kicker">深入</span><b>{e(title)}</b><span class="deep-entry-summary">{e(outline)}</span><span class="deep-entry-count">{end - line.index(target)} 页 <span aria-hidden="true">↘</span></span></a>'''
            deep_entries.setdefault((parent, where), []).append(html)
    mentions = {mention: cid for cid, c in references.items() for mention in [c['label'], *c.get('mentions', [])]}
    def word_pattern(value):
        return (r'(?<![A-Za-z0-9_])' if value[0].isascii() and value[0].isalnum() else '') + re.escape(value) + (r'(?![A-Za-z0-9_])' if value[-1].isascii() and value[-1].isalnum() else '')
    # 没有任何术语时用永不匹配的模式，空模式会在每个位置匹配到空串
    mention_pattern = re.compile('|'.join(word_pattern(v) for v in sorted(mentions, key=len, reverse=True)) or '(?!)')
    def term_link(cid, label):
        c = references[cid]
        focus = '?focus='+c['focus'] if c.get('focus') else ''
        attributes = f'data-concept="{cid}" aria-describedby="concept-preview"' if c['kind']=='concept' else f'title="{"部件" if c["kind"]=="component" else "能力"}：{e(c["label"])}"'
        return f'<a class="term" data-reference="{cid}" data-reference-kind="{c["kind"]}" {attributes} href="{c["page"]}.html{focus}#{c["screen"]}">{e(label)}</a>'
    # 同一段文字里，一个术语只在第一次出现时自动链接；术语所在的规范屏不链接它自己（seen 预先放入）
    def auto_terms(text, seen):
        result, last = [], 0
        for match in mention_pattern.finditer(text):
            cid = mentions[match[0]]
            if cid in seen: continue
            seen.add(cid)
            result.extend([e(text[last:match.start()]), term_link(cid, match[0])])
            last = match.end()
        return ''.join(result) + e(text[last:])
    def rich(text, seen=None):
        seen = set() if seen is None else seen
        result, last = [], 0
        for match in TERM.finditer(text):
            result.append(auto_terms(text[last:match.start()], seen))
            cid, label = match.groups(); c = references[cid]
            result.append(term_link(cid, label or c['label']))
            seen.add(cid)
            last = match.end()
        result.append(auto_terms(text[last:], seen))
        return ''.join(result)
    def own_terms(page_id, screen_id):
        return {cid for cid, c in references.items() if c.get('page') == page_id and c.get('screen') == screen_id}
    def first(p):
        return 'home' if p['kind'] == 'home' else screens(p)[0]['id']
    def description(screen, seen):
        text = screen['description']
        claims = sorted(screen['evidence'], key=lambda c: text.index(c['quote']))
        result, last = [], 0
        for claim in claims:
            start = text.index(claim['quote'])
            result.append(rich(text[last:start], seen))
            result.append(f'<span data-claim-id="{e(claim["id"])}">{rich(claim["quote"], seen)}</span>')
            last = start + len(claim['quote'])
        result.append(rich(text[last:], seen))
        return ''.join(result)
    for pid, page in pages.items():
        ss = screens(page); is_home = page['kind'] == 'home'
        breadcrumb = []; current = page
        while current:
            breadcrumb.insert(0, current)
            current = pages.get(current.get('parent'))
        crumbs = '<span class="path-connector" aria-hidden="true"></span>'.join(
            f'<span aria-current="page">{e(p["title"])}</span>' if p['id'] == pid
            else f'<a href="{p["id"]}.html#{first(p)}">{e(p["title"])}</a>' for p in breadcrumb)
        nav = ''.join(f'<a class="screen-nav" href="#{s["id"]}" data-screen="{s["id"]}" {"aria-current=location" if i == 0 else ""}>{e(s["nav"])}</a>' for i, s in enumerate(ss))
        if guide.get('organization') == 'book' and len(page.get('storylines', [])) > 1:
            # 按书组织：屏导航按故事线分组，组名是书里的标题
            nav, i = '', 0
            for story in page['storylines']:
                if len(story['screens']) == 1:
                    # 只有一屏的故事线：组名就是这一屏的导航名，不再重复列出
                    s = story['screens'][0]
                    nav += f'<a class="screen-nav screen-nav-solo" href="#{s["id"]}" data-screen="{s["id"]}" {"aria-current=location" if i == 0 else ""}>{e(story["subject"])}</a>'
                    i += 1
                    continue
                nav += f'<span class="screen-nav-group">{e(story["subject"])}</span>'
                for s in story['screens']:
                    nav += f'<a class="screen-nav" href="#{s["id"]}" data-screen="{s["id"]}" {"aria-current=location" if i == 0 else ""}>{e(s["nav"])}</a>'
                    i += 1
        chapters = []
        for count, s in enumerate(ss):
            action = ''
            if s.get('link'):
                link = s['link']; target = link['target']
                action = f'<a class="primary-link" data-page-link href="{target["page"]}.html#{target["screen"]}">{e(link["label"])}</a>'
            controls = ''
            nxt = page.get('next') if count + 1 == len(ss) else None
            onward = f'''<div class="page-next"><p>{rich(nxt['bridge'])}</p><a class="page-next-link" data-page-link data-line="next" href="{nxt['target']['page']}.html#{nxt['target']['screen']}"><span class="page-next-kicker">下一页</span><span class="page-next-label">{e(nxt['label'])}</span><span aria-hidden="true">→</span></a></div>''' if nxt else ''
            deep = ''.join(deep_entries.get((pid, s['id']), []))
            if deep:
                deep = f'<div class="deep-entries">{deep}</div>'
            if (onward or deep) and len(ss) == 1:
                controls = f'<div class="screen-foot">{deep}{onward}</div>'
            if len(ss) > 1:
                previous = f'<a class="previous-screen" href="#{ss[count-1]["id"]}" aria-label="上一屏">↑</a>' if count else '<button disabled aria-label="上一屏">↑</button>'
                following = f'<a class="next-screen" href="#{ss[count+1]["id"]}" aria-label="下一屏">↓</a>' if count + 1 < len(ss) else '<button disabled aria-label="下一屏">↓</button>'
                controls = f'<div class="screen-foot">{deep}{onward}<div class="screen-controls">{previous}{following}</div></div>'
            chapters.append(f'''<section class="screen" id="{s['id']}" aria-labelledby="title-{s['id']}" {"hidden" if count else ""}>
              <div class="screen-content" tabindex="0" aria-label="本屏内容"><div class="screen-heading"><div><div class="screen-title-row"><h1 id="title-{s['id']}">{rich(s['title'], own_terms(pid, s['id']))}</h1></div><p class="description">{description(s, own_terms(pid, s['id']))}</p></div>{action}</div>
              <div class="component" data-component="{e(s['component']['type'])}" data-id="{s['id']}"></div></div>{controls}</section>''')
        if is_home:
            cards = []
            entries = home_entries(page)
            if guide.get('organization') == 'book' and len(entries) == 1 and not entries[0].get('items'):
                start = entries[0]; target = start['target']
                chapters.append(f'''<section class="screen home-view home-start-view" id="home" aria-labelledby="home-title"><div class="screen-content" tabindex="0" aria-label="开场"><div class="home-intro"><h1 id="home-title">{e(page['title'])}</h1>{''.join(f'<p>{rich(x)}</p>' for x in page['home_intro'].split(chr(10)))}</div><nav class="home-start component" data-component="page-entries" aria-label="开始阅读"><a class="page-next-link" data-page-link href="{target['page']}.html#{target['screen']}">{e(start['title'])}<span aria-hidden="true">→</span></a><span>{rich(start['description'])}</span></nav></div></section>''')
                entries = None
            for entry in entries or []:
                target = entry['target']
                items = ''.join(f'''<li><a data-page-link href="{i['target']['page']}.html#{i['target']['screen']}">{e(i['label'])}</a></li>''' for i in entry.get('items', []))
                cards.append(f'''<div class="home-entry" data-entry-kind="book">{'' if items else '<div class="entry-illustration" aria-hidden="true"><i></i><i></i><i></i></div>'}<a class="card-destination" data-page-link href="{target['page']}.html#{target['screen']}"><h2>{e(entry['title'])}</h2></a><span class="entry-description">{rich(entry['description'])}</span>{f'<ol class="entry-items">{items}</ol>' if items else ''}</div>''')
            if entries is not None:
                chapters.append(f'''<section class="screen home-view" id="home" aria-labelledby="home-title"><div class="screen-content" tabindex="0" aria-label="首页入口"><div class="home-intro"><h1 id="home-title">{e(page['title'])}</h1><p>{e(page['home_intro'])}</p></div><nav class="home-entries component" data-component="page-entries" aria-label="首页讲解入口">{''.join(cards)}</nav></div></section>''')
        metadata = [{'id':p['id'], 'title':p['title'], 'summary':p.get('summary',p['title']), 'parent':p.get('parent'), 'first':first(p), 'links':page_links(p, guide.get('references', {})), 'screens':['home'] if p['kind']=='home' else [s['id'] for s in screens(p)], 'screenLabels':{'home':p['title']} if p['kind']=='home' else {s['id']:s['nav'] for s in screens(p)}} for p in pages.values()]
        schema = card_schema()
        page_models = sorted({s['component']['model'] for s in ss if s['component'].get('machine') in MODEL_MACHINES})
        payload = json.dumps({'guide':guide['title'], 'page':page, 'pages':metadata, 'mainline':{'pages':line, 'groups':line_groups}, 'mapPage':guide.get('map_page'), 'mindMap':guide.get('mind_map') if pid == (guide.get('mind_map') or {}).get('page') else None, 'concepts':concepts, 'references':references, 'sources':guide['sources'], 'knowledge':guide['knowledge'], 'cardTypes':{t['id']:t for t in schema['card_types']}, 'sceneClasses':sorted(SCENE_CLASSES) if page_models else None}, ensure_ascii=False).replace('<', '\\u003c')
        rail = ''
        if line:
            spans = []
            for i, g in enumerate(line_groups):
                end = line.index(line_groups[i+1]['start']) if i + 1 < len(line_groups) else len(line)
                dots = ''.join(f'''<a class="mainline-dot {'here' if x == pid else 'unread'}" href="{x}.html#{first(pages[x])}" title="{e(pages[x]['title'])}" aria-label="{e(pages[x]['title'])}"{' aria-current="page"' if x == pid else ''}></a>''' for x in line[line.index(g['start']):end])
                spans.append(f'<span class="mainline-group{" current" if pid in line[line.index(g["start"]):end] else ""}" title="{e(g["label"])}"><span class="mainline-group-label">{e(g["label"])}</span><span class="mainline-dots">{dots}</span></span>')
            status = f'主线第 {line.index(pid)+1} / {len(line)} 页' if pid in line else ''
            rail = f'<nav class="mainline-rail" aria-label="主线进度"><div class="mainline-groups">{"".join(spans)}</div><span class="mainline-status">{status}</span></nav>'
        map_page = guide.get('map_page')
        map_link = f'<a class="overview-map-entry" data-page-link href="{map_page}.html#{first(pages[map_page])}" '+('aria-current="page"' if pid==map_page else '')+'>讲解纵览</a>' if map_page else ''
        mind_page = (guide.get('mind_map') or {}).get('page')
        if mind_page:
            map_link = f'<a class="overview-map-entry" data-page-link href="{mind_page}.html#{first(pages[mind_page])}" '+('aria-current="page"' if pid==mind_page else '')+'>知识导图</a>' + map_link
        document = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{e(page['subtitle'])}"><title>{e(page['title'])} · {e(guide['name'])}</title><link rel="icon" href="data:,"><link rel="stylesheet" href="guide.css"><script src="navigation.js"></script><script defer src="lecture-adapters.js"></script><script defer src="lecture.js"></script>{''.join(f'<script defer src="models/{m}.js"></script>' for m in page_models)}<script defer src="guide.js"></script></head>
<body data-page="{pid}" class="{'has-screen-nav' if len(ss)>1 else ''}{' has-mainline' if line else ''}"><a class="skip-link" href="#main">跳到正文</a>
<header class="topbar"><div class="topbar-row"><a class="brand" href="index.html#home" aria-label="{e(guide['name'])} 首页"><span class="brand-mark" aria-hidden="true"></span><span>{e(guide['name'])}</span></a><div class="page-history" role="group" aria-label="页面跳转历史"><button class="page-back" aria-label="后退一页" title="后退一页" disabled>←</button><button class="page-forward" aria-label="前进一页" title="前进一页" disabled>→</button></div><nav class="page-breadcrumbs" aria-label="页导航">{crumbs}</nav>{map_link}{'<button class="evidence-button">依据</button>' if not is_home and any(s.get('evidence') for s in ss) else ''}<button class="theme-toggle" type="button" title="暗色 / 暖纸" aria-label="切换暗色与暖纸主题" aria-pressed="false">☀</button></div>{rail}</header>
<div class="reading-layout">{f'<nav class="screen-breadcrumbs" aria-label="屏导航">{nav}</nav>' if len(ss)>1 else ''}<main id="main" aria-label="{e(page['title'])}">{''.join(chapters)}</main></div>
<div class="concept-preview" id="concept-preview" role="tooltip" hidden></div>
<dialog class="evidence-dialog" aria-labelledby="evidence-title"><div class="dialog-heading"><h2 id="evidence-title">实现与依据</h2><label class="evidence-screen-label">内容屏<select class="evidence-screen"></select></label><button class="icon-button close-evidence" aria-label="关闭依据">×</button></div><div class="evidence-content"></div></dialog>
<noscript><p class="noscript">请启用 JavaScript 显示交互组件。</p></noscript>
<script id="guide-data" type="application/json">{payload}</script></body></html>'''
        (out / f'{pid}.html').write_text(document, encoding='utf-8')
    total = len(all_screens) + sum(p['kind']=='home' for p in pages.values())
    print(f"已生成 {len(pages)} 页 / {total} 屏（含单屏首页） → {out.resolve()}")


def outline(guide):
    """已生成内容的提纲：页（上级、下一页）、屏（组件类型）与术语规范屏，供新环节定挂靠和横向链接。"""
    pages = {p['id']: p for p in guide['pages']}
    line, groups = mainline(guide)
    starts = {g['start']: g['label'] for g in groups}
    order = line + [p for p in pages if p not in line]
    canon = {}
    for cid, c in guide.get('concepts', {}).items():
        canon.setdefault((c.get('page'), c.get('screen')), []).append(f"术语 {cid}「{c.get('label')}」")
    for rid, r in guide.get('references', {}).items():
        canon.setdefault((r.get('page'), r.get('screen')), []).append(f"引用 {rid}「{r.get('label')}」（{r.get('kind')}）")
    out = []
    for pid in order:
        p = pages[pid]
        if pid in starts: out.append(f"== 主线分组：{starts[pid]} ==")
        nxt = (p.get('next') or {}).get('target', {}).get('page')
        out.append(f"{pid}「{p.get('title')}」 上级={p.get('parent') or '-'} 下一页={nxt or '-'}{' （不在主线上）' if line and pid not in line else ''}")
        for s in screens(p):
            marks = '；'.join(canon.get((pid, s['id']), []))
            out.append(f"  #{s['id']} [{s['component'].get('type')}{':' + s['component']['machine'] if s['component'].get('machine') else ''}] {s.get('title', '')}{'  ← ' + marks if marks else ''}")
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--outline', action='store_true', help='只打印页、屏和术语规范屏，供新环节定挂靠；不生成网页')
    parser.add_argument('--cards', type=Path, help='知识卡类型字典（默认 templates/cards.json；接外部知识平台时换成平台的字典）')
    parser.add_argument('--source-root', type=Path, help='代码卡 provenance.file 的相对根目录（默认是原稿所在目录）')
    args = parser.parse_args()
    try:
        guide = json.loads(args.source.read_text(encoding='utf-8'))
        global CARDS, SOURCE_ROOT, GUIDE_DIR
        CARDS = args.cards or CARDS
        SOURCE_ROOT = args.source_root or args.source.resolve().parent
        GUIDE_DIR = args.source.resolve().parent
        validate(guide)
        if args.outline:
            if args.out:
                print(f'--outline 只打印提纲，不生成网页；生成请去掉 --outline', file=sys.stderr)
            print(outline(guide))
        elif args.check:
            print('原稿校验通过')
        else:
            if not args.out:
                parser.error('渲染时需要 --out')
            render(guide, args.out)
    except (ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f'原稿校验失败：{exc}\n')


if __name__ == '__main__':
    main()
