# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 10а), очередь pending.json.

g62e25e21 (Максим Пустовой / Givon AI): дата карточки и этапа — годом. 16 декабря — день
публикации АБН и «Русского венчура»; дня сделки нет ни в одном источнике, в ЕГРЮЛ инвестора
еще нет (docs/card_status_dates.md; замечание второго чтения). Отметка date_basis=publication
снимается вместе с днем.

Почему не FIXES: review.py принимает дату только в виде ГГГГ-ММ-ДД.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g62e25e21']
    if card['date'] == '2026' and not card.get('date_basis'):
        print('g62e25e21 date: уже актуально')
        return
    assert card['date'] == '2026-12-16' and card.get('date_basis') == 'publication', (card['date'], card.get('date_basis'))
    assert len(card['events']) == 1 and card['events'][0]['date'] == '2026-12-16', card['events']
    print('g62e25e21 date: 2026-12-16 -> 2026 (и у этапа); date_basis: publication -> нет')
    if write:
        card['date'] = '2026'
        card['events'][0]['date'] = '2026'
        card.pop('date_basis', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
