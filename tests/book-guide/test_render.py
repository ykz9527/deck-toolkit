"""Contract tests for book-guide's renderer, built on the minimal fixture (no external platform, no book text).

Run: python3 -m unittest discover -s tests/book-guide
"""
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKILL = REPO / 'skills/book-guide'
sys.path.insert(0, str(SKILL / 'scripts'))
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('render', SKILL / 'scripts/render.py')
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
import fixture  # noqa: E402


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.add(values['id'])
        link = values.get('href') or values.get('src')
        if tag in ('link', 'script', 'a') and link:
            self.links.append(link)


def screen(guide, sid):
    return next(s for p in guide['pages'] for s in render.screens(p) if s['id'] == sid)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.guide = fixture.guide()

    def rejects(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            render.validate(self.guide)

    def test_fixture_validates(self):
        render.validate(self.guide)

    def test_only_book_organization(self):
        self.guide['organization'] = 'object'
        self.rejects('organization 必须是 book')

    def test_evidence_mode_values(self):
        self.guide['evidence_mode'] = 'repo'
        self.rejects('evidence_mode')

    def test_source_mode_may_cite_the_document(self):
        screen(self.guide, 'indent')['description'] = '原文第一节说：每级缩进用四个空格。'
        render.validate(self.guide)

    def test_containment_at_most_three_levels(self):
        leaf = lambda name: {'label': name, 'children': []}
        tree = {'label': '外框', 'children': [{'label': '内框', 'children': [leaf('叶子')]}]}
        screen(self.guide, 'indent')['component'] = {'type': 'containment', 'states': [{'label': '包含', 'title': '包含', 'tree': tree}]}
        render.validate(self.guide)
        tree['children'][0]['children'] = [{'label': '第三层', 'children': [leaf('第四层')]}]
        self.rejects('最多三层')

    def test_architecture_parts_leave_room_for_the_boundary_title(self):
        part = lambda pid, x, y, **k: {'id': pid, 'label': pid, 'detail': '职责', 'x': x, 'y': y, 'width': 200, 'height': 90, **k}
        rel = {'from': 'a', 'to': 'b', 'label': '调用', 'path': 'M 10 10 L 20 20', 'x': 15, 'y': 15, 'kind': 'call'}
        comp = {'type': 'architecture-map', 'height': 300, 'boundary': '系统', 'boundary_box': {'x': 300, 'y': 0, 'width': 600, 'height': 280},
                'nodes': [part('a', 320, 50), part('b', 20, 10, external=True)], 'relations': [rel]}
        screen(self.guide, 'indent')['component'] = comp
        render.validate(self.guide)
        comp['nodes'][0]['y'] = 20
        self.rejects('边界标题')

    def test_platform_mode_hides_the_document(self):
        self.guide['evidence_mode'] = 'platform'
        screen(self.guide, 'indent')['description'] = '书中说：每级缩进用四个空格。'
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_unknown_card_type_is_rejected(self):
        self.guide['knowledge']['cards']['concept/hanging-indent']['type'] = 'made_up'
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_card_fields_follow_dictionary(self):
        del self.guide['knowledge']['cards']['source_section/indentation']['fields']['section']
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_claim_must_root_on_known_card(self):
        screen(self.guide, 'indent')['evidence'][0]['roots'] = ['concept/missing']
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_unknown_component_is_rejected(self):
        screen(self.guide, 'indent')['component']['type'] = 'placement-lab'
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_every_screen_needs_an_objective(self):
        del screen(self.guide, 'indent')['objective']
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_duplicate_screen_is_rejected(self):
        page = next(p for p in self.guide['pages'] if p['id'] == 'layout')
        page['storylines'][0]['screens'].append(dict(screen(self.guide, 'indent')))
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_broken_target_is_rejected(self):
        self.guide['pages'][0]['entries'][0]['target'] = {'page': 'layout', 'screen': 'nowhere'}
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def test_missing_concept_page_is_rejected(self):
        self.guide['concepts']['hanging']['screen'] = 'nowhere'
        with self.assertRaises(ValueError):
            render.validate(self.guide)

    def dial_scene(self):
        return {'type': 'scene', 'machine': 'dial', 'argues': '参数越多，越该用悬挂缩进。',
                'svg': '<svg viewBox="0 0 100 40"><rect class="sc-bar" x="0" y="0" width="10" height="10" data-k="few"/>'
                       '<rect class="sc-bar-hot" x="20" y="0" width="10" height="10" data-k="many"/></svg>',
                'dial': {'label': '参数个数', 'min': 1, 'max': 10, 'value': 3},
                'bands': [{'upto': 3, 'text': '对齐开括号', 'key': 'few', 'tick': False}, {'upto': 10, 'text': '悬挂缩进', 'key': 'many'}],
                'summary': [{'label': '悬挂缩进', 'text': '第一行括号后不放参数'}]}

    def test_canonical_screen_may_be_a_scene_with_summary(self):
        screen(self.guide, 'hanging')['component'] = self.dial_scene()
        render.validate(self.guide)
        del screen(self.guide, 'hanging')['component']['summary']
        self.rejects('概念预览')

    def code_compare(self):
        return {'type': 'code-compare', 'initial': 'args',
                'parts': [{'id': 'call', 'label': '函数名', 'text': '两种写法的函数名一样。'},
                          {'id': 'args', 'label': '参数', 'text': '参数的排法不同。'}],
                'listings': [{'id': 'aligned', 'label': '对齐开括号', 'lines': [{'text': 'foo = long_function_name(var_one,', 'part': 'call'}, {'text': '                         var_two)', 'part': 'args'}]},
                             {'id': 'hanging', 'label': '悬挂缩进', 'lines': [{'text': 'foo = long_function_name(', 'part': 'call'}, {'text': '    var_one, var_two)', 'part': 'args'}]}]}

    def test_code_compare_parts_must_appear_twice(self):
        screen(self.guide, 'indent')['component'] = self.code_compare()
        render.validate(self.guide)
        for line in screen(self.guide, 'indent')['component']['listings'][1]['lines']:
            line.pop('part')
        self.rejects('至少要在两种写法里出现')

    def test_link_markup_in_label_is_rejected(self):
        screen(self.guide, 'indent')['component']['rows'][0]['label'] = '[[hanging|悬挂缩进]]'
        self.rejects('标签与标题不解析')

    def add_mind_map(self):
        self.guide['pages'].append({'id': 'mind', 'kind': 'detail', 'title': '知识导图', 'subtitle': '术语之间的关系', 'parent': 'index',
                                    'storylines': [{'subject': '知识导图', 'screens': [
                                        {'id': 'mind-map', 'nav': '导图', 'title': '知识导图', 'objective': '看到术语之间的关系',
                                         'description': '术语按包含关系排成树。', 'role': 'navigation',
                                         'component': {'type': 'mind-map'}, 'evidence': []}]}]})
        self.guide['mind_map'] = {'page': 'mind', 'nodes': [{'id': 'layout', 'label': '代码布局'},
                                                            {'id': 'hanging', 'label': '悬挂缩进', 'parent': 'layout', 'concept': 'hanging'},
                                                            {'id': 'hanging-def', 'kind': 'sentence', 'tag': '定义', 'label': '续行比首行多缩进一层，左括号后不放参数', 'parent': 'hanging'},
                                                            {'id': 'indent', 'label': '四格缩进', 'parent': 'layout'}],
                                  'links': [{'from': 'hanging', 'to': 'indent', 'label': '续行也按四格'}]}
        return self.guide['mind_map']

    def test_mind_map_validates(self):
        self.add_mind_map()
        render.validate(self.guide)

    def test_mind_map_term_needs_a_sentence(self):
        mind = self.add_mind_map()
        mind['nodes'] = [n for n in mind['nodes'] if n['id'] != 'hanging-def']
        self.rejects('术语节点下至少挂一个句子节点')

    def test_mind_map_sentence_is_a_short_leaf(self):
        mind = self.add_mind_map()
        mind['nodes'].append({'id': 'under', 'label': '例子', 'parent': 'hanging-def'})
        self.rejects('句子节点下面不能再挂节点')
        mind['nodes'].pop()
        mind['nodes'][2]['label'] = '续行' * 41
        self.rejects('句子不超过 40 个汉字宽')

    def test_mind_map_long_label_goes_into_a_sentence(self):
        mind = self.add_mind_map()
        mind['nodes'][3]['label'] = '四格缩进：每一层缩进用四个空格而不是制表符'
        self.rejects('label 不超过 12 个汉字宽')

    def test_mind_map_must_cover_every_concept(self):
        mind = self.add_mind_map()
        mind['nodes'][1].pop('concept')
        self.rejects('知识导图缺少这些术语')

    def test_mind_map_parent_and_links_must_exist(self):
        mind = self.add_mind_map()
        mind['nodes'][2]['parent'] = 'nowhere'
        self.rejects('上级节点')
        mind['nodes'][2]['parent'] = 'layout'
        mind['links'][0]['to'] = 'nowhere'
        self.rejects('两端必须是不同的已有节点')

    def test_mind_map_has_one_root(self):
        mind = self.add_mind_map()
        mind['nodes'][2].pop('parent')
        self.rejects('只能有一个根节点')

    def test_dial_tick_must_be_boolean(self):
        scene = self.dial_scene()
        scene['bands'][0]['tick'] = 'no'
        screen(self.guide, 'hanging')['component'] = scene
        self.rejects('tick')

    def test_cards_dictionary_is_replaceable(self):
        cards = json.loads((SKILL / 'templates/cards.json').read_text(encoding='utf-8'))
        cards['card_types'] = [t for t in cards['card_types'] if t['id'] != 'concept']
        with tempfile.TemporaryDirectory() as tmp:
            alt = Path(tmp) / 'cards.json'
            alt.write_text(json.dumps(cards, ensure_ascii=False), encoding='utf-8')
            saved = render.CARDS
            render.CARDS = alt
            try:
                with self.assertRaises(ValueError):
                    render.validate(self.guide)
            finally:
                render.CARDS = saved


class RenderTests(unittest.TestCase):
    def test_render_is_self_consistent(self):
        guide = fixture.guide()
        render.validate(guide)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            render.render(guide, out)
            pages = {p['id'] for p in guide['pages']}
            for pid in pages:
                self.assertTrue((out / f'{pid}.html').is_file(), pid)
            for html in out.glob('*.html'):
                text = html.read_text(encoding='utf-8')
                parser = Links()
                parser.feed(text)
                for link in parser.links:
                    if re.match(r'^(https?:|mailto:|data:|#)', link):
                        continue
                    target = link.split('#')[0].split('?')[0]
                    self.assertTrue((out / target).exists(), f'{html.name} → {link}')
                self.assertIn('class="theme-toggle"', text)
                self.assertIn(guide['name'], text)
                for word in ('co' + 'kep', 'Ku' + 'bernetes', 'Ki' + 'ada'):
                    self.assertNotIn(word, text, f'{html.name} 带出了 {word}')


class ModelSceneTests(unittest.TestCase):
    """操作、输入：通用外壳配项目自带的模型脚本；脚本只算状态，不碰页面。"""

    def setUp(self):
        self.guide = fixture.guide()
        self.guide['models'] = {'sample-queue': 'scene-model.js'}
        self.saved = render.GUIDE_DIR
        render.GUIDE_DIR = SKILL / 'templates'

    def tearDown(self):
        render.GUIDE_DIR = self.saved

    def operate(self):
        return {'type': 'scene', 'machine': 'operate', 'argues': '满了再放就被拒绝。', 'model': 'sample-queue',
                'svg': '<svg viewBox="0 0 300 84"></svg>',
                'actions': [{'key': 'put', 'label': '放入', 'takes': True}, {'key': 'take', 'label': '取出'}],
                'args': {'label': '放什么', 'options': ['a', 'b', 'c', 'd']},
                'counters': [{'key': 'size', 'label': '队里'}],
                'plays': [{'label': '放满', 'text': '放到第四个时被拒绝。', 'steps': [['put', 'a'], ['put', 'b'], ['put', 'c'], ['put', 'd']]}]}

    def use(self, component):
        screen(self.guide, 'indent')['component'] = component
        return component

    def rejects(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            render.validate(self.guide)

    def test_operate_scene_validates_and_ships_its_model(self):
        self.use(self.operate())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'site'
            render.render(self.guide, out)
            self.assertTrue((out / 'models/sample-queue.js').is_file())
            self.assertIn('<script defer src="models/sample-queue.js"></script>', (out / 'layout.html').read_text(encoding='utf-8'))
            self.assertNotIn('models/', (out / 'index.html').read_text(encoding='utf-8'))

    def test_model_must_be_registered(self):
        self.use(self.operate())['model'] = 'other'
        self.rejects('没有在 models 里登记')

    def test_model_may_not_touch_the_page(self):
        self.use(self.operate())
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'scene-model.js'
            bad.write_text((SKILL / 'templates/scene-model.js').read_text(encoding='utf-8') + "\ndocument.title = 'x';\n", encoding='utf-8')
            render.GUIDE_DIR = Path(tmp)
            self.rejects('不能用 document')

    def test_play_steps_name_declared_actions(self):
        self.use(self.operate())['plays'][0]['steps'].append(['flush'])
        self.rejects('剧本「放满」')

    def test_actions_with_arguments_need_options(self):
        self.use(self.operate()).pop('args')
        self.rejects('带参数的动作需要 args')

    def test_input_scene_needs_presets(self):
        self.use({'type': 'scene', 'machine': 'input', 'argues': '换一个输入，队里的东西跟着变。', 'model': 'sample-queue',
                  'svg': '<svg viewBox="0 0 300 84"></svg>', 'input': {'label': '输入', 'value': 'ab', 'pattern': '[a-z]'},
                  'choice': {'label': '容量', 'value': '3', 'options': [{'key': '2', 'label': '2'}, {'key': '3', 'label': '3'}]},
                  'presets': ['ab', 'abcd']})
        render.validate(self.guide)
        screen(self.guide, 'indent')['component']['presets'] = ['ab']
        self.rejects('预设')

    def test_dial_with_discrete_values(self):
        dial = {'type': 'scene', 'machine': 'dial', 'argues': '跨几个数量级的参数走离散取值。',
                'svg': '<svg viewBox="0 0 100 40"><rect class="sc-bar" x="0" y="0" width="10" height="10" data-min="10" data-max="10"/></svg>',
                'dial': {'label': '规模', 'values': [10, 1000, 100000], 'labels': ['10', '1000', '10 万'], 'value': 1000},
                'bands': [{'upto': 10, 'text': '小'}, {'upto': 1000, 'text': '中'}, {'upto': 100000, 'text': '大'}]}
        self.use(dial)
        render.validate(self.guide)
        dial['dial']['values'] = [10, 5, 100000]
        self.rejects('values')
        dial['dial']['values'] = [10, 1000, 100000]
        dial['dial']['labels'] = ['10']
        self.rejects('labels')


class TokenTests(unittest.TestCase):
    def test_visual_tokens_follow_deck_template(self):
        spec = importlib.util.spec_from_file_location('check_tokens', SKILL / 'scripts/check_tokens.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.main(), 0)


if __name__ == '__main__':
    unittest.main()
