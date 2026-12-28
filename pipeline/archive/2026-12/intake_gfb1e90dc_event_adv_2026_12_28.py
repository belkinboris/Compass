# -*- coding: utf-8 -*-
"""Приток 28 декабря 2026, gfb1e90dc (в очереди pending.json): пересказ в events[0].note
(черновик принес обрывок статьи слово в слово) и консультант сделки в law.adv — review.py
эти поля не пишет. Без ключа — сухой прогон, запись — --write."""
import json, sys
P = 'static/data/pending.json'
NOTE = ('Parus Asset Management сообщила, что купила строящийся складской комплекс класса А '
        'в Красноярске площадью около 200 000 кв. м. День закрытия компания не назвала.')
ADV = [['Консультант сделки', 'NF Group', 'Какую сторону консультировала, не раскрыто. Источник: Ведомости']]
p = json.load(open(P, encoding='utf-8'))
c = next(x for x in p['cards'] if x['id'] == 'gfb1e90dc')
assert c['events'][0]['note'].startswith('Управляющая компания Parus Asset Management закрыла сделку'), c['events'][0]['note']
assert c['law']['adv'] == [], c['law']['adv']
c['events'][0]['note'] = NOTE
c['law']['adv'] = ADV
if '--write' in sys.argv:
    json.dump(p, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('записано')
else:
    print('сухой прогон')
