# -*- coding: utf-8 -*-
"""Разовая правка, 30 декабря 2026 (второе чтение), очередь pending.json и база.

g919add92 (собственники РМК / ХРЭБ флота): продавец снят. Два независимых вторых чтения: ООО «Нова
Капитал» продавцом не называет ни один источник; реестр показывает только, что акции АО «ХРЭБ флота»
пришли к нему 18.09.2026 и записаны за ним до сих пор. Фраза EastRussia допускает и другое чтение
(общество держит актив в интересах покупателей). Пустое поле честнее: сведения реестра остаются в
law.struct. Профиль g71ad6511, заведенный приемкой этого же прогона (в git не попадал), убирается
вместе с ключом сопоставления — других карточек у него нет.

Почему не FIXES: review.py не снимает значение стороны и не правит поле-ссылку.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
PID = 'g71ad6511'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g919add92']
    base = json.load(open(BASE, encoding='utf-8'))
    if 'seller' not in card and PID not in base['companies']:
        print('g919add92 seller: уже актуально')
        return
    assert card.get('seller') == 'Нова Капитал' and card.get('seller_id') == PID, (card.get('seller'), card.get('seller_id'))
    used = [d['id'] for d in base['deals'] + data['cards'] if d['id'] != 'g919add92' and PID in json.dumps(d)]
    assert not used, used
    assert base['companies'][PID]['name'] == 'ООО «Нова Капитал»'
    print('g919add92 seller: «Нова Капитал» -> нет; seller_id: %s -> нет; профиль %s убран из базы' % (PID, PID))
    if write:
        card.pop('seller'); card.pop('seller_id')
        (card.get('party_evidence') or {}).pop('seller', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        base = json.load(open(BASE, encoding='utf-8'))
        base['companies'].pop(PID); base['match_keys'].pop(PID, None)
        json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
