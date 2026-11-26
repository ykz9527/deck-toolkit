"""Tests for scripts/prepare_source.py. The PDF is generated on the fly with `mutool create` (skipped without it)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / 'skills/book-guide/scripts/prepare_source.py'
WATERMARK = 'Licensed to Test Reader 000123'
TOPICS = ['apples', 'bridges', 'clocks', 'dunes', 'engines', 'forests', 'glaciers', 'harbours']


def make_pdf(folder, pages=8, offset=2):
    """Pages carry a watermark line, a body line, and a printed number = pdf index - offset (front matter unnumbered)."""
    specs = []
    for i in range(1, pages + 1):
        lines = [f'BT /F1 9 Tf 20 385 Td ({WATERMARK}) Tj ET', f'BT /F1 11 Tf 20 360 Td (Running head {i}) Tj ET']
        lines.append(f'BT /F1 11 Tf 20 330 Td (Body text of page {i}) Tj ET')  # differs only by a number, mid-page
        lines += [f'BT /F1 11 Tf 20 {300 - 20 * k} Td (Paragraph {k} about {TOPICS[i - 1]}) Tj ET' for k in range(4)]
        if i > offset:
            lines.append(f'BT /F1 10 Tf 150 20 Td ({i - offset}) Tj ET')
        spec = folder / f'p{i}.txt'
        spec.write_text('%%MediaBox 0 0 300 400\n%%Font F1 Helvetica\n' + '\n'.join(lines) + '\n')
        specs.append(str(spec))
    pdf = folder / 'book.pdf'
    subprocess.run(['mutool', 'create', '-o', str(pdf), *specs], check=True, capture_output=True)
    return pdf


def prepare(*args):
    return subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, args)], check=True, capture_output=True, text=True)


@unittest.skipUnless(shutil.which('mutool') and shutil.which('pdftotext') and shutil.which('pdfinfo'), 'needs mutool and poppler')
class PdfTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.pdf = make_pdf(self.dir)
        self.out = self.dir / 'out'

    def tearDown(self):
        self.tmp.cleanup()

    def test_offset_watermark_and_segment(self):
        result = prepare(self.pdf, '--out', self.out, '--pages', '2-3')
        report = json.loads((self.out / 'source.json').read_text())
        self.assertEqual(report['pages'], 8)
        self.assertEqual(report['offset']['pdf_minus_printed'], 2)
        kinds = sorted((l['kind'], l['position']) for l in report['repeated_lines']['lines'])
        self.assertEqual(kinds, [('edge', 'top'), ('every', 'top')])  # running head with a number; watermark
        text = (self.out / 'text.txt').read_text()
        self.assertEqual(text.count('Running head'), 1)  # first copy kept as the heading
        self.assertEqual(text.count('Body text of page'), 8)  # body lines differing only by a number stay
        self.assertEqual(report['offset']['front_matter_pages'], 2)
        for name in ('text.txt', 'segment-p2-3.txt', 'source.json', 'outline.tsv'):
            self.assertNotIn('Reader 000123', (self.out / name).read_text(), name)
        self.assertNotIn('Reader 000123', result.stdout)
        segment = (self.out / 'segment-p2-3.txt').read_text()
        self.assertIn('=== pdf 4 · p.2 ===', segment)
        self.assertIn('Body text of page 5', segment)
        self.assertNotIn('Body text of page 6', segment)

    def test_several_ranges_and_no_overwrite(self):
        prepare(self.pdf, '--out', self.out, '--pages', '1-1,4-4')
        prepare(self.pdf, '--out', self.out, '--pages', '2-3')
        first = (self.out / 'segment-p1-1_4-4.txt').read_text()
        self.assertIn('Body text of page 3', first)
        self.assertIn('Body text of page 6', first)
        self.assertNotIn('Body text of page 4', first)
        self.assertTrue((self.out / 'segment-p2-3.txt').is_file())
        self.assertTrue(all(l.startswith('Body') for l in first.splitlines() if 'Body' in l))

    def test_keep_watermarks_reports_without_removing(self):
        prepare(self.pdf, '--out', self.out, '--keep-watermarks')
        self.assertIn('Reader 000123', (self.out / 'text.txt').read_text())
        self.assertNotIn('Reader 000123', (self.out / 'source.json').read_text())


class TextTests(unittest.TestCase):
    def test_rst_outline_and_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'doc.rst'
            src.write_text('Title\n=====\n\nIntro.\n\nPart\n----\n\nText.\n\nOther\n=====\n')
            out = Path(tmp) / 'out'
            prepare(src, '--out', out, '--lines', '6-9')
            report = json.loads((out / 'source.json').read_text())
            self.assertEqual([(i['level'], i['title'], i['line']) for i in report['outline']],
                             [(1, 'Title', 1), (2, 'Part', 6), (1, 'Other', 11)])
            self.assertIn('Text.', (out / 'segment-l6-9.txt').read_text())


if __name__ == '__main__':
    unittest.main()
