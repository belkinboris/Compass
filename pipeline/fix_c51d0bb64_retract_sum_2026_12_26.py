# -*- coding: utf-8 -*-
"""Приток 26 декабря 2026: карточка c51d0bb64 (ВТБ / доля в WB Банке).
enrich.py по заметке «ВТБ привлек 375 млрд рублей по итогам допэмиссии»
(kommersant.ru/doc/9224434) предлагал сумму «375 млрд ₽» — это объем
допэмиссии ВТБ (отдельная карточка g05c1fb62), а не цена доли в WB Банке:
цена сделки не названа. Значение пишется в retracted.sum, чтобы та же
статья не возвращала его каждый час; этап о допэмиссии в карточке уже есть.

Запуск: python3 pipeline/fix_c51d0bb64_retract_sum_2026_12_26.py [--write]
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'data', 'deals_promoted.json')
DID, BAD = 'c51d0bb64', '375 млрд ₽'


def main(write):
    fresh = json.load(open(DATA, encoding='utf-8'))
    d = next(x for x in fresh['deals'] if x.get('id') == DID)
    assert d['sum'] == 'Не раскрыта', d['sum']
    ret = d.setdefault('retracted', {}).setdefault('sum', [])
    if BAD not in ret:
        ret.append(BAD)
    print(DID, 'retracted.sum =', ret)
    if write:
        json.dump(fresh, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
