# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 10а), очередь pending.json.

g61390795 («Просвещение» / IThub и Ultimate Education): дата карточки — годом. 18 декабря — день
публикации «Ведомостей» («Стороны, по его словам, уже подписали сделку»); дня подписания нет ни в
одном источнике (docs/card_status_dates.md; замечание второго чтения, два круга подряд).
Отметка date_basis=announcement, поставленная приемкой, снимается вместе с днем.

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
    card = {c['id']: c for c in data['cards']}['g61390795']
    if card['date'] == '2026' and not card.get('date_basis'):
        print('g61390795 date: уже актуально')
        return
    assert card['date'] == '2026-12-18' and card.get('date_basis') == 'announcement', (card['date'], card.get('date_basis'))
    assert not card.get('events'), card.get('events')
    print('g61390795 date: 2026-12-18 -> 2026; date_basis: announcement -> нет')
    if write:
        card['date'] = '2026'
        card.pop('date_basis', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
