# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 10), очередь pending.json.

g9f87ccde (Chevron / «Западная Курна — 2»): первым источником стоял «Коммерсантъ» с заголовком
«Chevron купил…», который спорит со статусом карточки. Первоисточник слов Алекперова —
«Интерфакс»; он переставлен на первое место (первый источник идет в пост).

Почему не FIXES: порядок списка src таблицей не правится (поле аддитивное).
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
IF = 'https://www.interfax.ru/business/1134979'
KOM = 'https://www.kommersant.ru/doc/9182545'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g9f87ccde']
    src = card['src']
    urls = [s[1] for s in src]
    if urls[0] == IF:
        print('g9f87ccde src: уже актуально')
        return
    assert urls[0] == KOM and IF in urls, urls
    print('g9f87ccde src: «Интерфакс» -> первым')
    if write:
        src.insert(0, src.pop(urls.index(IF)))
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
