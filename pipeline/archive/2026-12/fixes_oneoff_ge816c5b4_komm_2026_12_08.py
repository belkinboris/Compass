# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026 (приток, шаг 14): заметка «Коммерсанта» о
закрытии продажи НКО «Вестерн Юнион ДП Восток» пришла сырьем (d71733627) и
помечена как дополнение к ge816c5b4. Статья прочитана целиком. Новое против
карточки — «Софтэкс» резидент ОЭЗ Калининградской области и владеет 50% в трех
добывающих компаниях — дописывается в eco.context вместе с источником.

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
KOMM = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9166196']
# Цитаты источника:
# «ООО «Софтэкс» является резидентом особой экономической зоны Калининградской области»
# «Он же через «Софтэкс» владеет 50% в ряде компаний по добыче золота, серебра и платины в Хабаровске и Перми (ООО «Джета групп», ООО «Койва» и ООО «Сурья»).»

A_OLD = 'учредитель — Владимир Жукавин. '
A_NEW = ('учредитель — Владимир Жукавин. «Софтэкс» — резидент особой экономической зоны в '
         'Калининградской области; ему принадлежит по 50% в трех компаниях, которые добывают золото, '
         'серебро и платину в Хабаровске и Перми. ')


def edit(card):
    ctx = card['eco']['context']
    if A_NEW not in ctx:
        assert ctx.count(A_OLD) == 1, ctx
        ctx = ctx.replace(A_OLD, A_NEW)
    card['eco']['context'] = ctx
    if KOMM[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(KOMM))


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
