# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 10а), очередь pending.json.

g9f87ccde (Chevron / «Западная Курна — 2»): дата карточки и этапа — годом. 11 декабря — день,
когда Алекперов рассказал о разрешении OFAC («Интерфакс»); дня самого разрешения нет ни в
одном источнике (docs/card_status_dates.md, «Нет дня — только год»; замечание второго чтения).

Почему не FIXES: review.py принимает дату только в виде ГГГГ-ММ-ДД, а events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g9f87ccde']
    ev = card['events'][0]
    if card['date'] == '2026' and ev['date'] == '2026':
        print('g9f87ccde date: уже актуально')
        return
    assert card['date'] == '2026-12-11' and ev['kind'] == 'approval' and ev['date'] == '2026-12-11', (card['date'], ev)
    print('g9f87ccde date, events[0].date: 2026-12-11 -> 2026')
    if write:
        card['date'] = ev['date'] = '2026'
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
