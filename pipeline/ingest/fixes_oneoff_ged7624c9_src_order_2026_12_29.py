# -*- coding: utf-8 -*-
"""Приемка 29 декабря 2026, карточка ged7624c9 («Мултон» может купить Uvenco): первоисточник —
«Коммерсантъ» (28 декабря, 18:29), Sostav его пересказывает («Об этом сообщает „Коммерсантъ“»),
а в `src` Sostav стоял первым — и в пост канала шла бы ссылка на пересказ
(docs/card_reading.md, «Агрегатор пересказал чужую статью»). Sostav — издание, не агрегатор
по списку `source_names`, поэтому остается в `src`, но вторым.

`review.py` порядок `src` менять не умеет — разовый скрипт с assert на старое значение.
pending.json читается прямо перед записью; меняется только порядок `src` одной карточки.

Запуск: python3 pipeline/ingest/fixes_oneoff_ged7624c9_src_order_2026_12_29.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'static', 'data', 'pending.json')
CID = 'ged7624c9'
PRIMARY = 'https://www.kommersant.ru/doc/9225903'


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    cards = [c for c in pending['cards'] if c.get('id') == CID]
    assert len(cards) == 1, 'карточки %s в очереди нет (или уже в базе — тогда порядок правится там)' % CID
    card = cards[0]
    assert 'Uvenco' in card['title'], card['title']
    src = card['src']
    first = [s for s in src if s[1] == PRIMARY]
    assert len(first) == 1, src
    if src[0][1] == PRIMARY:
        print('уже применено')
        return 0
    card['src'] = first + [s for s in src if s[1] != PRIMARY]
    print(CID, 'src:', [s[1] for s in card['src']])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
