# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (приток), очередь pending.json.

g1c9d62dd («Моторика» купила Региональный реабилитационный центр): второе чтение — доля
записывается числом. «Коммерсантъ»: «Группа «Моторика» выкупила ООО «Региональный
реабилитационный центр»», прежний владелец единственный; выписка ЕГРЮЛ (API-ФНС, ИНН 2635254192):
Пашаян Владимир Шагенович — 100%. Отсюда «100% долей».

Почему не proofread.py: он не пускает число, которого не было в поле; почему не FIXES — на поле
уже есть запись партии written_2026_12_30_g1c9d62dd. Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD = ('Доля в ООО «Региональный реабилитационный центр» (Ставрополь) — вся, что была у '
       'единственного владельца: общество куплено целиком.')
NEW = ('100% долей в ООО «Региональный реабилитационный центр» (Ставрополь): общество куплено '
       'целиком, до сделки вся доля была у одного владельца.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g1c9d62dd']
    cur = card['eco']['share']
    assert cur in (OLD, NEW), cur
    print('eco.share:', 'правим' if cur != NEW else 'уже актуально')
    if cur != NEW and write:
        card['eco']['share'] = NEW
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
