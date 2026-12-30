# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (приток), очередь pending.json.

g1c9d62dd («Моторика» купила Региональный реабилитационный центр): заметка этапа
дословно повторяла «Коммерсантъ» и обрывалась многоточием — пересказана своими словами.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_START = 'Крупный производитель средств реабилитации и протезов группа'
NOTE = '«Моторика» сообщила, что купила ставропольское ООО «Региональный реабилитационный центр»; цену и условия компания не назвала.'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g1c9d62dd']
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['note'] == NOTE or ev['note'].startswith(OLD_START), ev['note']
    changed = ev['note'] != NOTE
    print('g1c9d62dd events[0]:', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev['note'] = NOTE
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
