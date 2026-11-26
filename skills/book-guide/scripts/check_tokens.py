#!/usr/bin/env python3
"""Check that book-guide stays inside the deck visual system.

- Theme tokens in guide.css match the deck template's :root (dark) and [data-theme="warm"] blocks.
- Outside those token blocks, guide.css uses no literal colours, no literal font sizes and no font stacks:
  colours come from variables, sizes from the six --fs-* steps, families from --serif / --sans / --mono.
- guide.js, lecture.js, navigation.js and figures.py carry no literal colours or pixel font sizes.

Usage: python3 scripts/check_tokens.py   (exit 1 on any problem)
"""
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
# 安装后模板与本 skill 平铺在一起；源码仓库里在 shared/assets
TEMPLATE = next((p for p in (SKILL / 'assets/deck-template.html', SKILL.parents[1] / 'shared/assets/deck-template.html') if p.is_file()), None)
STEPS = {'--fs-label': '12px', '--fs-small': '14px', '--fs-body': '16px', '--fs-sub': '20px', '--fs-title': '28px', '--fs-hero': 'clamp(40px,4.5vw,56px)'}
COLOUR = re.compile(r'#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|(?<![-\w])(?:white|black|red|blue|green|gray|grey|orange|purple|yellow)(?![-\w])')


def block(css, selector):
    m = re.search(re.escape(selector) + r'\s*\{(.*?)\}', css, re.S)
    return m.group(1) if m else ''


def tokens(body):
    return {k: v.strip() for k, v in re.findall(r'(--[\w-]+)\s*:\s*([^;]+)', body)}


def main():
    problems = []
    css = (SKILL / 'assets/guide.css').read_text(encoding='utf-8')
    dark, warm = block(css, ':root'), block(css, ':root[data-theme="warm"]')
    if TEMPLATE:
        html = TEMPLATE.read_text(encoding='utf-8')
        for name, ours, theirs in (('暗色', dark, block(html, ':root')), ('暖纸', warm, block(html, ':root[data-theme="warm"]'))):
            mine, base = tokens(ours), tokens(theirs)
            for key, value in base.items():
                if mine.get(key) != value:
                    problems.append(f'{name}主题变量 {key} 与模板不一致：{mine.get(key)!r} ≠ {value!r}')
    else:
        problems.append('找不到 deck-template.html，无法比对主题变量')
    defined = tokens(dark)
    for key, value in STEPS.items():
        if defined.get(key) != value:
            problems.append(f'字号档 {key} 应为 {value}，现在是 {defined.get(key)!r}')
    # 去掉两个主题变量块后，其余样式不得出现字面量
    rest = css.replace(dark, '', 1).replace(warm, '', 1)
    rest = re.sub(r'/\*.*?\*/', '', rest, flags=re.S)
    for m in COLOUR.finditer(rest):
        problems.append(f'guide.css 出现字面颜色：…{rest[max(0, m.start()-40):m.end()+20]}…')
    for m in re.finditer(r'font-size\s*:\s*([^;}]+)', rest):
        if m.group(1).strip() not in {f'var({k})' for k in STEPS} | {'inherit'}:
            problems.append(f'guide.css 字号不在六档内：{m.group(0)}')
    for m in re.finditer(r'(?<![-\w])font\s*:\s*([^;}]+)', rest):
        value = m.group(1).strip()
        if value != 'inherit' and not re.fullmatch(r'var\(--fs-[a-z]+\)(/[\d.]+)?\s+var\(--(serif|sans|mono)\)', value):
            problems.append(f'guide.css font 简写不合规：{m.group(0)}')
    for m in re.finditer(r'font-family\s*:\s*([^;}]+)', rest):
        if m.group(1).strip() not in ('var(--serif)', 'var(--sans)', 'var(--mono)', 'inherit'):
            problems.append(f'guide.css 字体不在三个变量内：{m.group(0)}')
    for rel in ('assets/guide.js', 'assets/lecture.js', 'assets/lecture-adapters.js', 'assets/navigation.js', 'scripts/figures.py'):
        text = (SKILL / rel).read_text(encoding='utf-8')
        # 讲稿聚光的 SVG 遮罩：white 表示保留、black 表示挖空，是遮罩语义，不是界面颜色
        text = text.replace('class="lecture-mask-base" fill="white"', '').replace("fill:'black'", '')
        for m in COLOUR.finditer(text):
            line = text.count('\n', 0, m.start()) + 1
            problems.append(f'{rel}:{line} 出现字面颜色 {m.group(0)}')
        for m in re.finditer(r'font-size\s*[:=]\s*["\']?\d', text):
            line = text.count('\n', 0, m.start()) + 1
            problems.append(f'{rel}:{line} 出现像素字号，改用样式类或字号档')
    for m in re.finditer(r'sc-fs(\d+)', (SKILL / 'scripts/figures.py').read_text(encoding='utf-8')):
        if m.group(1) not in ('12', '14', '16', '20'):
            problems.append(f'figures.py 场景字号类 sc-fs{m.group(1)} 不在四档（12/14/16/20）内')
    for p in problems:
        print('FAIL', p)
    print('字号与色板检查：' + ('通过' if not problems else f'{len(problems)} 处问题'))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
