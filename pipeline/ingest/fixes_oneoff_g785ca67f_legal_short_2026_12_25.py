# -*- coding: utf-8 -*-
"""Разовая правка, 25 декабря 2026 (приток, приемка g28be1f56).

Профиль g785ca67f («Московский венчурный фонд», ИНН 7715585216): по ЕГРЮЛ это фонд, полное имя —
«Московский венчурный фонд», сокращенное — «МВФ»; правовая форма стоит в самом имени, поэтому
legal_short равен имени. Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g785ca67f'
OLD = None
NEW = 'Московский венчурный фонд'


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))   # перечитано прямо перед записью
    comp = data['companies'][CID]
    assert comp['name'] == 'Московский венчурный фонд', comp['name']
    if comp.get('legal_short') == NEW:
        print(CID, 'legal_short: уже актуально')
        return
    assert comp.get('legal_short') == OLD, comp.get('legal_short')
    print(CID, 'legal_short: %r -> %r' % (OLD, NEW))
    if write:
        comp['legal_short'] = NEW
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
