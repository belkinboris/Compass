# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, приемка), очередь pending.json.

g62e25e21 (Максим Пустовой / Givon AI): заметка этапа была обрывком статьи АБН
(многоточие на середине, буква «е» с точками, 26 слов подряд из источника) —
пересказана целиком.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_START = 'Инвестор Максим Пустовой вош'
NOTE = ('Максим Пустовой получил 4% Givon AI за 3 млн ₽. Компания при этом оценена в 75 млн ₽ с учетом '
        'полученных денег. Это вторая сделка первого раунда: раньше такую же долю за те же деньги получил '
        'фонд brainbox_I.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g62e25e21']
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['note'] == NOTE or ev['note'].startswith(OLD_START), ev['note']
    changed = ev['note'] != NOTE
    print('g62e25e21 events[0].note:', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev['note'] = NOTE
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
