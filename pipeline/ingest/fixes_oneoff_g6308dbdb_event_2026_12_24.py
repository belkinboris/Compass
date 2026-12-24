# -*- coding: utf-8 -*-
"""Разовая правка, 24 декабря 2026 (приток), очередь pending.json.

g6308dbdb (мэрия Москвы / бывшее здание АТС в Багратионовском проезде), этап «Сделка завершена»:
  * заметка была началом статьи «Ведомостей» слово в слово и обрывалась многоточием — пересказана;
  * день этапа — 17 декабря 2026 («договор купли-продажи был заключен 10 декабря, а сделка
    закрылась спустя семь дней»), а не 24 декабря, день статьи.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g6308dbdb'
OLD_START = 'Мэрия Москвы стала владельцем бывшего здания автоматической'
NOTE = ('Здание площадью 6428 кв. м в Багратионовском проезде перешло городу. Договор подписали '
        '10 декабря 2026 года, право собственности перешло через семь дней.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['note'] == NOTE or ev['note'].startswith(OLD_START), ev['note']
    assert ev['date'] in ('2026-12-24', '2026-12-17'), ev['date']
    new = dict(ev, note=NOTE, date='2026-12-17')
    changed = new != ev
    print(ID, 'events[0] (note, date):', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev.update(new)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
