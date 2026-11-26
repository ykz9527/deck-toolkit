#!/usr/bin/env python3
"""Prepare a book or long document for book-guide: text by page, watermark removal, page offset, outline.

PDF (needs poppler's pdftotext / pdfinfo; mutool is optional, used for the bookmark outline):
  - extracts every page with `pdftotext -layout`, one marker line per page: `=== pdf 37 · p.15 ===`
  - finds lines repeated on most pages (running headers, footers, watermarks), removes them, and never
    writes their text out: the report shows only a masked form and where the line sits (top / bottom),
    because a watermark often carries a buyer's name or e-mail
  - removes the common left indent of each page (pdftotext -layout pads lines heavily)
  - estimates the offset between PDF page order and the printed page numbers, with the share of pages
    that agree, so it can be checked against one page instead of guessed
  - writes the bookmark outline (title, level, PDF page, printed page) when the PDF has one; it is only as
    complete as the bookmarks (front matter is often missing)
Markdown / reStructuredText / plain text:
  - copies the text and writes the heading outline with line numbers

Outputs in --out (keep it out of git, e.g. under /tmp):
  text.txt       whole text, page markers for PDF
  outline.tsv    level, title, pdf page, printed page (PDF) / level, title, line (text)
  source.json    page count, offset and its agreement, masked watermarks, outline
  segment-<range>.txt  only with --pages / --pdf-pages / --lines: one segment's range, named after it,
                 so cutting another range never overwrites an earlier one

Usage:
  python3 scripts/prepare_source.py book.pdf --out /tmp/book
  python3 scripts/prepare_source.py book.pdf --out /tmp/book --pages 57-88      # printed pages
  python3 scripts/prepare_source.py book.pdf --out /tmp/book --pages 10-11,17-22 # several ranges
  python3 scripts/prepare_source.py book.pdf --out /tmp/book --pdf-pages 80-112  # PDF page order
  python3 scripts/prepare_source.py guide.rst --out /tmp/doc --lines 12-470
Options: --reading-order (pdftotext without -layout: two-column books read in order; tables lose alignment),
         --watermark-share 0.5 (a line on at least this share of pages counts as repeated),
         --keep-watermarks (detect and report only), --show-watermarks (print them to the terminal only),
         --keep-indent (keep pdftotext's left padding).
"""
import argparse
import collections
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROMAN = re.compile(r'^[ivxlcdm]+$', re.I)


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, errors='replace').stdout


def mask(line):
    """Masked form for reports: keeps the shape, drops the content."""
    s = line.strip()
    return f'{s[:3]}…（{len(s)} 字符）' if len(s) > 6 else '…'


def norm(line):
    return re.sub(r'\s+', ' ', line.strip())


def page_number(lines):
    """A printed page number: a bare number alone in the first or last three non-empty lines,
    or at either end of a running header / footer line."""
    body = [l.strip() for l in lines if l.strip()]
    for l in body[:3] + body[-3:]:
        m = re.fullmatch(r'(\d{1,4})', l) or re.match(r'^(\d{1,4})\s{2,}\S', l) or re.search(r'\S\s{2,}(\d{1,4})$', l)
        if m:
            return int(m.group(1))
    return None


def key(line):
    """Compare repeated lines with numbers blanked out, so 'HANDBOOK 23' and 'HANDBOOK 24' match."""
    words = [('#' if ROMAN.fullmatch(w) and len(w) <= 6 else w) for w in norm(line).split(' ')]
    return re.sub(r'\d+', '#', ' '.join(words))


def edge(i, n):
    return 'top' if i < 2 else 'bottom' if i >= n - 2 else 'middle'


