# -*- coding: utf-8 -*-
"""Приток 4 декабря 2026: имя с правовой формой профилю покупателя g9ada5272
(ГК «Развитие», Воронеж; карточка g81d0b5d1 еще в очереди, поэтому
party_legal_names.py ее не видит). По API-ФНС: ООО СЗ ГК «РАЗВИТИЕ», ИНН 3662205510.

Запуск: python3 pipeline/fix_g9ada5272_legal_short_2026_12_04.py [--write]
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'data', 'deals_promoted.json')
CID, NEW = 'g9ada5272', 'ООО СЗ ГК «Развитие»'


def main(write):
    fresh = json.load(open(DATA, encoding='utf-8'))
    c = fresh['companies'][CID]
    assert c['name'] == 'ГК «Развитие» (Воронеж)', c['name']
    assert c.get('legal_short') in (None, NEW), c.get('legal_short')
    c['legal_short'] = NEW
    print(CID, c['name'], '->', NEW)
    if write:
        json.dump(fresh, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
