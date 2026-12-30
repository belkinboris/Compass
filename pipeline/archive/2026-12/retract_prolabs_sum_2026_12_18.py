# -*- coding: utf-8 -*-
"""Приток 18 декабря 2026, 17:20: enrich.py предлагает карточке PROLABS (g37b0daa0) сумму
«150–200 млн ₽ (по оценке)» из поста «Русского венчура». Это оценка всей компании на
переговорах (она уже стоит в eco.val), а не цена 40%: сумма инвестиций не раскрыта.
Значение записывается в retracted.sum, чтобы enrich.py не возвращал его каждый час
(docs/card_editing.md, «Снятое значение — в retracted»). Само поле sum остается пустым.

Запуск: python3 pipeline/archive/2026-12/retract_prolabs_sum_2026_12_18.py [--write]
"""
import json
import os
import sys

CID = 'g37b0daa0'
VALUE = '150–200 млн ₽ (по оценке)'


def apply(data):
    for d in data['deals']:
        if d['id'] == CID:
            assert not d.get('sum'), d.get('sum')          # старое значение: поле пусто
            lst = d.setdefault('retracted', {}).setdefault('sum', [])
            if VALUE in lst:
                return 0
            lst.append(VALUE)
            return 1
    raise AssertionError('карточки нет в базе')


def main(write):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()               # читается прямо перед записью
    data = json.loads(raw)
    n = apply(data)
    if not n:
        print('Уже применено.')
        return
    if not write:
        print('Сухой прогон: 1 правка (retracted.sum). Запись — с ключом --write.')
        return
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    print('ЗАПИСАНО: retracted.sum у %s.' % CID)


if __name__ == '__main__':
    main('--write' in sys.argv)