def watermarks(pages, share):
    """Repeated lines. Returns {(kind, text): position}:
    - ('every', line): the exact line on at least `share` of the pages, removed wherever it sits
      (site-wide headers, footers, watermarks);
    - ('edge', key): a line that, with numbers blanked out, sits in the first or last two lines of at least
      max(5, 3%) of the pages, removed only there (running chapter headers, footers carrying the page number).
    A line that is only a number never counts."""
    exact, blanked, at_edge = collections.Counter(), collections.Counter(), collections.Counter()
    where = collections.defaultdict(collections.Counter)
    for page in pages:
        body = [l for l in page if l.strip()]
        exact.update({norm(l) for l in body})
        blanked.update({key(l) for l in body})
        for i, l in enumerate(body):
            pos = edge(i, len(body))
            where[norm(l)][pos] += 1
            where[key(l)][pos] += 1
        at_edge.update({key(l) for i, l in enumerate(body) if edge(i, len(body)) != 'middle'})
    every, edgy = max(3, int(len(pages) * share)), max(5, int(len(pages) * 0.03))
    out = {}
    for t, n in exact.items():
        if n >= every and not re.fullmatch(r'[\d\s]*', t):
            out[('every', t)] = where[t].most_common(1)[0][0]
    for k, n in at_edge.items():
        if n >= edgy and n >= 0.8 * blanked[k] and not re.fullmatch(r'[#\s]*', k) and not any(key(t) == k for (_, t) in out):
            out[('edge', k)] = where[k].most_common(1)[0][0]
    return out


def strip_repeated(page, marks, seen):
    """Drop repeated lines. A page-edge line is kept the first time it appears: that is usually the real
    chapter or appendix heading, and the later copies are its running header."""
    body_idx = [i for i, l in enumerate(page) if l.strip()]
    n = len(body_idx)
    drop = set()
    for rank, i in enumerate(body_idx):
        if ('every', norm(page[i])) in marks:
            drop.add(i)
        elif edge(rank, n) != 'middle' and ('edge', key(page[i])) in marks:
            k = key(page[i])
            if k in seen:
                drop.add(i)
            seen.add(k)
    return [l for i, l in enumerate(page) if i not in drop]


def two_columns(pages):
    """Share of long lines that look like two columns side by side in -layout output."""
    lines = [l for p in pages for l in p if len(l.strip()) > 60]
    if not lines:
        return 0.0
    return round(sum(1 for l in lines if re.search(r'\S.{20,}?\S {4,}\S.{20,}', l.strip())) / len(lines), 2)


def offset(pages):
    """pdf_index - printed, by majority vote; returns (offset, agreeing share, pages with a number)."""
    votes = collections.Counter()
    found = 0
    for i, page in enumerate(pages, 1):
        n = page_number(page)
        if n is not None:
            found += 1
            votes[i - n] += 1
    if not votes:
        return None, 0.0, 0
    best, count = votes.most_common(1)[0]
    return best, round(count / found, 2), found


OUTLINE_JS = """var doc = Document.openDocument(scriptArgs[0]);
function walk(items, depth) {
  for (var i = 0; i < items.length; i++) {
    var it = items[i], p = it.page;
    if ((p === undefined || p === null) && it.uri) { try { p = doc.resolveLink(it.uri); } catch (e) { p = -1; } }
    if (typeof p === 'object' && p !== null) p = -1;
    print(depth + '\\t' + p + '\\t' + it.title);
    if (it.down) walk(it.down, depth + 1);
  }
}
walk(doc.loadOutline() || [], 1);
"""


def pdf_outline(pdf):
    """Bookmark outline via `mutool run` (resolves named destinations); pages are 1-based PDF order."""
    if not shutil.which('mutool'):
        return []
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(OUTLINE_JS)
    try:
        text = run(['mutool', 'run', f.name, str(pdf)])
    except subprocess.CalledProcessError:
        return []
    finally:
        Path(f.name).unlink(missing_ok=True)
    items = []
    for line in text.splitlines():
        parts = line.split('\t', 2)
        if len(parts) == 3 and parts[0].isdigit() and re.fullmatch(r'-?\d+', parts[1]):
            page = int(parts[1])
            title = re.sub(r'\s+', ' ', re.sub(r'[\x00-\x1f\x7f]', ' ', parts[2])).strip()
            items.append({'level': int(parts[0]), 'title': title, 'pdf_page': page + 1 if page >= 0 else None})
    return items


