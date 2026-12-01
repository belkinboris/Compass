# -*- coding: utf-8 -*-
"""Карточка g1c67696d (Ключевский завод ферросплавов): продавец снят.

Второе чтение 1 декабря 2026: поле «Продавец» (Midural Industrial Group Limited) спорит с текстом
карточки и не подтверждено источниками — про MIGL сказано лишь, что пакет из нее «выбыл», акции
переводил ВТБ, продавцом по договору никто не назван. Снятое значение — в retracted.seller
(docs/card_editing.md), профиль-сирота gfda0ae78, заведенный приемкой того же дня, убирается из базы.

Запуск: python3 pipeline/fix_g1c67696d_drop_seller_2026_12_01.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
ID, PROFILE, NAME = 'g1c67696d', 'gfda0ae78', 'Midural Industrial Group Limited'


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))   # читаем прямо перед записью
    data = json.load(open(DATA, encoding='utf-8'))
    card = [c for c in pending['cards'] if c['id'] == ID][0]
    changed = False
    if card.get('seller') or card.get('seller_id'):
        assert card.get('seller') == NAME and card.get('seller_id') == PROFILE, (card.get('seller'), card.get('seller_id'))
        card.pop('seller', None)
        card.pop('seller_id', None)
        card.pop('seller_src', None)
        (card.get('party_evidence') or {}).pop('seller', None)
        kept = card.setdefault('retracted', {}).setdefault('seller', [])
        if NAME not in kept:
            kept.append(NAME)
        changed = True
        print('продавец снят, значение в retracted.seller')
    used = [d['id'] for d in data['deals'] + pending['cards']
            if PROFILE in (d.get('buyer'), d.get('seller_id'), d.get('target'), d.get('asset_id'))]
    drop = PROFILE in data['companies'] and not used
    if drop:
        assert data['companies'][PROFILE]['name'] == NAME
        del data['companies'][PROFILE]
        data['match_keys'].pop(PROFILE, None)
        print('профиль %s убран: на него никто не ссылается' % PROFILE)
    elif used:
        print('профиль оставлен, на него ссылаются:', used)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    for path, obj, need in ((PENDING, pending, changed), (DATA, data, drop)):
        if need:
            tail = '\n' if open(path, encoding='utf-8').read().endswith('\n') else ''
            with open(path, 'w', encoding='utf-8') as f:
                f.write(json.dumps(obj, indent=1, ensure_ascii=False) + tail)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
