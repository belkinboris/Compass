# -*- coding: utf-8 -*-
"""Разовая правка, 24 декабря 2026 (приток), очередь pending.json.

ga900e320 («Глоракс», выкуп собственных акций): заметка этапа дословно повторяла
«Коммерсантъ» — пересказана; день этапа — день покупки по сообщению компании
(23 декабря), а не день статьи.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_START = 'ПАО «Глоракс» приобрело 6,6 млн собственных акций.'
NOTE = ('«Глоракс» выкупил 6 669 190 своих акций (2,36% капитала) по 44,57 ₽ за штуку у акционеров, '
        'которые не согласились с присоединением дочернего застройщика НТВО и потребовали выкупа.')
SOURCE = ['Smart-Lab, сообщение компании на ленте раскрытия', 'https://smart-lab.ru/forum/GLRX']


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['ga900e320']
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['note'] == NOTE or ev['note'].startswith(OLD_START), ev['note']
    changed = ev['note'] != NOTE or ev['date'] != '2026-12-23'
    print('ga900e320 events[0]:', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev['note'] = NOTE
        ev['date'] = '2026-12-23'
        ev['source'] = SOURCE
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
