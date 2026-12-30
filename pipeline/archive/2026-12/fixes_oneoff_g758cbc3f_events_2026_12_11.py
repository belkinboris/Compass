# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 9), очередь pending.json.

g758cbc3f (Grupo Carso / Fieldwood Mexico): этап закрытия стоял датой пересказа (11 декабря)
с обрезком статьи в заметке; закрытие — 10 декабря (сообщение Grupo Carso бирже). Добавлен
прежний этап — подписание обязывающего соглашения 19 января 2026. Продавец привязан к
профилю ЛУКОЙЛа (g5c8c6494).

Почему не FIXES: элементы списка events[] и поле-ссылку таблица не правит.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
BMV_CLOSE = ['Grupo Carso, сообщение на Мексиканской бирже о закрытии сделки (10.12.2026)',
             'https://www.bmv.com.mx/docs-pub/eventemi/eventemi_1610869_1.zip']
BMV_SIGN = ['Grupo Carso, сообщение на Мексиканской бирже о подписании соглашения (19.01.2026)',
            'https://www.bmv.com.mx/docs-pub/eventemi/eventemi_1524683_1.zip']
SIGNED = {'kind': 'signed', 'date': '2026-01-19', 'title': 'Документы подписаны',
          'note': 'Grupo Carso через Zamajal подписала с двумя компаниями ЛУКОЙЛа обязывающее соглашение о покупке '
                  '100% Fieldwood Mexico B.V.; закрытие зависело от разрешений властей Мексики и США.',
          'source': BMV_SIGN}
CLOSED_NOTE = ('Grupo Carso сообщила бирже, что все условия выполнены и Zamajal завершила покупку 100% '
               'Fieldwood Mexico у ЛУКОЙЛа.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g758cbc3f']
    evs = card['events']
    closed = [e for e in evs if e['kind'] == 'closed']
    assert len(closed) == 1, evs
    assert card.get('seller') == 'ЛУКОЙЛ', card.get('seller')
    assert card.get('seller_id') in (None, 'g5c8c6494'), card.get('seller_id')
    done = (closed[0]['date'] == '2026-12-10' and any(e['kind'] == 'signed' for e in evs)
            and card.get('seller_id') == 'g5c8c6494')
    print('g758cbc3f events и seller_id:', 'уже актуально' if done else 'правим')
    if not done and write:
        closed[0].update(date='2026-12-10', note=CLOSED_NOTE, source=BMV_CLOSE)
        if not any(e['kind'] == 'signed' for e in evs):
            evs.insert(0, SIGNED)
        card['seller_id'] = 'g5c8c6494'
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
