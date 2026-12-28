# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 9), очередь pending.json.

g9f87ccde (Chevron / «Западная Курна — 2»): черновик поставил этап «Сделка завершена» по
заголовку «Коммерсанта». Первоисточник («Интерфакс») говорит о разрешении OFAC, закрытие
не подтверждено — этап заменен на согласование.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
NEW = {'kind': 'approval', 'date': '2026-12-11', 'title': 'OFAC разрешил сделку',
       'note': 'Основатель ЛУКОЙЛа Вагит Алекперов сообщил, что OFAC разрешил Chevron приобрести долю компании '
               'в проекте «Западная Курна — 2». Дату разрешения он не назвал.',
       'source': ['Интерфакс', 'https://www.interfax.ru/business/1134979']}


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g9f87ccde']
    evs = card['events']
    assert len(evs) == 1, evs
    if evs[0] == NEW:
        print('g9f87ccde events[0]: уже актуально')
        return
    assert evs[0]['kind'] == 'closed' and evs[0]['date'] == '2026-12-11', evs[0]
    print('g9f87ccde events[0]: closed -> approval')
    if write:
        evs[0] = NEW
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
