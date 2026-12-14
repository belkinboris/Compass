# -*- coding: utf-8 -*-
"""Разовая правка, 14 декабря 2026 (владелец в консоли: «Пост по Лукойлу надо менять?»), очередь pending.json.

g9f87ccde (Chevron / ЛУКОЙЛ, «Западная Курна — 2»): заголовок «Chevron покупает долю ЛУКОЙЛа в «Западной
Курне — 2»» -> «Chevron покупает у ЛУКОЙЛа 75% проекта «Западная Курна — 2»». Доля известна и записана в
«Предмет / доля» (75%, цитаты — в fixes/written_2026_12_11_vm.py: «у компании была доля в 75%», «Lukoil holds
a 75% stake»); по стандарту заголовка доля пишется числом (docs/card_title.md, title_standard.RULES).

Почему не FIXES: заголовок после записи таблицы менялся вычиткой (proofread_absorbed.title), а текстов
источников на диске уже нет — review.py цитату не найдет. Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD = 'Chevron покупает долю ЛУКОЙЛа в «Западной Курне — 2»'
NEW = 'Chevron покупает у ЛУКОЙЛа 75% проекта «Западная Курна — 2»'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g9f87ccde']
    if card['title'] == NEW:
        print('g9f87ccde title: уже актуально')
        return
    assert card['title'] == OLD, card['title']
    assert str((card.get('eco') or {}).get('share') or '').startswith('75% в проекте'), card.get('eco')
    print('g9f87ccde title: %r -> %r' % (OLD, NEW))
    if write:
        card['title'] = NEW
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
