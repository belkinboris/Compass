# -*- coding: utf-8 -*-
"""g984757b2: день перехода знаков «Трансаэро» к S7 в источнике не назван («в начале декабря») —
дата карточки и события годом; заметка события своими словами вместо обрезанного анонса.
Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTE = ('По данным «СПАРК-Интерфакс», в начале декабря 2026 года пять товарных знаков бренда «Трансаэро» '
        'перешли к группе S7. Представитель S7 это подтвердил, подробностей не привел.')
p = os.path.join(ROOT, 'static', 'data', 'pending.json')
data = json.load(open(p, encoding='utf-8'))
for c in data['cards']:
    if c.get('id') == 'g984757b2':
        ev = c['events'][0]
        if ev['date'] == '2026' and ev['note'] == NOTE:
            print('уже применено'); sys.exit(0)
        assert ev['kind'] == 'closed' and ev['date'] == '2026-12-14' and c['date'] == '2026-12-14', (ev, c['date'])
        ev['date'] = '2026'; c['date'] = '2026'; ev['note'] = NOTE
        print('date, events[0].date 2026-12-14 -> 2026; events[0].note переписана')
        if '--write' in sys.argv:
            json.dump(data, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            print('ЗАПИСАНО')
        sys.exit(0)
print('карточка не найдена'); sys.exit(1)
