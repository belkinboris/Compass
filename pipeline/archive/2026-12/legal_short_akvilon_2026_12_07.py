# -*- coding: utf-8 -*-
"""Приток 7 декабря 2026, карточка gb2fc85d3: имя с правовой формой у нового профиля
группы «Аквилон» (geb8b4e4e). Приемка завела профиль с ИНН 2901209523 (ООО СЗ
«Аквилон-Инвест», API-ФНС), но `legal_short` не встал, а `party_legal_names.py`
работает только с карточками базы — эта еще в очереди.

    python3 pipeline/archive/2026-12/legal_short_akvilon_2026_12_07.py [--write]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID, NEW = 'geb8b4e4e', 'ООО СЗ «Аквилон-Инвест»'

data = json.load(open(DATA, encoding='utf-8'))      # читаем прямо перед записью
c = data['companies'][CID]
assert c['name'] == 'Группа «Аквилон»', c['name']
if c.get('legal_short') == NEW:
    print('уже записано')
else:
    assert not c.get('legal_short'), c.get('legal_short')
    print('%s legal_short: None -> %s' % (CID, NEW))
    if '--write' in sys.argv:
        c['legal_short'] = NEW
        json.dump(data, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')
