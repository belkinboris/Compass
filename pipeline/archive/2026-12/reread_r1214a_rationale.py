# -*- coding: utf-8 -*-
"""Вычитка 14 декабря 2026, партия r1214a: g97d9fa60 eco.rationale начиналась с «В сообщении о закрытии…» —
test_rationale_does_not_retell_the_article. Смысл и слова «Русагро» те же, меняется только начало фразы.
Без ключа — сухой прогон; --write перечитывает базу прямо перед записью."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = ('В сообщении о закрытии сделки «Русагро» написала, что с «Агро-Белогорьем» выйдет на второе место в России '
       'по выпуску свинины и получит синергию между сельскохозяйственным и мясным бизнесом группы.')
NEW = ('По словам «Русагро» (сообщение о закрытии сделки), с «Агро-Белогорьем» группа выйдет на второе место в России '
       'по выпуску свинины и получит синергию между сельскохозяйственным и мясным бизнесом.')
raw = open(DATA, encoding='utf-8').read()
base = json.loads(raw)
d = next(x for x in base['deals'] if x['id'] == 'g97d9fa60')
cur = d['eco'].get('rationale')
if cur == NEW:
    print('Уже применено'); sys.exit(0)
assert cur == OLD, cur
if '--write' not in sys.argv:
    print('Сухой прогон: 1 правка'); sys.exit(0)
d['eco']['rationale'] = NEW
with open(DATA, 'w', encoding='utf-8') as f:
    f.write(json.dumps(base, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
print('ЗАПИСАНО: 1 правка')
