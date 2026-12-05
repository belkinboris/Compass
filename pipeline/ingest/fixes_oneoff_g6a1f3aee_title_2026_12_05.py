# -*- coding: utf-8 -*-
"""Разовая правка, 5 декабря 2026: заголовок карточки очереди g6a1f3aee (ЛУКОЙЛ, 12,5% КТК-Р).
Владелец в чате: «в заголовке напишем „у своей иностранной дочерней компании“ и в карте и в посте».
Продавец, LUKOIL International GmbH, на 100% принадлежит ЛУКОЙЛу (law/eco карточки).
Без ключа — сухой прогон, запись — --write; потом send_drafts.py --resend g6a1f3aee --write.
"""
import json, os, sys
PENDING = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'pending.json')
OLD = 'ЛУКОЙЛ покупает 12,5% КТК-Р у LUKOIL International'
NEW = 'ЛУКОЙЛ покупает 12,5% КТК-Р у своей иностранной дочерней компании'

pend = json.load(open(PENDING, encoding='utf-8'))        # перечитываем прямо перед записью
c = next(x for x in pend['cards'] if x['id'] == 'g6a1f3aee')
assert c['title'] in (OLD, NEW), c['title']
print(c['title'], '->', NEW)
if '--write' in sys.argv:
    c['title'] = NEW
    json.dump(pend, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('записано')
