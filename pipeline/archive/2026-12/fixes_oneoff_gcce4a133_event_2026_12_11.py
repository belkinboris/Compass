# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 9), очередь pending.json.

gcce4a133 (BNY продает акции российских эмитентов под расписками): карточке без events[]
добавлен этап «Документы подписаны» — уведомление BNY клиентам от 3 декабря 2026 года о
заключенных окончательных соглашениях (сделки не закрыты).

Источник EAHCISS о расписках «Лукойла» снят из src: на нем держалось только поле
«Дополнительно» о чужой сделке (Citibank), очищенное по второму чтению.

Почему не FIXES: элемент списка events[] и удаление источника таблицей не делаются.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
EVENT = {'kind': 'signed', 'date': '2026-12-03', 'title': 'Документы подписаны',
         'note': 'BNY сообщил клиентам, что заключил окончательные соглашения о продаже акций под 30 прекращенными '
                 'программами расписок; сделки еще не закрыты.',
         'source': ['РБК Инвестиции', 'https://www.rbc.ru/quote/11/12/2026/6b1acb483b517e48943ef731']}


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['gcce4a133']
    assert card.get('status') == 'Подписана', card.get('status')
    evs = card.get('events') or []
    assert all(e['kind'] != 'signed' or e == EVENT for e in evs), evs
    LUK = 'https://news.eahciss.org/2026/12/lukoil-confirmed-that-there-are-nearly.html'
    has_luk = any(x[1] == LUK for x in card.get('src') or [])
    assert not has_luk or (card.get('extra') or '—') == '—', card.get('extra')
    done = EVENT in evs and not has_luk
    print('gcce4a133 events:', 'уже актуально' if done else 'добавляем этап подписания')
    if not done and write:
        if EVENT not in evs:
            card['events'] = evs + [EVENT]
        card['src'] = [x for x in card['src'] if x[1] != LUK]
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
