# -*- coding: utf-8 -*-
"""Разовая правка, 24 декабря 2026 (приток, второе чтение g6308dbdb): описание профиля «Мэрия Москвы»
(g64bb3cfb). Первая фраза уходит в строку поста «Покупатель: Мэрия Москвы — …», и с тире внутри
получалось два тире подряд. Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = 'Правительство Москвы — исполнительная власть города. '
NEW = 'Правительство Москвы, исполнительная власть города. '


def main(write):
    data = json.load(open(BASE, encoding='utf-8'))   # перечитано прямо перед записью
    c = data['companies']['g64bb3cfb']
    assert c['name'] == 'Мэрия Москвы', c['name']
    if c['desc'].startswith(NEW):
        print('уже актуально'); return
    assert c['desc'].startswith(OLD), c['desc']
    print('g64bb3cfb desc: первая фраза без тире')
    if write:
        c['desc'] = NEW + c['desc'][len(OLD):]
        json.dump(data, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
