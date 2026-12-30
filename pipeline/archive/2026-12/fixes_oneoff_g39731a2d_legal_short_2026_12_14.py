# -*- coding: utf-8 -*-
"""Профиль g33cc8662 («Конструктив Девелопмент», ИНН 2461048015): имя с правовой формой.
party_legal_names.py работает только с карточками базы, а карточка g39731a2d еще в очереди;
значение — party_legal_names.legal_short() от строки ЕГРЮЛ 'ООО СЗ "КОНСТРУКТИВ ДЕВЕЛОПМЕНТ"'.
Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import party_legal_names as pln
P = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
data = json.load(open(P, encoding='utf-8'))
c = data['companies']['g33cc8662']
new = pln.legal_short(c['name'], 'ООО СЗ "КОНСТРУКТИВ ДЕВЕЛОПМЕНТ"')
if c.get('legal_short') == new:
    print('уже применено'); sys.exit(0)
assert c.get('legal_short') is None and new, (c.get('legal_short'), new)
print('g33cc8662 legal_short ->', new)
if '--write' in sys.argv:
    c['legal_short'] = new
    json.dump(data, open(P, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
