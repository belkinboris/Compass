# -*- coding: utf-8 -*-
"""Пост о закрытии ВТБ / WB Банк (c51d0bb64): ссылка на наш пост о допэмиссии (владелец,
29 декабря 2026) и предмет — миноритарная доля, а не банк целиком.

    python3 pipeline/ingest/fixes_oneoff_c51d0bb64_related_post_2026_12_29.py [--write]
"""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'static', 'data', 'deals_promoted.json')
data = json.load(open(PATH, encoding='utf-8'))
deal = next(d for d in data['deals'] if d['id'] == 'c51d0bb64')
event = next(e for e in deal['events'] if e.get('id') == 'c51d0bb64-closed')
assert event['snapshot']['asset'] == 'ООО «ВБ Банк» (WB Банк)' and 'related_post' not in event
assert data['telegram_posts']['g05c1fb62'] == 333
event['snapshot']['asset'] = 'миноритарная доля в WB Банке и финтех-активах Wildberries & Russ'
event['related_post'] = ['Деньги на покупку ВТБ привлек через', 'допэмиссию', 'https://t.me/projectcompassru/333']
if '--write' in sys.argv:
    json.dump(data, open(PATH, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
