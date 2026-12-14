# -*- coding: utf-8 -*-
"""gd5a7c34e: «Магнит альянс» -> «Магнит Альянс» в eco.share (как в ЕГРЮЛ и в профиле): правка
одного регистра, которую review.py считает уже примененной. Без ключа — сухой прогон."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OLD = '100% долей ООО «Магнит альянс», которому принадлежит около 29,7% акций ПАО «Магнит»'
NEW = OLD.replace('Магнит альянс', 'Магнит Альянс')
p = os.path.join(ROOT, 'static', 'data', 'pending.json')
data = json.load(open(p, encoding='utf-8'))   # читается прямо перед записью
c = next(c for c in data['cards'] if c.get('id') == 'gd5a7c34e')
if c['eco']['share'] == NEW:
    print('уже применено'); sys.exit(0)
assert c['eco']['share'] == OLD, c['eco']['share']
c['eco']['share'] = NEW
print('eco.share: регистр имени исправлен')
if '--write' in sys.argv:
    json.dump(data, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
