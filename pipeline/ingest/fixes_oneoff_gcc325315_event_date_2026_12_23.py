# -*- coding: utf-8 -*-
"""Разовая правка, 23 декабря 2026 (приток, шаг 10, приемка), очередь pending.json.

gcc325315 (ООО «СЗ Селенга» / ООО «Люсиновская 57», бывший кинотеатр «Правда»), этап «Сделка
завершена»: день этапа — 21 декабря 2026 (Ведомости: «По данным «СПАРК-Интерфакса», сделка была
закрыта 21 декабря»; запись ЕГРЮЛ о новом участнике — того же дня), а не 23 декабря, день
статьи. Дата карточки уже 2026-12-21 с date_basis registry. Заметку этапа переписала вычитка
(data/inbox/proofread/2026-12-23-gcc325315-acceptance.json).

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'gcc325315'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    assert card['date'] == '2026-12-21' and card.get('date_basis') == 'registry', card['date']
    ev = card['events'][0]
    assert ev['date'] in ('2026-12-23', '2026-12-21'), ev['date']
    changed = ev['date'] != '2026-12-21'
    print(ID, 'events[0].date:', '2026-12-23 -> 2026-12-21' if changed else 'уже актуально')
    if changed and write:
        ev['date'] = '2026-12-21'
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
