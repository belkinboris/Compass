# -*- coding: utf-8 -*-
"""Профиль gff1348b4 («Соврудник», заведен приемкой карточки g18098a5d 30 ноября 2026):
описание одной фразой — чем занимается и где, без «работает в районе» (источник называет
место нахождения). Второе чтение: первая строка о покупателе не говорила, чем он занят.

Запуск: python3 pipeline/fix_sovrudnik_profile_desc_2026_11_30.py [--write]
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'deals_promoted.json')
CID = 'gff1348b4'
OLD = ('Золотодобывающая компания из Красноярского края. ООО «Соврудник» работает в Северо-Енисейском '
       'районе, 100% его уставного капитала принадлежит ПАО «ЮГК».')
NEW = ('Золотодобывающая компания из Северо-Енисейского района Красноярского края, '
       'дочернее общество ЮГК (100%).')


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))  # читаем прямо перед записью
    prof = base['companies'][CID]
    if prof['desc'] == NEW:
        print('уже применено')
        return 0
    assert prof['desc'] == OLD, 'описание уже другое: %r' % prof['desc']
    prof['desc'] = NEW
    print(CID, '->', NEW)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
