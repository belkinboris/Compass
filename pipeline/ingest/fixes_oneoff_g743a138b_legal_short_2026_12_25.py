# -*- coding: utf-8 -*-
"""Разовая правка, 25 декабря 2026 (приток, второе чтение g5a866fd1).

Профиль g743a138b («Финансовая группа БКС»): в реестре ИНН за ним стоит ООО «БКС Холдинг»
(5407245973), а legal_short держал «FG BCS Ltd.» — кипрскую компанию, которая по ЕГРЮЛ вышла из
участников холдинга в январе 2023 года. Юрлицо приводится к тому, что в реестре.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'g743a138b'
OLD = 'FG BCS Ltd.'
NEW = 'ООО «БКС Холдинг»'


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))   # перечитано прямо перед записью
    comp = data['companies'][CID]
    assert comp['name'] == 'Финансовая группа БКС', comp['name']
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