def text_outline(lines, suffix):
    items = []
    for i, line in enumerate(lines, 1):
        m = re.match(r'^(#{1,4})\s+(.+)', line)
        if m and suffix in ('.md', '.markdown'):
            items.append({'level': len(m.group(1)), 'title': m.group(2).strip(), 'line': i})
        elif suffix in ('.rst', '.txt') and i < len(lines):
            under = lines[i]  # next line
            if line.strip() and re.fullmatch(r'([=\-~^"#*+])\1{2,}', under.strip() or 'x') and len(under.strip()) >= len(line.strip()):
                level = '=-~^"#*+'.index(under.strip()[0]) + 1
                items.append({'level': level, 'title': line.strip(), 'line': i})
    # rst: the first underline style seen is level 1, the next new one level 2, ...
    if suffix in ('.rst', '.txt'):
        order = []
        for it in items:
            if it['level'] not in order:
                order.append(it['level'])
        for it in items:
            it['level'] = order.index(it['level']) + 1
    return items


def spans(arg):
    """'10-11,17-22' -> [(10, 11), (17, 22)]"""
    out = []
    for part in arg.split(','):
        a, _, b = part.strip().partition('-')
        out.append((int(a), int(b or a)))
    return out


def dedent(lines):
    pad = min((len(l) - len(l.lstrip(' ')) for l in lines if l.strip()), default=0)
    return [l[pad:].rstrip() for l in lines]


def prepare_pdf(args, out):
    for tool in ('pdftotext', 'pdfinfo'):
        if not shutil.which(tool):
            sys.exit(f'需要 {tool}（poppler-utils）')
    info = run(['pdfinfo', str(args.source)])
    total = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    layout = [p.splitlines() for p in run(['pdftotext', '-layout', str(args.source), '-']).split('\f')[:total]]
    columns = two_columns(layout)
    if args.reading_order:
        pages = [p.splitlines() for p in run(['pdftotext', str(args.source), '-']).split('\f')[:total]]
    else:
        pages = layout
    off, agree, found = offset(layout)  # 页码在去掉页眉页脚之前识别
    marks = watermarks(pages, args.watermark_share)
    if args.show_watermarks:
        for (kind, m), pos in sorted(marks.items()):
            print(f'重复行（{pos}，{"每页" if kind == "every" else "页边"}）：', m, file=sys.stderr)
    if not args.keep_watermarks:
        first = set()
        pages = [strip_repeated(p, marks, first) for p in pages]
    if not args.keep_indent:
        pages = [dedent(p) for p in pages]
    front = next((i - 1 for i, p in enumerate(layout, 1) if off is not None and page_number(p) is not None and i - off > 0), 0)

    def printed(i):
        return i - off if off is not None else None

    def block(i, page):
        p = printed(i)
        return f'=== pdf {i} · p.{p if p is not None and p > 0 else "?"} ===\n' + '\n'.join(page).rstrip() + '\n'

    (out / 'text.txt').write_text(''.join(block(i, p) for i, p in enumerate(pages, 1)), encoding='utf-8')
    outline = pdf_outline(args.source)
    for it in outline:
        p = printed(it['pdf_page']) if it['pdf_page'] else None
        it['printed_page'] = p if p is not None and p > 0 else None
    (out / 'outline.tsv').write_text('level\ttitle\tpdf_page\tprinted_page\n' + ''.join(
        f"{it['level']}\t{it['title']}\t{it['pdf_page'] or ''}\t{it['printed_page'] or ''}\n" for it in outline), encoding='utf-8')
    rng = None
    if args.pages or args.pdf_pages:
        if args.pages and off is None:
            sys.exit('没有识别出印刷页码，改用 --pdf-pages')
        ranges = []
        for a, b in spans(args.pages or args.pdf_pages):
            if args.pages:
                a, b = a + off, b + off
            ranges.append((max(1, a), min(total, b)))
        name = 'segment-' + ('p' if args.pages else 'pdf') + '_'.join(f'{x}-{y}' for x, y in spans(args.pages or args.pdf_pages)) + '.txt'
        (out / name).write_text(''.join(block(i, pages[i - 1]) for a, b in ranges for i in range(a, b + 1)), encoding='utf-8')
        rng = {'file': name, 'pdf_pages': ranges, 'printed_pages': [[printed(a), printed(b)] for a, b in ranges] if off is not None else None,
               'note': '按整页取；半页边界在规划和知识点表里用小标题注明'}
    return {
        'source': args.source.name, 'kind': 'pdf', 'pages': total,
        'offset': {'pdf_minus_printed': off, 'agreeing_share': agree, 'pages_with_number': found,
                   'front_matter_pages': front,
                   'check': '打开任意一页，核对「PDF 页序 − 印刷页码」等于这个数。前 front_matter_pages 页是封面、目录、前言等前置页，常用罗马数字或不印页码，标作 p.?，不参与投票；agreeing_share 低于 0.8 时逐章核对'},
        'repeated_lines': {'removed': not args.keep_watermarks, 'count': len(marks),
                           'lines': sorted(({'masked': mask(m), 'position': pos, 'kind': kind} for (kind, m), pos in marks.items()), key=lambda x: x['masked']),
                           'note': '页眉、页脚和水印：数字不同也算同一行（如带页码的页脚）；kind=every 是大多数页都有的行，kind=edge 是只在页顶页底重复的行（如各章的章名页眉）。原文不写进任何文件；需要看时加 --show-watermarks，只打印到终端'},
        'layout': {'mode': 'reading-order' if args.reading_order else 'layout', 'two_column_share': columns,
                   'note': '两栏排版时 -layout 会把左右两栏逐行拼在一起；two_column_share 超过 0.25 时改用 --reading-order 重跑'},
        'outline': outline, 'outline_note': '取自 PDF 书签，只和书签一样完整：前置节常常缺，编号可能跳；缺的用 text.txt 里的目录页补', 'segment': rng,
    }


