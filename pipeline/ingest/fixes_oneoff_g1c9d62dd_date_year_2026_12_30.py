# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (приток), очередь pending.json.

g1c9d62dd («Моторика» купила Региональный реабилитационный центр): дня сделки не называет
ни один источник («Коммерсантъ» 30.12 — день публикации; в ЕГРЮЛ нового участника еще нет).
По правилу «нет дня — только год» (docs/card_status_dates.md) в `date` и `events[0].date` — год,
`date_basis` (publication) снят. `review.py` год не переносит — разовый скрипт.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g1c9d62dd']
    if card['date'] == '2026':
        print('уже записано')
        return
    assert card['date'] == '2026-12-30' and card.get('date_basis') == 'publication', card['date']
    assert len(card['events']) == 1 and card['events'][0]['date'] == '2026-12-30', card['events']
    print('date, events[0].date: 2026-12-30 -> 2026; date_basis снят')
    if write:
        card['date'] = '2026'
        card['events'][0]['date'] = '2026'
        card.pop('date_basis', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
