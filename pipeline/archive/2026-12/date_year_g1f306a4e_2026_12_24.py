# -*- coding: utf-8 -*-
"""Приток 24 декабря 2026, карточка g1f306a4e (очередь, pending.json): дата — годом.

Дня сделки ПСМ/«УК БЭМП» не называет ни один источник (BigpowerNews 23.12, Energyland и
Atomic Capital 24.12 — дни публикаций; в ЕГРЮЛ ПСМ еще нет). По правилу «нет дня — только год»
(docs/card_status_dates.md) в `date` и `events[0].date` — год. Заодно запись события: вместо куска
поста — наша фраза, источник — первая публикация. `review.py` год не переносит — разовый скрипт.

    python3 pipeline/archive/2026-12/date_year_g1f306a4e_2026_12_24.py [--write]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')

data = json.load(open(PENDING, encoding='utf-8'))    # читаем прямо перед записью
card = [c for c in data['cards'] if c['id'] == 'g1f306a4e'][0]
if card['date'] == '2026':
    print('уже записано')
else:
    assert card['date'] == '2026-12-24' and card['events'][0]['date'] == '2026-12-24'
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed'
    print('date, events[0].date: 2026-12-24 -> 2026; events[0].note и source — заменены')
    if '--write' in sys.argv:
        card['date'] = '2026'
        ev = card['events'][0]
        ev['date'] = '2026'
        ev['note'] = 'ПСМ сообщила о покупке 60% ООО «Управляющая компания БЭМП».'
        ev['source'] = ['BigpowerNews', 'https://www.bigpowernews.ru/news/document128260.phtml']
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')
