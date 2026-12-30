# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (приток), очередь pending.json.

g1c9d62dd: покупатель «Моторика» стоял текстом — привязан к профилю g523665d3
(МКАО «Группа Моторика») тем же правилом, что link_parties.py для базы.

Почему не FIXES: поле-ссылку review.py не правит. Без ключа — сухой прогон.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import link_parties  # noqa: E402

PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')


def main(write):
    companies = json.load(open(BASE, encoding='utf-8'))['companies']
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g1c9d62dd']
    if card.get('buyer') == 'g523665d3':
        print('уже привязан')
        return
    assert card.get('buyer_name') == 'Моторика' and not card.get('buyer'), card.get('buyer_name')
    done = link_parties.link_card(card, link_parties.build_index(companies), companies)
    print(done)
    assert card.get('buyer') == 'g523665d3', done
    if write:
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
