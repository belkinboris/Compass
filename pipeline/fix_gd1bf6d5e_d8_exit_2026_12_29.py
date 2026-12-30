# -*- coding: utf-8 -*-
"""«Циан» (gd1bf6d5e): 29 декабря 2026 эмитент сообщил, что у «Инвестиционной компании Д8» был
пакет 5,84%, и она вышла из капитала. Карточка писала «размер его пакета неизвестен».

Дописка внутри большого раздела со своей цепочкой правок в FIXES — разовый скрипт
(docs/card_editing_scripts.md). Запуск: python3 pipeline/fix_gd1bf6d5e_d8_exit_2026_12_29.py [--write]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingest'))
import fact_edit_guard as guard  # noqa: E402
import review  # noqa: E402

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'deals_promoted.json')
URL = 'https://frankmedia.ru/324848'
OLD = 'По неофициальным данным, новым акционером стал также инвестиционный дом «Д8», размер его пакета неизвестен.'
NEW = ('По неофициальным данным, среди новых акционеров была и «Инвестиционная компания Д8». Как позже сообщил '
       '«Циан», ей принадлежало 5,84% всех акций, или 6,62% голосов, а 3 декабря 2026 года она вышла из капитала. '
       'Кому достался этот пакет и по какой цене, не раскрыто.')
QUOTE = ('«Инвестиционная компания Д8» вышла из капитала МКПАО «Циан», следует из сообщения эмитента, '
         'опубликованного 29 декабря. До 3 декабря Д8 напрямую распоряжалась 4 534 925 акциями, или 5,84% '
         'уставного капитала. В голосах ее доля достигала 6,62%.')


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))
    card = {d['id']: d for d in base['deals']}['gd1bf6d5e']
    text = card['law']['struct']
    if NEW in text:
        print('уже применено')
        return 0
    assert text.count(OLD) == 1
    # прежние записи этого поля в таблице правок — переписаны поверх (docs/card_editing.md)
    marks = card.setdefault('proofread_absorbed', {}).setdefault('law.struct', [])
    for f in review.FIXES:
        if (f['id'], f['field']) == ('gd1bf6d5e', 'law.struct'):
            fp = review.fix_fingerprint(f['new'])
            if fp not in marks:
                marks.append(fp)
    card['law']['struct'] = text.replace(OLD, NEW)
    if ['Frank Media', URL] not in card['src']:
        card['src'].append(['Frank Media', URL])
    guard.log(card, 'law.struct', card['law']['struct'], QUOTE, URL, 'fix_gd1bf6d5e_d8_exit', '2026-12-29')
    print('law.struct и источник:', card['src'][-1])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