def prepare_text(args, out):
    text = args.source.read_text(encoding='utf-8', errors='replace')
    lines = text.splitlines()
    (out / 'text.txt').write_text(text, encoding='utf-8')
    outline = text_outline(lines, args.source.suffix.lower())
    (out / 'outline.tsv').write_text('level\ttitle\tline\n' + ''.join(f"{it['level']}\t{it['title']}\t{it['line']}\n" for it in outline), encoding='utf-8')
    rng = None
    if args.lines:
        ranges = spans(args.lines)
        name = 'segment-l' + '_'.join(f'{a}-{b}' for a, b in ranges) + '.txt'
        (out / name).write_text(''.join(f'{i:>5}  {lines[i - 1]}\n' for a, b in ranges for i in range(max(1, a), min(len(lines), b) + 1)), encoding='utf-8')
        rng = {'file': name, 'lines': ranges}
    return {'source': args.source.name, 'kind': 'text', 'lines': len(lines), 'outline': outline, 'segment': rng}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--pages', help='印刷页码范围，如 57-88 或 10-11,17-22（PDF）')
    ap.add_argument('--pdf-pages', help='PDF 页序范围，如 80-112（PDF）')
    ap.add_argument('--lines', help='行号范围，如 12-470（文本）')
    ap.add_argument('--watermark-share', type=float, default=0.5)
    ap.add_argument('--keep-watermarks', action='store_true')
    ap.add_argument('--show-watermarks', action='store_true')
    ap.add_argument('--keep-indent', action='store_true')
    ap.add_argument('--reading-order', action='store_true', help='按阅读顺序取文字（两栏排版用），不保留版面')
    args = ap.parse_args()
    if not args.source.is_file():
        sys.exit(f'找不到 {args.source}')
    args.out.mkdir(parents=True, exist_ok=True)
    report = prepare_pdf(args, args.out) if args.source.suffix.lower() == '.pdf' else prepare_text(args, args.out)
    (args.out / 'source.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    if report['kind'] == 'pdf':
        o = report['offset']
        print(f"{report['pages']} 页；页码偏移 {o['pdf_minus_printed']}（{o['pages_with_number']} 页识别出页码，{o['agreeing_share']:.0%} 一致）；"
              f"每页重复行（页眉、页脚、水印）{report['repeated_lines']['count']} 行{'已去掉' if report['repeated_lines']['removed'] else '（保留）'}；"
              f"前置页 {o['front_matter_pages']} 页；书签目录 {len(report['outline'])} 条")
        if report['layout']['two_column_share'] > 0.25 and not args.reading_order:
            print(f"注意：约 {report['layout']['two_column_share']:.0%} 的长行像是两栏并排，左右栏会逐行拼在一起；建议加 --reading-order 重跑")
    else:
        print(f"{report['lines']} 行；标题 {len(report['outline'])} 个")
    if report['segment']:
        print(f"本环节范围已写到 {report['segment']['file']}")
    print(f'输出在 {args.out}（不要放进 git）')


if __name__ == '__main__':
    main()
