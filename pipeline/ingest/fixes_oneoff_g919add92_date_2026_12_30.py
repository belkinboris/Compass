# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (приемка), очередь pending.json.

g919add92 (собственники РМК / ХРЭБ флота): дата карточки и этапа «Сделка завершена» — годом.
30 декабря — день публикации «Ведомостей»; губернатор сказал только «в декабре» («В декабре решения
корпоративные приняты, приобретена ХРЭБ…»), дня сделки нет ни в одном источнике, в ЕГРЮЛ записи о
новом акционере нет. Правило — docs/card_status_dates.md, «Нет дня — только год»; тот же случай —
fixes_oneoff_g61390795_date_2026_12_18.py. Отметка date_basis=announcement снимается вместе с днем.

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
    card = {c['id']: c for c in data['cards']}['g919add92']
    events = card.get('events') or []
    if card['date'] == '2026' and not card.get('date_basis'):
        print('g919add92 date: уже актуально')
        return
    assert card['date'] == '2026-12-30' and card.get('date_basis') == 'announcement', (card['date'], card.get('date_basis'))
    assert len(events) == 1 and events[0].get('kind') == 'closed' and events[0].get('date') == '2026-12-30', events
    print('g919add92 date: 2026-12-30 -> 2026; events[0].date: 2026-12-30 -> 2026; date_basis: announcement -> нет')
    if write:
        card['date'] = '2026'
        events[0]['date'] = '2026'
        card.pop('date_basis', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
