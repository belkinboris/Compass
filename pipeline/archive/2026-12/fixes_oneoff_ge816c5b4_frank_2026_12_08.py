# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026 (приток, шаг 10): ворота завели на заметку
Frank Media о закрытии продажи НКО «Вестерн Юнион ДП Восток» вторую карточку
g71bdc26b. Сделка уже в базе (ge816c5b4, «Закрыта» с 7 декабря). Новое из
заметки — выручка, уставный капитал и учредитель «Софтэкса», цена ухода для
Western Union — переносится сюда вместе с источником, дубль снимается
drop_pending.py.

Почему не FIXES: дописывается проза eco.context. Без ключа — сухой прогон,
запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'ge816c5b4'
FRANK = ['Frank Media', 'https://frankmedia.ru/320199']
# Цитаты источника:
# «Уставный капитал — 30 млн рублей, выручка за 2025 год составила 1,5 млрд рублей, учредитель — Владимир Жукавин.»
# «Уход с двух рынков — России и Беларуси — обошелся компании в $10 млн.»

A_OLD = 'за 2025 год она получила 101,6 млн ₽ чистой прибыли. '
A_NEW = ('за 2025 год она получила 101,6 млн ₽ чистой прибыли при выручке 1,5 млрд ₽. Уставный капитал '
         '«Софтэкса» — 30 млн ₽, учредитель — Владимир Жукавин. ')
B_OLD = 'в странах СНГ, кроме Белоруссии.\n\n'
B_NEW = ('в странах СНГ, кроме Белоруссии. Уход из России и Белоруссии стоил Western Union '
         '10 млн долларов.\n\n')


def edit(card):
    ctx = card['eco']['context']
    if A_NEW not in ctx:
        assert ctx.count(A_OLD) == 1, ctx
        ctx = ctx.replace(A_OLD, A_NEW)
    if B_NEW not in ctx:
        assert ctx.count(B_OLD) == 1, ctx
        ctx = ctx.replace(B_OLD, B_NEW)
    card['eco']['context'] = ctx
    if FRANK[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(FRANK))


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    edit(card)
    import proofread
    proofread.absorb_fixes(card, {'eco.context'})
    print(card['eco']['context'])
    print('источников: %d' % len(card['src']))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
