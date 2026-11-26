"""场景组件：把数据统一画成场景（DESIGN.md「交互的来历 · 场景组件」）。

五种反复出现的图——泳道时间线、分组摆放板、挂接图、对象关系图、消息时序图——在原稿里只写数据，
这里按数据算出布局，生成场景 SVG 与步骤或状态，交给运行时现有的场景机制（步进、切换、涟漪、检视）。
check() 返回数据错误（中文），compile() 返回 type 为 scene 的组件。只用标准库。
"""
from html import escape

FIGURES = {'lane-timeline', 'placement-board', 'attachment-map', 'object-graph', 'message-sequence'}
TONES = {'ok': 'sc-ok', 'wait': 'sc-warn', 'bad': 'sc-bad', 'act': 'sc-core', 'idle': 'sc-muted'}
TEXT_TONE = {'ok': 'sc-t-ok', 'wait': 'sc-t-wait', 'bad': 'sc-t-bad', 'act': 'sc-t-act', 'idle': 'sc-t-idle'}
RELATIONS = {'select': ('选中', 'sc-rel-select'), 'owner': ('属主', 'sc-rel-owner'), 'ref': ('引用', 'sc-rel-ref'),
             'bind': ('绑定', 'sc-rel-bind'), 'create': ('创建', 'sc-rel-create')}
W = 660


# ---------------------------------------------------------------- SVG 小工具
def _a(attrs):
    out = []
    for k, v in attrs.items():
        if v is None or v is False:
            continue
        k = {'cls': 'class'}.get(k, k).replace('_', '-')
        out.append(f' {k}="{escape(str(v))}"')
    return ''.join(out)


def g(*children, **a): return f'<g{_a(a)}>' + ''.join(c for c in children if c) + '</g>'
def rect(x, y, w, h, cls, rx=8, **a): return f'<rect{_a(dict(cls=cls, x=_n(x), y=_n(y), width=_n(w), height=_n(h), rx=rx, **a))}/>'
# 六档字号（references/design.md）：场景里只用 12、14、16、20 四档；旧写法的 13、19、22 就近归档
SCALE = {11: 12, 12: 12, 13: 14, 14: 14, 15: 16, 16: 16, 17: 16, 19: 20, 20: 20, 22: 20}
def step(size): return SCALE.get(size, size)
def text(x, y, s, cls='sc-text', anchor='start', font_size=None, **a):
    # 字号用样式类给：sc-text、sc-sub 的 CSS 字号会盖过 font-size 属性
    if font_size: cls += f' sc-fs{step(font_size)}'
    tip = title(s.full) if isinstance(s, Cut) else ''  # 截断的文字悬停看全文
    return f'<text{_a(dict(cls=cls, x=_n(x), y=_n(y), text_anchor=anchor, **a))}>{tip}{escape(str(s))}</text>'
def path(d, cls, arrow='sc-arrow', **a): return f'<path{_a(dict(cls=cls, d=d, marker_end=f"url(#{arrow})" if arrow else None, **a))}/>'
def title(s): return f'<title>{escape(str(s))}</title>'
def _n(v): return round(v, 1) if isinstance(v, float) else v


def width(s, size=13, mono=False):
    """估算文字宽度：汉字按一个字号，其余按约 0.56 个字号（等宽 0.6）。字号先归到六档。"""
    size = step(size)
    return sum(size if ord(c) > 0x2e7f else size * (0.6 if mono else 0.56) for c in str(s))


class Cut(str):
    """被截断的文字，记着全文。"""
    full = ''


def fit(s, room, size=13, mono=False):
    s = full = str(s)
    if width(s, size, mono) <= room:
        return s
    while s and width(s + '…', size, mono) > room:
        s = s[:-1]
    if len(s) < 2:
        return ''
    out = Cut(s + '…')
    out.full = full
    return out


def only(steps, total):
    """在所有步骤都显示时不加属性，否则列出显示它的步骤。"""
    steps = sorted(set(steps))
    return None if steps == list(range(total)) else ' '.join(map(str, steps))


def runs(values):
    """把逐步的取值按相同值归并：{值: [步骤...]}，保持首次出现的顺序。"""
    out = {}
    for i, v in enumerate(values):
        out.setdefault(v, []).append(i)
    return out


def svg(w, h, label, *parts):
    return f'<svg viewBox="0 0 {_n(w)} {_n(h)}" role="img" aria-label="{escape(label)}">' + ''.join(p for p in parts if p) + '</svg>'


def _unique(items, key='id'):
    ids = [i.get(key) for i in items]
    return all(isinstance(i, str) and i for i in ids) and len(set(ids)) == len(ids)


def _steps_ok(steps, errors, at=False):
    if not (isinstance(steps, list) and len(steps) >= 2 and all(isinstance(s, dict) and s.get('label') and s.get('text') for s in steps)):
        errors.append('步进至少两步，每步有 label 与 text')


# ---------------------------------------------------------------- 泳道时间线
def check_lanes(c, errors):
    lanes, segs, steps = c.get('lanes', []), c.get('segments', []), c.get('steps', [])
    d = c.get('domain')
    if not (isinstance(d, list) and len(d) == 2 and all(isinstance(x, (int, float)) for x in d) and d[0] < d[1]):
        errors.append('泳道时间线需要时间范围 domain [起, 止]'); return
    if not (2 <= len(lanes) <= 6 and _unique(lanes) and all(l.get('label') for l in lanes)):
        errors.append('泳道时间线需要两到六条泳道，各有唯一 id 与 label；更多时拆屏')
    ids = {l.get('id') for l in lanes}
    if not (segs and _unique(segs)):
        errors.append('状态段需要唯一 id')
    for s in segs:
        if s.get('lane') not in ids: errors.append(f'状态段 {s.get("id")} 指向不存在的泳道')
        if s.get('state') not in TONES: errors.append(f'状态段 {s.get("id")} 的 state 只能是 {"、".join(TONES)}')
        if not (isinstance(s.get('from'), (int, float)) and isinstance(s.get('to'), (int, float)) and d[0] <= s['from'] < s['to'] <= d[1]):
            errors.append(f'状态段 {s.get("id")} 的 from、to 要在时间范围内且 from < to')
        if not s.get('label'): errors.append(f'状态段 {s.get("id")} 需要 label')
    for lane in ids:
        own = sorted((s['from'], s['to']) for s in segs if s.get('lane') == lane and isinstance(s.get('from'), (int, float)) and isinstance(s.get('to'), (int, float)))
        if any(own[i][1] > own[i + 1][0] for i in range(len(own) - 1)): errors.append(f'泳道 {lane} 的状态段互相重叠')
    seg_ids = {s.get('id') for s in segs}
    for k in c.get('links', []):
        if k.get('from') not in seg_ids or k.get('to') not in seg_ids: errors.append('因果连线要连接已有的状态段')
    _steps_ok(steps, errors)
    ats = [s.get('at') for s in steps]
    if not all(isinstance(a, (int, float)) and d[0] < a <= d[1] for a in ats) or ats != sorted(ats):
        errors.append('每一步要有递增的时刻 at，落在时间范围内')


