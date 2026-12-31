# -*- coding: utf-8 -*-
"""gf29a1c64 (Target AI): строка «Продавец» поста — чей это фонд (владелец, 31 декабря 2026: обновить пост).
РИА Новости, 30.12.2026: «Продавцом доли выступил корпоративный венчурный фонд ПАО "ВымпелКом" — ООО "Хайв"».

Запуск: python3 pipeline/ingest/fixes_oneoff_gf29a1c64_post_seller_2026_12_31.py [--write]
"""
import json
import sys

P = 'static/data/pending.json'
NEW = 'ООО «Хайв» (венчурный фонд «ВымпелКома»)'
b = json.load(open(P, encoding='utf-8'))
c = [c for c in b['cards'] if c['id'] == 'gf29a1c64'][0]
assert c['seller'] == 'ООО «Хайв»' and c.get('post_seller') in (None, NEW)
print(c.get('post_seller'), '->', NEW)
if '--write' in sys.argv:
    c['post_seller'] = NEW
    json.dump(b, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
