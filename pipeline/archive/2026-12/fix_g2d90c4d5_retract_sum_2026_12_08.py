# -*- coding: utf-8 -*-
"""Приток 8 декабря 2026: карточка g2d90c4d5 («Глобал Девелопмент» / ИНГ Банк).
Пост t.me/dealsma/7673 пересказывает то же распоряжение № 467-рп от 7 декабря;
enrich.py предлагал по нему (1) сумму «123–60,4 млрд ₽» — это капитал банка
по форме 123 (60,4 млрд руб.), не цена сделки, и (2) второй этап approval с
датой поста (8 декабря), хотя этап от 7 декабря уже стоит и пост о нем уже
отправлен. Сумма пишется в retracted.sum, пост — вторым источником к этапу
7 декабря: тогда enrich.py добавит только ссылку в src.

Запуск: python3 pipeline/fix_g2d90c4d5_retract_sum_2026_12_08.py [--write]
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'data', 'deals_promoted.json')
DID, BAD = 'g2d90c4d5', '123–60,4 млрд ₽'
SRC = ['Телеграм-канал: Сделки M&A', 'https://t.me/dealsma/7673']


def main(write):
    fresh = json.load(open(DATA, encoding='utf-8'))
    d = next(x for x in fresh['deals'] if x.get('id') == DID)
    assert d['sum'] == 'Не раскрыта', d['sum']
    ev = d['events'][-1]
    assert (ev['kind'], ev['date']) == ('approval', '2026-12-07'), ev
    ret = d.setdefault('retracted', {}).setdefault('sum', [])
    if BAD not in ret:
        ret.append(BAD)
    if SRC[1] not in [u for _l, u in ev['sources']]:
        ev['sources'].append(SRC)
    print(DID, 'retracted.sum =', ret, '| источников этапа:', len(ev['sources']))
    if write:
        json.dump(fresh, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
