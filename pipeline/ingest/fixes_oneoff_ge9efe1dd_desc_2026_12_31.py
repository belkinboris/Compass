# -*- coding: utf-8 -*-
"""Второе чтение 31 декабря 2026, карточка g0f983067: описание профиля покупателя ge9efe1dd
(«ПластКапитал») называло общество «холдинговой компанией» — это заявленный при регистрации вид
деятельности общества, созданного за 12 дней до сделки, а не род занятий. Первое предложение
описания уходит в строку «Покупатель» поста.

База читается прямо перед записью. Запуск: python3 pipeline/ingest/fixes_oneoff_ge9efe1dd_desc_2026_12_31.py [--write]
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'static', 'data', 'deals_promoted.json')
CID = 'ge9efe1dd'
OLD = 'Холдинговая компания из Москвы, зарегистрирована в декабре 2026 года. Юрлицо — АО «ПластКапитал», учредитель и гендиректор — Константин Волошин.'
NEW = 'Московское акционерное общество, зарегистрировано в декабре 2026 года. Юрлицо — АО «ПластКапитал», учредитель и гендиректор — Константин Волошин; заявленный вид деятельности — холдинговый.'


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))
    co = base['companies'][CID]
    if co['desc'] == NEW:
        print('уже применено')
        return 0
    assert co['desc'] == OLD, co['desc']
    print(CID, 'desc ->', NEW)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    co['desc'] = NEW
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
