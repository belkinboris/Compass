# -*- coding: utf-8 -*-
"""Приемка карточки ga2768fca 9 декабря 2026 (приток, 17:20).

1. Профиль покупателя ge33d4c28: описание начиналось не с рода занятий, и в посте
   строка «Покупатель» читалась как «Единственный участник — Владимир Кирилюк…».
   Род занятий — по URA.RU («предоставляющей услуги в сфере нефтесервиса»),
   владелец — по ЕГРЮЛ (API-ФНС: Кирилюк В. Г., 100% с 08.12.2011). «Работает с
   2002 года» снято: ОГРН 2002 года выдан уже существовавшему юрлицу.
2. «153 человек» -> «153 человека» в eco.target_fin карточки (в очереди);
   сам текст теперь склоняет accept_card.fin_prose.

    python3 pipeline/fix_ga2768fca_buyer_profile_2026_12_09.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
PEND = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID, DID = 'ge33d4c28', 'ga2768fca'
OLD_DESC = ('Компания из Ханты-Мансийского автономного округа, работает с 2002 года. '
            'Единственный участник — Владимир Кирилюк; юрлицо — ООО «Юграпромбезопасность».')
NEW_DESC = ('Нефтесервисная компания из Ханты-Мансийского автономного округа, принадлежит '
            'Владимиру Кирилюку. Юрлицо — ООО «Юграпромбезопасность».')
OLD_IND, NEW_IND = 'Профессиональные услуги', 'Нефть и газ'
OLD_N, NEW_N = '153 человек (ЕГРЮЛ)', '153 человека (ЕГРЮЛ)'


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))    # читается прямо перед записью
    pend = json.load(open(PEND, encoding='utf-8'))
    c = base['companies'][CID]
    changed_b = changed_p = False
    if c['desc'] != NEW_DESC:
        assert c['desc'] == OLD_DESC, c['desc']
        assert c['ind'] == OLD_IND, c['ind']
        c['desc'], c['ind'] = NEW_DESC, NEW_IND
        changed_b = True
    cards = [d for d in pend['cards'] if d['id'] == DID] + [d for d in base['deals'] if d['id'] == DID]
    assert cards, 'карточки нет ни в очереди, ни в базе'
    for d in cards:
        tf = d['eco']['target_fin']
        if NEW_N not in tf:
            assert tf.count(OLD_N) == 1, tf
            d['eco']['target_fin'] = tf.replace(OLD_N, NEW_N)
            if d in pend['cards']:
                changed_p = True
            else:
                changed_b = True
    print('база:', changed_b, '| очередь:', changed_p)
    if not write:
        print('Сухой прогон. Запись — --write.')
        return
    if changed_b:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
    if changed_p:
        with open(PEND, 'w', encoding='utf-8') as f:
            json.dump(pend, f, ensure_ascii=False, indent=1)
    print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
