"""A minimal book-guide source used by the tests: three pages, one claim chain, no external platform."""
import copy

SECTION = {'id': 'source_section/indentation', 'type': 'source_section', 'name': '缩进',
           'fields': {'document': 'PEP 8', 'section': 'Indentation', 'summary': '每级缩进四个空格；续行要么对齐开括号，要么用悬挂缩进。'}}
CONCEPT = {'id': 'concept/hanging-indent', 'type': 'concept', 'name': '悬挂缩进',
           'fields': {'name': '悬挂缩进', 'description': '括号里第一行不放参数，后续行统一多缩进一级。', 'aliases': []}}


def guide():
    g = {
        'version': 2, 'name': '示例风格指南', 'title': '示例风格指南 · 网页书', 'organization': 'book', 'evidence_mode': 'source',
        'map_page': 'lecture-map',
        'sources': {},
        'knowledge': {
            'cards': {SECTION['id']: SECTION, CONCEPT['id']: CONCEPT},
            'edges': {'e1': {'from': CONCEPT['id'], 'to': SECTION['id'], 'kind': 'flow', 'relation': 'supported_by', 'reason': '原文定义', 'trace': 'forward'}},
            'provenance': {SECTION['id']: {'origin': 'PEP 8', 'sources': []}, CONCEPT['id']: {'origin': 'PEP 8', 'sources': []}},
        },
        'concepts': {'hanging': {'label': '悬挂缩进', 'page': 'layout', 'screen': 'hanging', 'category': 'foundation', 'mentions': []}},
        'references': {},
        'terminology': {'hanging': {'label': '悬挂缩进', 'aliases': ['悬挂式缩进']}},
        'mainline': [{'label': '代码布局', 'start': 'layout'}],
        'pages': [
            {'id': 'index', 'kind': 'home', 'title': '示例风格指南', 'subtitle': '开场', 'home_intro': '代码被读的次数远多于被写的次数。',
             'entries': [{'title': '开始', 'description': '从代码布局读起', 'target': {'page': 'layout', 'screen': 'indent'}}]},
            {'id': 'layout', 'kind': 'detail', 'title': '代码布局', 'subtitle': '缩进与续行', 'parent': 'index',
             'storylines': [{'subject': '缩进', 'screens': [
                 {'id': 'indent', 'nav': '每级四格', 'title': '每级缩进用四个空格', 'objective': '知道缩进的基本单位',
                  'description': '每级缩进用四个空格。续行有两种写法。', 'role': 'capability',
                  'component': {'type': 'reference-table', 'rows': [{'label': '基本单位', 'text': '四个空格'}, {'label': '续行', 'text': '对齐开括号或悬挂缩进'}]},
                  'evidence': [{'id': 'c1', 'quote': '每级缩进用四个空格。', 'roots': [SECTION['id']], 'edges': []}]},
                 {'id': 'hanging', 'nav': '悬挂缩进', 'title': '悬挂缩进', 'objective': '分清两种续行写法',
                  'description': '悬挂缩进时，第一行括号后不放参数。', 'role': 'definition',
                  'component': {'type': 'condition-matrix', 'states': [
                      {'label': '对齐开括号', 'title': '对齐开括号', 'subject': '续行', 'checks': [{'label': '第一行放参数', 'passed': True}]},
                      {'label': '悬挂缩进', 'title': '悬挂缩进', 'subject': '续行', 'checks': [{'label': '第一行放参数', 'passed': False}]}]},
                  'evidence': [{'id': 'c2', 'quote': '悬挂缩进时，第一行括号后不放参数。', 'roots': [CONCEPT['id']], 'edges': ['e1']}]},
             ]}],
             'next': {'bridge': '布局之后看全书的结构。', 'label': '讲解纵览', 'target': {'page': 'lecture-map', 'screen': 'map'}}},
            {'id': 'lecture-map', 'kind': 'detail', 'title': '讲解纵览', 'subtitle': '全部页面', 'parent': 'index',
             'storylines': [{'subject': '纵览', 'screens': [
                 {'id': 'map', 'nav': '纵览', 'title': '讲解纵览', 'objective': '看到全部页面', 'description': '全部页面一览。', 'role': 'navigation',
                  'component': {'type': 'page-map'}, 'evidence': []}]}]},
        ],
    }
    return copy.deepcopy(g)
