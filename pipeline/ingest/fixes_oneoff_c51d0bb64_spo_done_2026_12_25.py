# -*- coding: utf-8 -*-
"""Приток 25 декабря 2026: c51d0bb64 (ВТБ собирается купить долю в WB Банке) — этап «допэмиссия завершена».

Карточка ведет допэмиссию ВТБ как подготовку к покупке (события 12 ноября и 4 декабря). 25 декабря банк
подвел итоги: 4,3 млрд акций по 87 ₽, 374,9 млрд ₽. Само размещение — отдельная карточка g05c1fb62 (в очереди).
Статус покупки не меняется: подписание сделки с RWB банк не подтверждал.

Без ключа — сухой прогон, запись — с --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'c51d0bb64'
SRC = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9224434']
# цитата: «ВТБ в ходе допэмиссии разместил 4,3 млрд дополнительных акций по цене 87 руб. за бумагу. Так, банк
# по итогам SPO привлек в капитал 374,9 млрд руб.»
EVENT = {'kind': 'negotiations', 'date': '2026-12-25',
         'title': 'ВТБ завершил допэмиссию под сделку',
         'note': 'Банк продал 4,3 млрд новых акций по 87 рублей и получил 374,9 млрд рублей. '
                 'Эти деньги предназначены для сделки с группой Wildberries & Russ.',
         'source': SRC}


def main():
    data = json.load(open(BASE, encoding='utf-8'))   # перечитано прямо перед записью
    card = [d for d in data['deals'] if d['id'] == CID]
    assert len(card) == 1
    card = card[0]
    assert card['status'] == 'Обсуждается'
    assert card['events'][-1]['date'] == '2026-12-04', card['events'][-1]
    assert not any(s[1] == SRC[1] for s in card['src'])
    card['events'].append(EVENT)
    card['src'].append(list(SRC))
    print(json.dumps(EVENT, ensure_ascii=False, indent=1))
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('ЗАПИСАНО')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
