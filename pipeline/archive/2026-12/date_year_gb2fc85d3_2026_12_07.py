# -*- coding: utf-8 -*-
"""Приток 7 декабря 2026, карточка gb2fc85d3 (очередь, pending.json): дата — годом.

Второе чтение: 7 декабря — день заметки «Делового Петербурга» («приобрела… сообщили
в пресс-службе»), дня сделки источник не называет. По правилу «нет дня — только год»
(docs/card_status_dates.md) в `date` и `events[0].date` остается год; `date_basis`
(announcement), поставленный при приемке, снимается — у года основания дня нет.
`review.py` год не переносит, поэтому разовый скрипт.

    python3 pipeline/archive/2026-12/date_year_gb2fc85d3_2026_12_07.py [--write]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')

data = json.load(open(PENDING, encoding='utf-8'))    # читаем прямо перед записью
card = [c for c in data['cards'] if c['id'] == 'gb2fc85d3'][0]
if card['date'] == '2026':
    print('уже записано')
else:
    assert card['date'] == '2026-12-07' and card['events'][0]['date'] == '2026-12-07'
    assert card.get('date_basis') == 'announcement'
    print('date, events[0].date: 2026-12-07 -> 2026; date_basis: announcement -> снят')
    if '--write' in sys.argv:
        card['date'] = '2026'
        card['events'][0]['date'] = '2026'
        del card['date_basis']
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')
