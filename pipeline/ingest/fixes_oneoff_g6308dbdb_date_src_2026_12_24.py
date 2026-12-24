# -*- coding: utf-8 -*-
"""Разовая правка, 24 декабря 2026 (приток, замечания приемки), очередь pending.json.

g6308dbdb (мэрия Москвы / бывшее здание АТС в Багратионовском проезде):
  * дата карточки — 17 декабря 2026, день закрытия («договор купли-продажи был заключен
    10 декабря, а сделка закрылась спустя семь дней»), date_basis closing: статус «Закрыта»,
    дата — день события статуса (docs/card_status_dates.md). review.py день, полученный
    счетом, не принимает — в цитате прописью стоит только 10 декабря;
  * ссылка на пост Filatoff Inc. — без «?embed=1» (так текст лежит в сырье, а читателю
    такая ссылка открывает виджет, а не пост).

Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g6308dbdb'
TG = 'https://t.me/filatofff/7052'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    todo = []
    if (card['date'], card.get('date_basis')) != ('2026-12-17', 'closing'):
        assert (card['date'], card.get('date_basis')) == ('2026-12-10', 'signing'), (card['date'], card.get('date_basis'))
        todo.append('date 2026-12-10/signing -> 2026-12-17/closing')
    urls = [s[1] for s in card['src']]
    if TG not in urls:
        assert TG + '?embed=1' in urls, urls
        todo.append('src: убрать ?embed=1')
    print(ID, '; '.join(todo) or 'уже актуально')
    if todo and write:
        card['date'], card['date_basis'] = '2026-12-17', 'closing'
        for s in card['src']:
            if s[1] == TG + '?embed=1':
                s[1] = TG
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
