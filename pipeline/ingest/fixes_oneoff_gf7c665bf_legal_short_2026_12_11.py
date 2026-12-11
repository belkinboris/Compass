# -*- coding: utf-8 -*-
"""Профиль `gf7c665bf` (Останкинский мясоперерабатывающий комбинат): в схеме сделки
предмет подписан полным названием общества, а не сокращением из реестра.

ОТКУДА. Заметка владельца к карточке `gb8e42aa0` (11 декабря 2026): «Почему в
предмете не написано нормальное название АО?» `legal_short` стоял «АО «ОМПК»» —
реестровое сокращение, которое читателю ничего не говорит. Полное название
совпадает с именем профиля и названо первоисточником («Коммерсантъ», 9 декабря
2026: «активы АО «Останкинский мясоперерабатывающий комбинат» (ОМПК; ГК
«Останкино»)»). Правовая форма та же, что в реестре.

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
PATH = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
CID = 'gf7c665bf'
OLD = 'АО «ОМПК»'
NEW = 'АО «Останкинский мясоперерабатывающий комбинат»'


def main(write):
    data = json.load(open(PATH, encoding='utf-8'))   # читаем прямо перед записью
    old = copy.deepcopy(data)
    c = data['companies'][CID]
    if c.get('legal_short') == NEW:
        print('уже применено')
        return 0
    assert c['name'] == 'Останкинский мясоперерабатывающий комбинат', c['name']
    assert c.get('legal_short') == OLD, c.get('legal_short')
    print('%s legal_short: %r -> %r' % (CID, OLD, NEW))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import mass_edit_guard
    c['legal_short'] = NEW
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
