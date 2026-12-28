# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, шаг 9), очередь pending.json.

g58971980 (Sinopec / НИПИГАЗ): заметка этапа events[0] — обрезанный на
полуслове кусок статьи Интерфакса с «указом»; документ — распоряжение
№ 469-рп. Заметка переписана своими словами, источник этапа — портал
правовой информации.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_HEAD = 'Президент РФ Владимир Путин своим указом разрешил Soihl Hong Kong Holding Limited'
NOTE = ('Распоряжение президента № 469-рп от 8 декабря 2026 года разрешает Soihl Hong Kong Holding Limited купить '
        '28 236 обыкновенных акций АО «НИПИгазпереработка» у Soihl Cyprus Investment Limited. Обе компании '
        'принадлежат Sinopec.')
SRC = ['Официальный интернет-портал правовой информации', 'http://publication.pravo.gov.ru/document/0001202612080020']


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g58971980']
    ev = card['events'][0]
    assert ev['kind'] == 'approval' and ev['date'] == '2026-12-08', ev
    assert ev['note'].startswith(OLD_HEAD) or ev['note'] == NOTE, ev['note']
    changed = ev['note'] != NOTE
    print('g58971980 events[0].note:', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev['note'], ev['source'] = NOTE, SRC
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
