# -*- coding: utf-8 -*-
"""Второе чтение (повторное) 12 декабря 2026, ge5894f78 (ЕКГФ): фраза о спешке до 1 января 2027 года в
eco.context стояла фактом и без автора; в «Коммерсанте» это допущение консультанта Ивана Пешкова о рынке.
Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается перед записью."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD = ('Владельцы компаний сейчас торопятся закрыть продажи до 1 января 2027 года: с этой даты предельная ставка '
       'НДФЛ при продаже долей вырастет с 15% до 22%.')
NEW = ('Консультант по M&A Иван Пешков не исключает, что собственники бизнеса могут спешить со сделками до '
       '1 января 2027 года: с этой даты предельная ставка НДФЛ при продаже долей вырастет с 15% до 22%.')
data = json.load(open(PENDING, encoding='utf-8'))
c = {x['id']: x for x in data['cards']}['ge5894f78']
ctx = c['eco']['context']
if NEW in ctx:
    print('нечего менять')
else:
    assert ctx.count(OLD) == 1, ctx
    c['eco']['context'] = ctx.replace(OLD, NEW)
    if '--write' in sys.argv:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон.')