def compile_lanes(c):
    lanes, segs, steps, links = c['lanes'], c['segments'], c['steps'], c.get('links', [])
    d0, d1 = c['domain']
    n = len(steps)
    label_w = min(150, max(84, max(max(width(l['label'], 14), width(l.get('sub', ''), 12)) for l in lanes) + 14))
    left, right, top, lane_h, bar_h = label_w + 6, W - 12, 26, 48, 32
    x = lambda t: left + (t - d0) / (d1 - d0) * (right - left)
    row = {l['id']: i for i, l in enumerate(lanes)}
    y = lambda lane: top + row[lane] * lane_h + (lane_h - bar_h) / 2
    axis = top + len(lanes) * lane_h + 4
    parts = []
    # 骨架：泳道名、分隔线、刻度
    for i, l in enumerate(lanes):
        cy = top + i * lane_h + lane_h / 2
        parts.append(text(4, cy + (-2 if l.get('sub') else 5), fit(l['label'], label_w - 4, 14), 'sc-text', font_size=14))
        if l.get('sub'):
            parts.append(text(4, cy + 15, fit(l['sub'], label_w - 4, 12), 'sc-sub', font_size=12))
        parts.append(f'<line class="sc-lane" x1="{left}" y1="{_n(top + (i + 1) * lane_h)}" x2="{right}" y2="{_n(top + (i + 1) * lane_h)}"/>')
    ticks = c.get('ticks')
    if ticks is None:
        span = d1 - d0
        stepv = next(s for s in (1, 2, 5, 10, 20, 30, 50, 60, 100, 120, 300, 600, 1000, 10 ** 9) if span / s <= 12)
        first = -(-d0 // stepv) * stepv
        ticks = [{'at': first + i * stepv, 'label': str(first + i * stepv)} for i in range(int((d1 - first) // stepv) + 1)]
    for t in ticks:
        parts.append(f'<line class="sc-tick" x1="{_n(x(t["at"]))}" y1="{top}" x2="{_n(x(t["at"]))}" y2="{_n(axis)}"/>')
        parts.append(text(x(t['at']), axis + 16, t.get('label', ''), 'sc-sub', 'middle', font_size=12))
    if c.get('unit'):
        parts.append(text(4, axis + 16, fit(c['unit'], label_w, 12), 'sc-sub', font_size=12))
    # 状态段：到游标为止的部分随步骤长出
    for s in segs:
        shown = [min(s['to'], st['at']) if s['from'] < st['at'] else None for st in steps]
        for end, idx in runs(shown).items():
            if end is None:
                continue
            w = x(end) - x(s['from'])
            full = end == s['to']
            attrs = {'data_s': str(idx[0])} if full else {'data_only': only(idx, n)}
            if full and idx != list(range(idx[0], n)):
                attrs = {'data_only': only(idx, n)}
            label = fit(s['label'], w - 12, 13)
            ty = y(s['lane']) + bar_h / 2 + 5
            inside = text(x(s['from']) + 7, ty, label, TEXT_TONE[s['state']], font_size=13) if label else ''
            labels = [inside]
            if label != s['label']:
                # 片段太窄放不下标签：后面空着的那几步，标签放在片段后面
                def free(i):
                    nxt = [x(o['from']) for o in segs if o['lane'] == s['lane'] and o is not s
                           and o['from'] >= end and o['from'] < steps[i]['at']]
                    return x(end) + 6 + width(s['label'], 13) <= min(nxt + [W - 4])
                out = [i for i in idx if free(i)]
                if out:
                    rest = [i for i in idx if i not in out]
                    labels = [text(x(end) + 6, ty, s['label'], TEXT_TONE[s['state']], font_size=13,
                                   data_only=None if not rest else ' '.join(map(str, out)))]
                    if rest and inside:
                        labels.append(text(x(s['from']) + 7, ty, label, TEXT_TONE[s['state']], font_size=13,
                                           data_only=' '.join(map(str, rest))))
            parts.append(g(title(s['label']), rect(x(s['from']) + 1, y(s['lane']), max(w - 2, 2), bar_h, TONES[s['state']], 6),
                           *labels, **attrs))
    # 因果连线：在目标段出现的那一步描画，之后保持
    by = {s['id']: s for s in segs}
    for k in links:
        a, b = by[k['from']], by[k['to']]
        first = next((i for i, st in enumerate(steps) if b['from'] < st['at']), None)
        if first is None:
            continue
        xt = x(b['from']) + 8
        xs = min(max(xt - 14, x(a['from']) + 6), x(a['to']) - 6)
        down = row[a['lane']] < row[b['lane']]
        ys = y(a['lane']) + (bar_h if down else 0)
        ye = y(b['lane']) + (0 if down else bar_h)
        mid = (ys + ye) / 2
        dpath = f'M{_n(xs)} {_n(ys)} C {_n(xs)} {_n(mid)}, {_n(xt)} {_n(mid)}, {_n(xt)} {_n(ye)}'
        parts.append(path(dpath, 'sc-hot-line', 'sc-arrow-hot', data_only=str(first)))
        if first + 1 < n:
            parts.append(path(dpath, 'sc-line', data_s=str(first + 1)))
    # 时间游标
    for i, st in enumerate(steps):
        cx = x(st['at'])
        tag = st.get('cursor', f'{st["at"]:g}')
        tw = width(tag, 12) + 14
        parts.append(g(f'<line class="sc-cursor" x1="{_n(cx)}" y1="{top - 6}" x2="{_n(cx)}" y2="{_n(axis)}"/>',
                       rect(min(max(cx - tw / 2, left), right - tw), 2, tw, 20, 'sc-cursor-tag', 10),
                       text(min(max(cx, left + tw / 2), right - tw / 2), 16, tag, 'sc-cursor-text', 'middle', font_size=12), data_only=str(i)))
    h = axis + 26
    return {'machine': 'step', 'svg': svg(W, h, c['argues'], *parts),
            'steps': [{k: v for k, v in st.items() if k in ('label', 'text', 'ask')} for st in steps]}


# ---------------------------------------------------------------- 分组摆放板
EMPTY = '-'   # 简码里的空位：保持后面成员的位置不变


def _board_steps(c, errors=None):
    """展开成员简码并补回路条的 have，返回新的步骤列表，不改原数据。

    简码：步骤里的 place 给出每个分组的一串字符（字典 {分组: 串}，或按分组顺序用 | 隔开的一个串），
    每个字符是一个成员，字符经板级 codes 映射到状态，- 是空位。成员 id 是分组 id 加位置序号（a1、a2），
    所以同一位置跨步稳定；名字来自板级（或步骤级）names {分组: [按位置的名字]}；备注来自 notes {成员 id: 文字}。
    回路条没写 have 时：动作步取上一步还在的（非终止中）成员数，也就是这一轮开始时观察到的数；
    其余步取本步的非终止中成员数。states[x].live 为 False 的状态（终止中）不算在内。"""
    err = errors.append if errors is not None else (lambda _: None)
    gids = [x.get('id') for x in c.get('groups', [])]
    codes, states = c.get('codes') or {}, c.get('states') or {}
    out = []
    for i, st in enumerate(c.get('steps', [])):
        if not isinstance(st, dict):
            out.append(st)
            continue
        st = dict(st)
        place = st.get('place')
        if place is not None:
            if 'members' in st: err(f'第 {i + 1} 步不能同时写 place 与 members')
            if isinstance(place, str):
                parts = place.split('|')
                if len(parts) != len(gids): err(f'第 {i + 1} 步的 place 要按分组顺序写 {len(gids)} 段，用 | 隔开')
                place = dict(zip(gids, parts))
            if not isinstance(place, dict) or not set(place) <= set(gids):
                err(f'第 {i + 1} 步的 place 指向不存在的分组')
                place = {}
            names = {**(c.get('names') or {}), **(st.get('names') or {})}
            notes = {**(c.get('notes') or {}), **(st.get('notes') or {})}
            members = []
            for gid in gids:
                for k, ch in enumerate(place.get(gid) or ''):
                    if ch == EMPTY: continue
                    mid = f'{gid}{k + 1}'
                    if ch not in codes:
                        err(f'第 {i + 1} 步的简码 {ch} 没有在 codes 里定义')
                        continue
                    group_names = names.get(gid) or []
                    if k >= len(group_names) or not group_names[k]:
                        err(f'第 {i + 1} 步的成员 {mid} 没有名字：names 里分组 {gid} 要给第 {k + 1} 个')
                        continue
                    members.append({'id': mid, 'label': group_names[k], 'group': gid, 'state': codes[ch],
                                    **({'note': notes[mid]} if notes.get(mid) else {})})
            st['members'] = members
        out.append(st)
    def live(st):
        return sum(1 for m in st.get('members', []) if (states.get(m.get('state')) or {}).get('live', True))
    for i, st in enumerate(out):
        lp = st.get('loop') if isinstance(st, dict) else None
        if isinstance(lp, dict) and 'have' not in lp:
            src = out[i - 1] if lp.get('phase') == 'act' and i > 0 else st
            out[i] = {**st, 'loop': {**lp, 'have': live(src)}}
    return out


def _check_budget(c, steps, errors):
    """给了 budget {replicas, surge, unavailable} 时，核对每一步的合计与可用数：
    合计 = 非终止中的成员数，不得超过 replicas + surge（surge 省略为 0）；
    可用数 = states 里标了 available 的成员数，不得低于 replicas − unavailable（省略 unavailable 则不查）。
    含 fault 状态（探针失败等外部故障）的步骤不查可用下限，因为那不是控制器的动作。"""
    b, states = c.get('budget'), c.get('states') or {}
    if b is None: return
    if not (isinstance(b, dict) and isinstance(b.get('replicas'), int) and isinstance(b.get('surge', 0), int) and isinstance(b.get('unavailable', 0), int)):
        errors.append('budget 需要整数 replicas，可带 surge、unavailable')
        return
    for i, st in enumerate(steps):
        ms = st.get('members', []) if isinstance(st, dict) else []
        flags = [states.get(m.get('state')) or {} for m in ms]
        total = sum(1 for f in flags if f.get('live', True))
        if total > b['replicas'] + b.get('surge', 0):
            errors.append(f'第 {i + 1} 步的合计 {total} 超过 replicas + surge = {b["replicas"] + b.get("surge", 0)}')
        if 'unavailable' in b and not any(f.get('fault') for f in flags):
            available = sum(1 for f in flags if f.get('available'))
            if available < b['replicas'] - b['unavailable']:
                errors.append(f'第 {i + 1} 步的可用数 {available} 低于 replicas − unavailable = {b["replicas"] - b["unavailable"]}')


def check_board(c, errors):
    groups, states = c.get('groups', []), c.get('states', {})
    if not (1 <= len(groups) <= 4 and _unique(groups) and all(x.get('label') for x in groups)):
        errors.append('分组摆放板需要一到四个分组，各有唯一 id 与 label；更多时拆屏')
    if not (isinstance(states, dict) and states and all(isinstance(v, dict) and v.get('label') and v.get('tone') in TONES for v in states.values())):
        errors.append(f'成员状态 states 需要 label 与 tone（{"、".join(TONES)}）')
    _steps_ok(c.get('steps', []), errors)
    steps = [s for s in _board_steps(c, errors) if isinstance(s, dict)]
    gids = {x.get('id') for x in groups}
    for i, st in enumerate(steps):
        ms = st.get('members', [])
        if not _unique(ms): errors.append(f'第 {i + 1} 步的成员需要唯一 id')
        for m in ms:
            if m.get('group') not in gids: errors.append(f'第 {i + 1} 步的成员 {m.get("id")} 指向不存在的分组')
            if m.get('state') not in states: errors.append(f'第 {i + 1} 步的成员 {m.get("id")} 用了未定义的状态')
            if not m.get('label'): errors.append(f'第 {i + 1} 步的成员 {m.get("id")} 需要 label')
        for gid, v in (st.get('groups') or {}).items():
            if gid not in gids or v.get('tone', 'ok') not in TONES: errors.append(f'第 {i + 1} 步给不存在的分组或未知色调标了状态')
        if c.get('loop'):
            lp = st.get('loop')
            if not (isinstance(lp, dict) and isinstance(lp.get('want'), int) and isinstance(lp.get('have'), int) and lp.get('phase') in ('observe', 'compare', 'act', 'done')):
                errors.append(f'第 {i + 1} 步的回路条需要 want、phase（observe、compare、act、done），have 可省略')
    _check_budget(c, steps, errors)


PHASES = [('observe', '观察'), ('compare', '比较'), ('act', '动作')]


def compile_board(c):
    groups, steps, states = c['groups'], _board_steps(c), c['states']
    n, gap = len(steps), 12
    gw = (W - gap * (len(groups) - 1)) / len(groups)
    cols = max(1, int((gw - 16 + 8) // (96 + 8)))
    mw, mh = (gw - 16 - 8 * (cols - 1)) / cols, 44
    rows = max(1, max(-(-sum(m['group'] == gr['id'] for m in st['members']) // cols) for st in steps for gr in groups))
    top = 76 if c.get('loop') else 0
    gh = 44 + rows * (mh + 8) + 4
    parts = []
    if c.get('loop'):
        names = c['loop'] if isinstance(c['loop'], dict) else {}
        parts.append(rect(0, 0, W, 60, 'sc-box', 12))
        want_name, have_name = names.get('want', '期望'), names.get('have', '实际')
        # 两个数各占一列，列宽取名字和数字里较宽的，阶段药丸接在后面
        nums = [(s['loop']['want'], s['loop']['have']) for s in steps]
        w1 = max(width(want_name, 12), max(width(str(a), 22) for a, _ in nums))
        w2 = max(width(have_name, 12), max(width(str(b), 22) for _, b in nums))
        x2 = 14 + w1 + 34
        parts.append(text(14, 20, want_name, 'sc-t-idle', font_size=12))
        parts.append(text(x2, 20, have_name, 'sc-t-idle', font_size=12))
        for key, idx in runs([(s['loop']['want'], s['loop']['have'], s['loop']['phase'], s['loop'].get('action', '')) for s in steps]).items():
            want, have, phase, action = key
            same = want == have
            bits = [text(14, 48, want, 'sc-num', font_size=22), text(14 + w1 + 17, 46, '=' if same else '≠', 'sc-t-ok' if same else 'sc-t-wait', 'middle', font_size=19),
                    text(x2, 48, have, 'sc-num sc-t-ok' if same else 'sc-num sc-t-wait', font_size=22)]
            px = x2 + w2 + 24
            for k, label in PHASES:
                on = k == phase
                bits.append(rect(px, 18, 50, 24, 'sc-pill-on' if on else 'sc-pill', 12))
                bits.append(text(px + 25, 35, label, 'sc-pill-text-on' if on else 'sc-sub', 'middle', font_size=12))
                px += 56
            bits.append(text(px + 8, 35, fit(action, W - px - 20, 13), 'sc-text', font_size=13))
            parts.append(g(*bits, data_only=only(idx, n)))
    for gi, gr in enumerate(groups):
        gx = gi * (gw + gap)
        parts.append(rect(gx, top, gw, gh, 'sc-zone', 12))
        for tone, idx in runs([(s.get('groups') or {}).get(gr['id'], {}).get('tone') for s in steps]).items():
            if tone:
                parts.append(rect(gx, top, gw, gh, TONES[tone], 12, data_only=only(idx, n)))
        counts = runs([(sum(m['group'] == gr['id'] for m in s['members']), (s.get('groups') or {}).get(gr['id'], {}).get('note', '')) for s in steps])
        # 标题让出右侧计数实际占的宽度，而不是固定一半
        right = max(width(fit(note or f'{count} 个', gw * 0.45, 12), 12) for count, note in counts)
        head = fit(gr['label'], gw - 32 - right - (gw * 0.25 if gr.get('sub') else 0), 14)
        parts.append(text(gx + 12, top + 24, head, 'sc-text', font_size=14))
        if gr.get('sub'):
            parts.append(text(gx + 18 + width(head, 14), top + 24, fit(gr['sub'], gw * 0.25, 12), 'sc-sub', font_size=12))
        for key, idx in counts.items():
            count, note = key
            label = note or f'{count} 个'
            parts.append(text(gx + gw - 12, top + 24, fit(label, gw * 0.45, 12), TEXT_TONE.get((steps[idx[0]].get('groups') or {}).get(gr['id'], {}).get('tone'), 'sc-sub') if note else 'sc-sub', 'end', font_size=12, data_only=only(idx, n)))
    # 成员：同一位置、同一状态的连续步骤画成一个元素，变化时淡出淡入
    slots = {}
    for i, st in enumerate(steps):
        seen = {}
        for m in st['members']:
            k = seen.get(m['group'], 0)
            seen[m['group']] = k + 1
            slots.setdefault((m['id'], m['group'], k, m['state'], m['label'], m.get('note', '')), []).append(i)
    gidx = {gr['id']: i for i, gr in enumerate(groups)}
    for (mid, gid, k, state, label, note), idx in slots.items():
        mx = gidx[gid] * (gw + gap) + 8 + (k % cols) * (mw + 8)
        my = top + 40 + (k // cols) * (mh + 8)
        st = states[state]
        sub = note or st['label']
        parts.append(g(title(f'{label} · {sub}'),
                       rect(mx, my, mw, mh, TONES[st['tone']], 8, stroke_dasharray='5 4' if st.get('dashed') else None),
                       text(mx + 9, my + 19, fit(label, mw - 14, 13), 'sc-text', font_size=13),
                       text(mx + 9, my + 36, fit(sub, mw - 14, 12), TEXT_TONE[st['tone']], font_size=12),
                       data_only=only(idx, n)))
    return {'machine': 'step', 'svg': svg(W, top + gh + 2, c['argues'], *parts),
            'steps': [{k: v for k, v in st.items() if k in ('label', 'text', 'ask')} for st in steps]}


# ---------------------------------------------------------------- 挂接图
def _attach_steps(c):
    """挂接图也可以步进：steps 与 states 同形（另可带 ask），按下标作 key。"""
    if c.get('machine') == 'step':
        return {**c, 'states': [{**st, 'key': str(i)} for i, st in enumerate(c.get('steps') or [])]}
    return c


def check_attach(c, errors):
    if c.get('machine') not in (None, 'select', 'step'): errors.append('挂接图只用切换或步进')
    c = _attach_steps(c)
    members, resources, modes, states = c.get('members', []), c.get('resources', []), c.get('modes', {}), c.get('states', [])
    matrix = c.get('layout') == 'matrix'
    if c.get('layout') not in (None, 'lines', 'matrix'): errors.append('挂接图 layout 只能是 lines 或 matrix')
    if not (1 <= len(members) <= (6 if matrix else 4) and _unique(members) and all(m.get('label') for m in members)):
        errors.append('挂接图需要一到四个成员（矩阵最多六个），各有唯一 id 与 label')
    if not (1 <= len(resources) <= (6 if matrix else 5) and _unique(resources) and all(r.get('label') for r in resources)):
        errors.append('挂接图需要一到五项资源（矩阵最多六项），各有唯一 id 与 label')
    if not c.get('boundary'): errors.append('挂接图需要边界名 boundary')
    if not (isinstance(modes, dict) and modes and all(v.get('label') and v.get('tone') in TONES for v in modes.values())):
        errors.append('挂接方式 modes 需要 label 与 tone')
    if not (len(states) >= 2 and _unique(states, 'key') and all(s.get('label') and s.get('text') for s in states)):
        errors.append('挂接图至少两个场景，各有唯一 key、label 与 text')
    ids = {x.get('id') for x in members + resources}
    for s in states:
        for a in s.get('attach', []):
            if a.get('m') not in {m.get('id') for m in members} or a.get('r') not in {r.get('id') for r in resources} or a.get('mode') not in modes:
                errors.append(f'场景 {s.get("key")} 的挂接指向不存在的成员、资源或方式')
        if not set(s.get('show', [])) | set(s.get('faded', [])) | set(s.get('badges', {})) <= ids:
            errors.append(f'场景 {s.get("key")} 提到不存在的成员或资源')
    shapes = [(tuple(sorted(map(str, ((a.get('m'), a.get('r'), a.get('mode'), a.get('at')) for a in s.get('attach', []))))), tuple(s.get('show', [])), tuple(s.get('faded', [])), tuple(sorted((s.get('badges') or {}).items()))) for s in states]
    if len(set(shapes)) != len(shapes): errors.append('每个场景都要改变图：有两个场景的挂接完全相同')


def _node(x, y, w, h, label, sub, cls, **a):
    return g(rect(x, y, w, h, cls, 10), text(x + w / 2, y + (h / 2 - 3 if sub else h / 2 + 5), fit(label, w - 12, 14), 'sc-text', 'middle', font_size=14),
             text(x + w / 2, y + h / 2 + 15, fit(sub, w - 12, 12), 'sc-sub', 'middle', font_size=12) if sub else '', **a)


def _visible(c, nid):
    keys = [s['key'] for s in c['states'] if not s.get('show') or nid in s['show']]
    return None if len(keys) == len(c['states']) else ' '.join(keys)


def compile_attach(c):
    if c.get('machine') == 'step':
        out = compile_attach(_attach_steps({**c, 'machine': None, 'steps': c['steps']}) | {'states': [{**st, 'key': str(i)} for i, st in enumerate(c['steps'])]})
        return {'machine': 'step', 'svg': out['svg'].replace(' data-k="', ' data-only="'),
                'steps': [{k: v for k, v in st.items() if k in ('label', 'text', 'ask')} for st in c['steps']]}
    if c.get('layout') == 'matrix':
        return compile_matrix(c)
    members, resources, states, modes = c['members'], c['resources'], c['states'], c['modes']
    inside = [r for r in resources if not r.get('outside')]
    outside = [r for r in resources if r.get('outside')]
    ow = 150 if outside else 0
    bx, by, bw = 4, 4, W - 8 - (ow + 40 if outside else 0)
    my, mh, ry, rh = 44, 54, 214, 54
    bh = ry + rh + 22 - by if inside else my + mh + 40
    parts = [rect(bx, by, bw, bh, 'sc-zone', 16), text(bx + 14, by + 22, c['boundary'], 'sc-tag')]
    ox = W - ow - 4
    if outside:
        parts.append(text(ox, by + 22, c.get('outsideLabel', '边界外'), 'sc-tag'))

    def row(items, y0, h, x0, x1):
        slot = (x1 - x0) / len(items)
        w = min(170, slot - 20)
        return {it['id']: (x0 + slot * i + (slot - w) / 2, y0, w, h) for i, it in enumerate(items)}
    pos = {**row(members, my, mh, bx + 12, bx + bw - 12)}
    if inside: pos.update(row(inside, ry, rh, bx + 12, bx + bw - 12))
    oy0 = by + 36 + (bh - 36 - len(outside) * (rh + 18) + 18) / 2
    for i, r in enumerate(outside):
        pos[r['id']] = (ox, oy0 + i * (rh + 18), ow, rh)
    # 挂接线：同一条线在几个场景里出现时只画一次
    lines = {}
    for s in states:
        for a in s.get('attach', []):
            lines.setdefault((a['m'], a['r'], a['mode'], a.get('at', '')), []).append(s['key'])
    fanout = {}
    for (m, r, mode, at) in lines:
        fanout.setdefault(m, []).append(r)
    out_ids = {r['id'] for r in outside}
    labels = []
    for k, ((m, r, mode, at), keys) in enumerate(lines.items()):
        mx, _, mw, _ = pos[m]
        rx_, ry_, rw, rh_ = pos[r]
        targets = sorted(set(fanout[m]), key=lambda t: (t in out_ids, pos[t][0]))
        off = (targets.index(r) - (len(targets) - 1) / 2) * min(24, mw / (len(targets) + 1))
        x1, y1 = mx + mw / 2 + off, my + mh
        if r in out_ids:
            # 边界外的资源在右侧：线从成员底部向下弯，再横着接到资源左边
            x2, y2 = rx_, ry_ + rh_ / 2
            c1, c2 = (x1, y2), (x2 - 70, y2)
        else:
            x2, y2 = rx_ + rw / 2, ry_
            mid = (y1 + y2) / 2
            c1, c2 = (x1, mid), (x2, mid)
        cls = f'sc-ln sc-ln-{modes[mode]["tone"]}' + (' sc-ln-dash' if modes[mode].get('dashed') else '')
        d = f'M{_n(x1)} {_n(y1)} C {_n(c1[0])} {_n(c1[1])}, {_n(c2[0])} {_n(c2[1])}, {_n(x2)} {_n(y2)}'
        label = modes[mode]['label'] + (f' {at}' if at else '')
        t = (0.22 + 0.2 * targets.index(r)) if r not in out_ids else 0.45
        t = min(t, 0.78)
        bez = lambda p0, p1, p2, p3: (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
        lx, ly = bez(x1, c1[0], c2[0], x2), bez(y1, c1[1], c2[1], y2)
        lw = width(label, 12, True) + 14
        lx = min(max(lx, lw / 2 + 2), W - lw / 2 - 2)
        vis = None if len(keys) == len(states) else ' '.join(keys)
        parts.append(path(d, cls, data_k=vis))
        labels.append(g(rect(lx - lw / 2, ly - 11, lw, 22, 'sc-pill', 11), text(lx, ly + 4, label, 'sc-mono', 'middle', font_size=12), data_k=vis))
    for it in members:
        x, y, w, h = pos[it['id']]
        parts.append(_node(x, y, w, h, it['label'], it.get('sub'), 'sc-box', data_k=_visible(c, it['id'])))
    for it in resources:
        x, y, w, h = pos[it['id']]
        parts.append(_node(x, y, w, h, it['label'], it.get('sub'), 'sc-ext' if it.get('outside') else 'sc-core', data_k=_visible(c, it['id'])))
    parts += labels
    for s in states:
        for nid in s.get('faded', []):
            x, y, w, h = pos[nid]
            parts.append(rect(x - 2, y - 2, w + 4, h + 4, 'sc-veil', 10, data_k=s['key']))
        for nid, badge in (s.get('badges') or {}).items():
            x, y, w, h = pos[nid]
            bw_ = width(badge, 12) + 14
            parts.append(g(rect(x + w - bw_ + 6, y - 10, bw_, 20, 'sc-pill-on', 10), text(x + w - bw_ / 2 + 6, y + 4, badge, 'sc-pill-text-on', 'middle', font_size=12), data_k=s['key']))
    h = max(by + bh, *(pos[r['id']][1] + rh for r in outside)) + 4 if outside else by + bh + 4
    return {'machine': 'select', 'svg': svg(W, h, c['argues'], *parts),
            'states': [{k: v for k, v in s.items() if k in ('key', 'label', 'text')} for s in states]}


def compile_matrix(c):
    members, resources, states, modes = c['members'], c['resources'], c['states'], c['modes']
    head_w, head_h, ch = 130, 54, 44
    cw = (W - head_w) / len(resources)
    parts = [rect(0, 0, W, head_h + ch * len(members) + 4, 'sc-zone', 12), text(10, 20, fit(c['boundary'], head_w - 10, 12), 'sc-tag')]
    for j, r in enumerate(resources):
        x = head_w + j * cw
        parts.append(text(x + cw / 2, 22, fit(r['label'], cw - 8, 13), 'sc-text', 'middle', font_size=13, data_k=_visible(c, r['id'])))
        if r.get('sub'): parts.append(text(x + cw / 2, 44, fit(r['sub'], cw - 8, 12), 'sc-sub', 'middle', font_size=12, data_k=_visible(c, r['id'])))
    for i, m in enumerate(members):
        y = head_h + i * ch
        parts.append(f'<line class="sc-lane" x1="6" y1="{_n(y)}" x2="{W - 6}" y2="{_n(y)}"/>')
        parts.append(text(12, y + ch / 2 + 5, fit(m['label'], head_w - 16, 14), 'sc-text', font_size=14, data_k=_visible(c, m['id'])))
        for j, r in enumerate(resources):
            parts.append(rect(head_w + j * cw + 4, y + 5, cw - 8, ch - 10, 'sc-cell', 6))
    cells = {}
    for s in states:
        for a in s.get('attach', []):
            cells.setdefault((a['m'], a['r'], a['mode'], a.get('at', '')), []).append(s['key'])
    mi = {m['id']: i for i, m in enumerate(members)}
    ri = {r['id']: j for j, r in enumerate(resources)}
    for (m, r, mode, at), keys in cells.items():
        x, y = head_w + ri[r] * cw + 4, head_h + mi[m] * ch + 5
        label = modes[mode]['label'] + (f' {at}' if at else '')
        parts.append(g(rect(x, y, cw - 8, ch - 10, TONES[modes[mode]['tone']], 6), text(x + (cw - 8) / 2, y + (ch - 10) / 2 + 4, fit(label, cw - 16, 12, True), 'sc-mono', 'middle', font_size=12),
                       data_k=None if len(keys) == len(states) else ' '.join(keys)))
    return {'machine': 'select', 'svg': svg(W, head_h + ch * len(members) + 6, c['argues'], *parts),
            'states': [{k: v for k, v in s.items() if k in ('key', 'label', 'text')} for s in states]}


# ---------------------------------------------------------------- 对象关系图
def check_graph(c, errors):
    objects, relations = c.get('objects', []), c.get('relations', [])
    m = c.get('machine', 'step')
    if m not in ('step', 'ripple', 'inspect'): errors.append('对象关系图只用步进、涟漪或检视')
    if not (2 <= len(objects) <= 7 and _unique(objects) and all(o.get('kind') and o.get('name') for o in objects)):
        errors.append('对象关系图需要两到七个对象，各有唯一 id、kind 与 name；更多时拆屏')
    if not all(isinstance(o.get('col'), int) and 0 <= o['col'] <= 3 for o in objects): errors.append('对象的列 col 只能是 0 到 3')
    cols = {}
    for o in objects: cols[o.get('col')] = cols.get(o.get('col'), 0) + 1
    if any(v > 4 for v in cols.values()): errors.append('每列最多四个对象')
    if not all(all(f.get('key') and 'value' in f for f in o.get('fields', [])) and len(o.get('fields', [])) <= 4 for o in objects):
        errors.append('对象字段需要 key 与 value，每个对象最多四个字段')
    ids = {o.get('id') for o in objects}
    if not _unique(relations): errors.append('关系需要唯一 id')
    for r in relations:
        if r.get('type') not in RELATIONS: errors.append(f'关系 {r.get("id")} 的类型只能是 {"、".join(RELATIONS)}')
        if r.get('from') not in ids or r.get('to') not in ids or r.get('from') == r.get('to'): errors.append(f'关系 {r.get("id")} 要连接两个不同的已有对象')
    every = ids | {r.get('id') for r in relations}
    if m == 'step':
        steps = c.get('steps', [])
        _steps_ok(steps, errors)
        for i, s in enumerate(steps):
            if not set(s.get('add', [])) | set(s.get('remove', [])) | set(s.get('tone', {})) <= every:
                errors.append(f'第 {i + 1} 步提到不存在的对象或关系')
            for path_, _ in (s.get('set') or {}).items():
                oid, _, key = path_.partition('.')
                o = next((o for o in objects if o.get('id') == oid), None)
                if not o or key not in {f.get('key') for f in o.get('fields', [])}: errors.append(f'第 {i + 1} 步改了不存在的字段 {path_}')
            if any(t not in TONES for t in (s.get('tone') or {}).values() if t): errors.append(f'第 {i + 1} 步的色调只能是 {"、".join(TONES)}')
    elif m == 'ripple':
        if not any(r.get('type') == 'owner' or r.get('ripple') for r in relations): errors.append('涟漪需要属主关系或标了 ripple 的关系')
        if not (c.get('notes') and set(c['notes']) <= ids): errors.append('涟漪需要 notes：点每个对象时的说明')
    else:
        if not any(r.get('note') for r in relations): errors.append('检视需要至少一条带 note 的关系')


def compile_graph(c):
    objects, relations = c['objects'], c['relations']
    m = c.get('machine', 'step')
    steps = c.get('steps', []) if m == 'step' else [{}]
    n = len(steps)
    ncol = max(o['col'] for o in objects) + 1
    gapx = 92 if ncol > 1 else 0
    cw = min(260, (W - gapx * (ncol - 1)) / ncol)
    span = cw * ncol + gapx * (ncol - 1)
    ox = (W - span) / 2
    # 名字在类型标签旁放不下（会截到只剩几个字）时，另起一行
    kws = {o['id']: width(o['kind'], 12) + 12 for o in objects}
    tall = {o['id']: 20 if width(o['name'], 14, True) > cw - kws[o['id']] - 26 else 0 for o in objects}
    heights = {o['id']: 38 + tall[o['id']] + 20 * len(o.get('fields', [])) + 6 for o in objects}
    colh = {k: sum(heights[o['id']] for o in objects if o['col'] == k) + 18 * (sum(o['col'] == k for o in objects) - 1) for k in range(ncol)}
    H = max(colh.values()) + 36
    pos, cursor = {}, {k: (H - colh[k]) / 2 for k in range(ncol)}
    for o in objects:
        x = ox + o['col'] * (cw + gapx)
        pos[o['id']] = (x, cursor[o['col']], cw, heights[o['id']])
        cursor[o['col']] += heights[o['id']] + 18
    # 逐步推出每个对象、关系是否在场，字段取值和色调
    added = {i for s in steps for i in s.get('add', [])}
    present, values, tones = [], [], []
    cur_vals = {(o['id'], f['key']): str(f['value']) for o in objects for f in o.get('fields', [])}
    cur_tone = {o['id']: o.get('tone') for o in objects}
    alive = {o['id'] for o in objects if o['id'] not in added} | {r['id'] for r in relations if r['id'] not in added}
    for s in steps:
        alive = (alive | set(s.get('add', []))) - set(s.get('remove', []))
        changed = {}
        for p, v in (s.get('set') or {}).items():
            oid, _, key = p.partition('.')
            changed[(oid, key)] = (cur_vals[(oid, key)], str(v))
            cur_vals[(oid, key)] = str(v)
        cur_tone.update(s.get('tone') or {})
        present.append(set(alive))
        values.append({k: changed.get(k, (None, v)) for k, v in cur_vals.items()})
        tones.append(dict(cur_tone))
    is_step = m == 'step'
    vis = lambda idx: only(idx, n) if is_step else None
    parts, labels = [], []
    # 关系线
    ends = {}
    for r in relations:
        ends.setdefault(r['from'], []).append(r['id'])
        ends.setdefault(r['to'], []).append(r['id'])
    def anchor(oid, rid, side):
        x, y, w, h = pos[oid]
        k = ends[oid].index(rid)
        cnt = len(ends[oid])
        return (x + w if side == 'right' else x), y + 22 + (h - 30) * (k + 1) / (cnt + 1)
    placed = []
    for r in relations:
        a, b = pos[r['from']], pos[r['to']]
        if a[0] < b[0]: (x1, y1), (x2, y2) = anchor(r['from'], r['id'], 'right'), anchor(r['to'], r['id'], 'left')
        elif a[0] > b[0]: (x1, y1), (x2, y2) = anchor(r['from'], r['id'], 'left'), anchor(r['to'], r['id'], 'right')
        else: (x1, y1), (x2, y2) = anchor(r['from'], r['id'], 'right'), anchor(r['to'], r['id'], 'right')
        if a[0] == b[0] and a[0] + a[2] + 50 > W:
            # 最右一列的同列关系弧画在左侧，不越出画布
            (x1, y1), (x2, y2) = anchor(r['from'], r['id'], 'left'), anchor(r['to'], r['id'], 'left')
            bend = x1 - 46
            d = f'M{_n(x1)} {_n(y1)} C {_n(bend)} {_n(y1)}, {_n(bend)} {_n(y2)}, {_n(x2 - 4)} {_n(y2)}'
            lx, ly = bend + 10, (y1 + y2) / 2
        elif a[0] == b[0]:
            bend = x1 + 46
            d = f'M{_n(x1)} {_n(y1)} C {_n(bend)} {_n(y1)}, {_n(bend)} {_n(y2)}, {_n(x2 + 4)} {_n(y2)}'
            lx, ly = bend - 10, (y1 + y2) / 2
        else:
            mx = (x1 + x2) / 2
            d = f'M{_n(x1)} {_n(y1)} C {_n(mx)} {_n(y1)}, {_n(mx)} {_n(y2)}, {_n(x2)} {_n(y2)}'
            lx, ly = mx, (y1 + y2) / 2
            # 同一对对象之间有几条关系时，标签沿横向错开
            pair = [q['id'] for q in relations if {q['from'], q['to']} == {r['from'], r['to']}]
            if len(pair) > 1:
                lx += (pair.index(r['id']) - (len(pair) - 1) / 2) * 44
                ly = y1 + (y2 - y1) * (0.5 + (pair.index(r['id']) - (len(pair) - 1) / 2) * 0.3)
        name, cls = RELATIONS[r['type']]
        label = r.get('label', name)
        lw = width(label, 12) + 14
        # 与已放下的标签相交时（多见于同端点的几条线），沿竖向错开
        for _ in range(len(placed)):
            hit = next((q for q in placed if abs(q[0] - lx) < (q[2] + lw) / 2 + 4 and abs(q[1] - ly) < 25), None)
            if not hit:
                break
            ly = hit[1] + (25 if ly >= hit[1] else -25)
        placed.append((lx, ly, lw))
        state = [('new' if i > 0 and r['id'] not in present[i - 1] else 'on') if r['id'] in p and r['from'] in p and r['to'] in p else None for i, p in enumerate(present)]
        ripple = {}
        if m == 'ripple' and (r['type'] == 'owner' or r.get('ripple')):
            src, dst = (r['to'], r['from']) if r['type'] == 'owner' else (r['from'], r['to'])
            ripple = {'data_from': src, 'data_to': dst}
        for st, idx in runs(state).items():
            if st is None:
                continue
            line_cls = f'sc-rel {cls}' + (' sc-hot-line' if st == 'new' else '')
            parts.append(path(d, line_cls, data_only=vis(idx), **ripple))
            pill = [rect(lx - lw / 2, ly - 11, lw, 22, 'sc-pill', 11), text(lx, ly + 4, label, 'sc-rel-text', 'middle', font_size=12)]
            if m == 'inspect' and r.get('note'):
                labels.append(g(*pill, data_x=r['id']))
            else:
                labels.append(g(*pill, data_only=vis(idx)))
    # 对象卡片
    for o in objects:
        x, y, w, h = pos[o['id']]
        idx_all = [i for i, p in enumerate(present) if o['id'] in p]
        if not idx_all:
            continue
        body = [rect(x, y, w, h, 'sc-box', 10)]
        for tone, idx in runs([tones[i][o['id']] for i in range(n)]).items():
            idx = [i for i in idx if i in idx_all]
            if tone and idx:
                body.append(rect(x, y, w, h, TONES[tone], 10, data_only=vis(idx), stroke_dasharray='5 4' if tone == 'idle' else None))
        kw, dy = kws[o['id']], tall[o['id']]
        body += [rect(x + 10, y + 9, kw, 20, 'sc-kind', 5), text(x + 16, y + 23, o['kind'], 'sc-kind-text', font_size=12),
                 text(x + 12, y + 46, fit(o['name'], w - 24, 14, True), 'sc-text', font_size=14) if dy else
                 text(x + kw + 18, y + 24, fit(o['name'], w - kw - 26, 14, True), 'sc-text', font_size=14)]
        for fi, f in enumerate(o.get('fields', [])):
            fy = y + 38 + dy + fi * 20
            key = fit(f['key'], w * 0.45, 12, True)
            room = w - width(key, 12, True) - 34
            for (old, new), idx in runs([values[i][(o['id'], f['key'])] for i in range(n)]).items():
                if old is not None:
                    body.append(rect(x + 4, fy, w - 8, 20, 'sc-chg', 4, data_only=vis(idx)))
                    half = (room - width(' → ', 12, True)) / 2
                    body.append(f'<text class="sc-mono sc-fs12" x="{_n(x + w - 12)}" y="{_n(fy + 14)}" text-anchor="end"{_a({"data_only": vis(idx)})}>'
                                f'<tspan class="sc-strike">{escape(fit(old, half, 12, True))}</tspan><tspan> → </tspan><tspan class="sc-new">{escape(fit(new, half, 12, True))}</tspan></text>')
                else:
                    body.append(text(x + w - 12, fy + 14, fit(new, room, 12, True), 'sc-mono', 'end', font_size=12, data_only=vis(idx)))
            body.append(text(x + 12, fy + 14, key, 'sc-mono sc-key', font_size=12))
        extra = {'data_id': o['id']} if m == 'ripple' else {}
        parts.append(g(*body, data_only=vis(idx_all), **extra))
    parts += labels
    out = {'machine': m, 'svg': svg(W, H, c['argues'], *parts)}
    if m == 'step':
        out['steps'] = [{k: v for k, v in s.items() if k in ('label', 'text', 'ask')} for s in steps]
    elif m == 'ripple':
        out['notes'] = c['notes']
    else:
        out['details'] = {r['id']: {'title': r.get('label', RELATIONS[r['type']][0]) + ('：' + r['field'] if r.get('field') else ''), 'text': r['note']} for r in relations if r.get('note')}
    return out


# ---------------------------------------------------------------- 消息时序图
SEQ_LIMITS = {'sequence': (3, 7, 16), 'path': (3, 8, 14)}   # 参与者下限、上限，消息条数上限
SEQ_KINDS = ('call', 'notify')
PATH_NODE_W, PATH_NODE_H, PATH_ROW_GAP, PATH_COLS, PATH_ROWS = 128, 96, 32, 3, 3


def wrap(s, room, size=12, lines=3):
    """按宽度折行，最多 lines 行；英文单词尽量不拆开；放不下时最后一行截断并记着全文。"""
    s = str(s)
    word = lambda ch: ch.isascii() and ch.isalnum()
    out, cur, i = [], '', 0
    while i < len(s):
        if width(cur + s[i], size) <= room or not cur:
            cur += s[i]
            i += 1
            continue
        if word(s[i]) and word(cur[-1]):  # 单词中间放不下：整个单词挪到下一行
            k = len(cur)
            while k > 0 and word(cur[k - 1]):
                k -= 1
            if k > 0:
                i -= len(cur) - k
                cur = cur[:k]
        if len(out) == lines - 1:
            last = fit(cur + s[i:], room, size)
            if last:
                last.full = s
                out.append(last)
            else:
                out.append(cur)
            return out
        out.append(cur)
        cur = ''
    out.append(cur)
    return out


def _seq_layout(c):
    return c.get('layout') or 'sequence'


def _auto_pos(ids):
    """没有给 pos 时的自动排布：三个以内排一行，更多排两行，行优先。"""
    n = len(ids)
    if n <= 3:
        return {a: [i, 0] for i, a in enumerate(ids)}
    cols = -(-n // 2)
    return {a: [i % cols, i // cols] for i, a in enumerate(ids)}


def _path_pos(c):
    ids = [a['id'] for a in c['actors']]
    return c.get('pos') or _auto_pos(ids)


def _path_geometry(c):
    """B 的节点矩形：返回 ({id: (cx, cy)}, 总高度)。"""
    pos = _path_pos(c)
    cols = max(p[0] for p in pos.values()) + 1
    rows = max(p[1] for p in pos.values()) + 1
    cw = W / cols
    pitch = PATH_NODE_H + PATH_ROW_GAP
    centers = {a: ((p[0] + .5) * cw, 8 + p[1] * pitch + PATH_NODE_H / 2) for a, p in pos.items()}
    return centers, 8 + (rows - 1) * pitch + PATH_NODE_H + 8


def _hits(p, q, rect_, pad=0):
    """线段 pq 与矩形 (cx, cy, w, h) 是否相交（slab 法）。"""
    cx, cy, rw, rh = rect_
    lo = (cx - rw / 2 - pad, cy - rh / 2 - pad)
    hi = (cx + rw / 2 + pad, cy + rh / 2 + pad)
    t0, t1 = 0.0, 1.0
    for k in (0, 1):
        d = q[k] - p[k]
        if abs(d) < 1e-9:
            if p[k] < lo[k] or p[k] > hi[k]:
                return False
            continue
        a, b = (lo[k] - p[k]) / d, (hi[k] - p[k]) / d
        if a > b:
            a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def check_sequence(c, errors):
    layout = _seq_layout(c)
    if layout not in SEQ_LIMITS:
        errors.append('消息时序图 layout 只能是 sequence（默认）或 path'); return
    lo, hi, mmax = SEQ_LIMITS[layout]
    actors, steps = c.get('actors', []), c.get('steps', [])
    if not (isinstance(actors, list) and lo <= len(actors) <= hi and _unique(actors) and all(a.get('label') for a in actors)):
        errors.append(f'消息时序图需要 {lo} 到 {hi} 个参与者，各有唯一 id 与 label；更多时拆屏'); return
    ids = {a['id'] for a in actors}
    _steps_ok(steps, errors)
    if not isinstance(steps, list) or not all(isinstance(s, dict) for s in steps):
        return
    if len(steps) > 8:
        errors.append('消息时序图最多八步；更多时拆屏')
    total = 0
    for i, st in enumerate(steps):
        msgs = st.get('msgs')
        if not (isinstance(msgs, list) and msgs and all(isinstance(m, dict) for m in msgs)):
            errors.append(f'第 {i + 1} 步至少要有一条消息 msgs'); continue
        total += len(msgs)
        for m in msgs:
            if m.get('from') not in ids or m.get('to') not in ids:
                errors.append(f'第 {i + 1} 步的消息 {m.get("label")} 指向不存在的参与者')
            elif m['from'] == m['to']:
                errors.append(f'第 {i + 1} 步的消息 {m.get("label")} 的发出方与接收方相同')
            if not m.get('label'): errors.append(f'第 {i + 1} 步的消息需要 label')
            if m.get('kind') not in (None, *SEQ_KINDS): errors.append(f'消息 kind 只能是 {"、".join(SEQ_KINDS)}')
        notes = st.get('notes') or {}
        if not (isinstance(notes, dict) and set(notes) <= ids and all(isinstance(v, str) and v for v in notes.values())):
            errors.append(f'第 {i + 1} 步的 notes 要用参与者 id 作键、非空文字作值')
    if total > mmax:
        errors.append(f'消息共 {total} 条，超过{"经典时序" if layout == "sequence" else "沿通路传消息"}的上限 {mmax} 条；拆成两屏')
    pos = c.get('pos')
    if layout == 'sequence':
        if pos is not None: errors.append('经典时序不用 pos；需要摆放位置时用 layout: path')
        return
    if pos is None:
        pos = _auto_pos([a['id'] for a in actors])
    ok = (isinstance(pos, dict) and set(pos) == ids and all(isinstance(p, list) and len(p) == 2 and all(isinstance(v, int) for v in p) and 0 <= p[0] < PATH_COLS and 0 <= p[1] < PATH_ROWS for p in pos.values()))
    if not ok:
        errors.append(f'pos 要给每个参与者一个 [列, 行]，列 0 到 {PATH_COLS - 1}、行 0 到 {PATH_ROWS - 1}'); return
    if len({tuple(p) for p in pos.values()}) != len(pos):
        errors.append('pos 里有两个参与者在同一个格子'); return
    centers, _ = _path_geometry({**c, 'pos': pos})
    box_ = lambda a: (*centers[a], PATH_NODE_W, PATH_NODE_H)
    for pair in {frozenset((m['from'], m['to'])) for st in steps for m in st.get('msgs') or [] if m.get('from') in ids and m.get('to') in ids and m['from'] != m['to']}:
        a, b = sorted(pair)
        for other in ids - pair:
            if _hits(centers[a], centers[b], box_(other), 2):
                errors.append(f'通路 {a}—{b} 从参与者 {other} 上穿过；用 pos 调整位置')


def _seq_notes(c):
    """逐步的状态说明：{参与者: (文字或 None, 本步是否变化)}，取到该步为止最近一次。"""
    cur, out = {}, []
    for st in c['steps']:
        changed = set(st.get('notes') or {})
        cur = {**cur, **(st.get('notes') or {})}
        out.append({a['id']: (cur.get(a['id']), a['id'] in changed) for a in c['actors']})
    return out


def _seq_text_runs(c, n):
    return {a['id']: runs([notes[a['id']] for notes in _seq_notes(c)]) for a in c['actors']}


def _arrow(d, cur, kind):
    dash = '6 4' if kind == 'notify' else None
    if cur:
        return path(d, 'sc-hot-line', 'sc-arrow-hot', stroke_dasharray=dash)
    return path(d, 'sc-line', 'sc-arrow', stroke_dasharray=dash)


def _compile_columns(c):
    actors, steps = c['actors'], c['steps']
    n, k = len(steps), len(actors)
    colw = W / k
    X = lambda i: (i + .5) * colw
    idx = {a['id']: i for i, a in enumerate(actors)}
    top, row_h = 54, 20  # 表头框高 44，留出第一条消息标签的位置
    flat = [(si, m) for si, st in enumerate(steps) for m in st['msgs']]
    end = top + len(flat) * row_h + 4
    parts = []
    # 当前步底色
    first = 0
    for si, st in enumerate(steps):
        parts.append(rect(2, top + first * row_h + 2, W - 4, len(st['msgs']) * row_h - 4, 'sc-band', 8, data_only=str(si)))
        first += len(st['msgs'])
    for i in range(k):
        parts.append(f'<line class="sc-lane" x1="{_n(X(i))}" y1="{top - 4}" x2="{_n(X(i))}" y2="{end}" stroke-dasharray="4 4"/>')
    for i, a in enumerate(actors):
        bw = colw - 8
        parts.append(g(title(a['label'] + (' · ' + a['sub'] if a.get('sub') else '')), rect(X(i) - bw / 2, 2, bw, 42, 'sc-box', 8),
                       text(X(i), 20, fit(a['label'], bw - 8, 13), 'sc-text', 'middle', font_size=13),
                       text(X(i), 36, fit(a.get('sub', ''), bw - 8, 12), 'sc-sub', 'middle', font_size=12) if a.get('sub') else ''))
    # 消息：本步的亮色，之前的退成灰线
    for j, (si, m) in enumerate(flat):
        a, b = idx[m['from']], idx[m['to']]
        d = 1 if b > a else -1
        x1, x2 = X(a) + d * 4, X(b) - d * 4
        y = top + j * row_h + 16
        mid = min(max((x1 + x2) / 2, 4), W - 4)
        room = min(abs(x2 - x1) + colw * 1.2, W - 8)
        label = fit(m['label'], room, 12)
        shape = f'M{_n(x1)} {_n(y)} L{_n(x2)} {_n(y)}'
        for cur_, cls, steps_attr in ((True, 'sc-text sc-halo-act', {'data_only': str(si)}), (False, 'sc-rel-text sc-halo', {'data_s': str(si + 1)} if si + 1 < n else None)):
            if steps_attr is None:
                continue
            tx = min(max(mid, width(label, 12) / 2 + 2), W - width(label, 12) / 2 - 2)
            parts.append(g(_arrow(shape, cur_, m.get('kind')), text(tx, y - 5, label, cls, 'middle', font_size=12), **steps_attr))
    # 各参与者此刻的状态
    y0 = end + 6
    parts.append(text(4, y0 + 10, '各方此刻的状态', 'sc-tag'))
    if any(m.get('kind') == 'notify' for _, m in flat):
        lx = W - 4 - 150
        parts.append(path(f'M{_n(lx)} {y0 + 6} L{_n(lx + 26)} {y0 + 6}', 'sc-line', None))
        parts.append(text(lx + 32, y0 + 10, '请求', 'sc-sub', font_size=12))
        parts.append(path(f'M{_n(lx + 72)} {y0 + 6} L{_n(lx + 98)} {y0 + 6}', 'sc-line', None, stroke_dasharray='6 4'))
        parts.append(text(lx + 104, y0 + 10, '通知', 'sc-sub', font_size=12))
    ny, nh = y0 + 16, 56
    nruns = _seq_text_runs(c, n)
    for i, a in enumerate(actors):
        bw = colw - 8
        bx = X(i) - bw / 2
        parts.append(rect(bx, ny, bw, nh, 'sc-muted', 8))
        for (txt, chg), idx_ in nruns[a['id']].items():
            if chg:
                parts.append(rect(bx, ny, bw, nh, 'sc-core', 8, data_only=only(idx_, n)))
            lines_ = wrap(txt, bw - 12, 12, 3) if txt else ['—']
            parts.append(g(*[text(bx + 7, ny + 15 + li * 16, ln, 'sc-note' if txt else 'sc-sub', font_size=12) for li, ln in enumerate(lines_)],
                           data_only=only(idx_, n)))
    return svg(W, ny + nh + 4, c['argues'], *parts)


def _edge_point(a, b, pad=4):
    """从 a 的中心朝 b 走，到达 a 的矩形边框（外扩 pad）的位置。"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min((PATH_NODE_W / 2 + pad) / abs(dx or 1e-9), (PATH_NODE_H / 2 + pad) / abs(dy or 1e-9))
    return a[0] + dx * t, a[1] + dy * t


def _compile_path(c):
    actors, steps = c['actors'], c['steps']
    n = len(steps)
    centers, H = _path_geometry({**c, 'pos': _path_pos(c)})
    ids = [a['id'] for a in actors]
    parts = []
    # 通路：第一次用到起一直保留的淡线
    first_use = {}
    for si, st in enumerate(steps):
        for m in st['msgs']:
            first_use.setdefault(frozenset((m['from'], m['to'])), si)
    for pair, si in first_use.items():
        a, b = sorted(pair)
        p, q = _edge_point(centers[a], centers[b]), _edge_point(centers[b], centers[a])
        parts.append(path(f'M{_n(p[0])} {_n(p[1])} L{_n(q[0])} {_n(q[1])}', 'sc-line', None, data_s=str(si) if si else None))
    # 节点：状态说明随步骤更新，本步变化的亮起
    nruns = _seq_text_runs(c, n)
    for a in actors:
        cx, cy = centers[a['id']]
        x, y = cx - PATH_NODE_W / 2, cy - PATH_NODE_H / 2
        parts.append(rect(x, y, PATH_NODE_W, PATH_NODE_H, 'sc-box', 10))
        for (txt, chg), idx_ in nruns[a['id']].items():
            if chg:
                parts.append(rect(x, y, PATH_NODE_W, PATH_NODE_H, 'sc-core', 10, data_only=only(idx_, n)))
        parts.append(g(title(a['label'] + (' · ' + a['sub'] if a.get('sub') else '')),
                       text(x + 8, y + 18, fit(a['label'], PATH_NODE_W - 16, 13), 'sc-text', font_size=13),
                       text(x + 8, y + 34, fit(a.get('sub', ''), PATH_NODE_W - 16, 12), 'sc-sub', font_size=12) if a.get('sub') else ''))
        for (txt, chg), idx_ in nruns[a['id']].items():
            lines_ = wrap(txt, PATH_NODE_W - 16, 12, 3) if txt else ['—']
            top_ = y + (52 if a.get('sub') else 36)
            parts.append(g(*[text(x + 8, top_ + li * 16, ln, 'sc-note' if txt else 'sc-sub', font_size=12) for li, ln in enumerate(lines_)],
                           data_only=only(idx_, n)))
    # 本步的消息：沿通路的箭头，标签避开部件与其他标签
    rects = [(*centers[i], PATH_NODE_W, PATH_NODE_H) for i in ids]
    overlap = lambda r1, r2: abs(r1[0] - r2[0]) * 2 < r1[2] + r2[2] and abs(r1[1] - r2[1]) * 2 < r1[3] + r2[3]
    for si, st in enumerate(steps):
        placed, bits = [], []
        for j, m in enumerate(st['msgs']):
            a, b = centers[m['from']], centers[m['to']]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = (dx * dx + dy * dy) ** .5
            nx, ny = -dy / L * 9, dx / L * 9
            p, q = _edge_point(a, b), _edge_point(b, a)
            p, q = (p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny)
            bits.append(_arrow(f'M{_n(p[0])} {_n(p[1])} L{_n(q[0])} {_n(q[1])}', True, m.get('kind')))
            prefix = f'{"①②③④⑤⑥⑦⑧⑨"[j]} ' if len(st['msgs']) > 1 and j < 9 else ''
            lines_ = wrap(prefix + m['label'], 76, 12, 2)
            pw = max(width(ln, 12) for ln in lines_) + 14
            ph = 16 * len(lines_) + 6
            best = None
            for off in (0, 20, -20, 36, -36):
                for t in (.5, .4, .6, .3, .7):
                    mx = p[0] + (q[0] - p[0]) * t + nx / 9 * off
                    my = p[1] + (q[1] - p[1]) * t + ny / 9 * off
                    box_ = (mx, my, pw, ph)
                    hits = sum(overlap(box_, r) for r in rects) * 2 + sum(overlap(box_, r) for r in placed)
                    inside = pw / 2 + 2 <= mx <= W - pw / 2 - 2
                    score = hits + (0 if inside else 3)
                    if best is None or score < best[0]:
                        best = (score, mx, my)
                    if score == 0:
                        break
                if best[0] == 0:
                    break
            _, mx, my = best
            placed.append((mx, my, pw, ph))
            bits.append(rect(mx - pw / 2, my - ph / 2, pw, ph, 'sc-pill', 9))
            for li, ln in enumerate(lines_):
                bits.append(text(mx, my - ph / 2 + 16 + li * 16 - 2, ln, 'sc-rel-text', 'middle', font_size=12))
        parts.append(g(*bits, data_only=str(si)))
    return svg(W, H, c['argues'], *parts)


def compile_sequence(c):
    steps = c['steps']
    return {'machine': 'step', 'svg': (_compile_path if _seq_layout(c) == 'path' else _compile_columns)(c),
            'steps': [{k: v for k, v in st.items() if k in ('label', 'text', 'ask')} for st in steps]}


CHECKS = {'lane-timeline': check_lanes, 'placement-board': check_board, 'attachment-map': check_attach, 'object-graph': check_graph, 'message-sequence': check_sequence}
COMPILERS = {'lane-timeline': compile_lanes, 'placement-board': compile_board, 'attachment-map': compile_attach, 'object-graph': compile_graph, 'message-sequence': compile_sequence}


def check(c):
    errors = []
    if not (isinstance(c.get('argues'), str) and c['argues'].strip()):
        errors.append('场景组件需要一句论点 argues')
    CHECKS[c['type']](c, errors)
    return list(dict.fromkeys(errors))


def compile(c):
    """返回运行时可直接使用的场景组件；figure 记下原来的组件名。"""
    out = COMPILERS[c['type']](c)
    return {'type': 'scene', 'figure': c['type'], 'argues': c['argues'], **({'note': c['note']} if c.get('note') else {}),
            **({'summary': c['summary']} if c.get('summary') else {}), **out}
