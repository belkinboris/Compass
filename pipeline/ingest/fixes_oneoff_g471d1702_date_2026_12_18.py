# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 10), очередь pending.json.

g471d1702 (ПО «ТОК» / ДОМ.РФ, участок в Саперном): дата карточки — годом. 17 декабря — день
публикации «Делового Петербурга»; дня протокола комиссии в источниках нет
(docs/card_status_dates.md; замечание приемки).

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
    card = {c['id']: c for c in data['cards']}['g471d1702']
    if card['date'] == '2026' and not card.get('date_basis'):
        print('g471d1702 date: уже актуально')
        return
    assert card['date'] == '2026-12-17' and not card.get('date_basis'), (card['date'], card.get('date_basis'))
    print('g471d1702 date: 2026-12-17 -> 2026')
    if write:
        card['date'] = '2026'
        card.pop('date_basis', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
