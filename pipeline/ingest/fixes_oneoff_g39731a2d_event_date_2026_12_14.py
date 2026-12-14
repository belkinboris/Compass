# -*- coding: utf-8 -*-
"""g39731a2d: день события «Сделка завершена» — 1 июля 2026 (регистрация права,
выписка Росреестра по НГС24), а не день публикации 14 декабря. Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for name in ('pending.json', 'deals_promoted.json'):
    p = os.path.join(ROOT, 'static', 'data', name)
    data = json.load(open(p, encoding='utf-8'))
    for c in data.get('cards') or data.get('deals') or []:
        if c.get('id') == 'g39731a2d':
            ev = c['events'][0]
            if ev['date'] == '2026-07-01':
                print('уже применено'); sys.exit(0)
            assert ev['kind'] == 'closed' and ev['date'] == '2026-12-14', ev
            ev['date'] = '2026-07-01'
            print(name, 'events[0].date 2026-12-14 -> 2026-07-01')
            if '--write' in sys.argv:
                json.dump(data, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                print('ЗАПИСАНО')
            sys.exit(0)
print('карточка не найдена'); sys.exit(1)
