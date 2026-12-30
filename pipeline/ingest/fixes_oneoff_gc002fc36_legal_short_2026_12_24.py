# -*- coding: utf-8 -*-
"""Профиль gc002fc36 (Фонд имени Виктора Еремеева, ИНН 6162089518): имя с правовой формой.
party_legal_names.py работает только с карточками базы, а карточки g9f4b4aeb и g9f4b4ae5 еще в
очереди; к тому же форма фонда (общественно полезный фонд) не из списка party_legal_names.legal_short().
Значение — сокращенное имя из ЕГРЮЛ (API-ФНС): «ОПФРП ИМЕНИ В. ЕРЕМЕЕВА», в обычном регистре.
Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
NEW = 'ОПФРП имени В. Еремеева'
data = json.load(open(P, encoding='utf-8'))          # читается прямо перед записью
c = data['companies']['gc002fc36']
assert c['name'] == 'Фонд имени Виктора Еремеева', c['name']
if c.get('legal_short') == NEW:
    print('уже применено'); sys.exit(0)
assert c.get('legal_short') is None, c.get('legal_short')
print('gc002fc36 legal_short ->', NEW)
if '--write' in sys.argv:
    c['legal_short'] = NEW
    json.dump(data, open(P, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
