# -*- coding: utf-8 -*-
"""Разовая правка, 25 декабря 2026 (приток), очередь pending.json.

g5a866fd1 (ВТБ может купить брокера БКС): заметка этапа дословно повторяла «Бизнес Online» и
обрывалась многоточием — пересказана, источник этапа — первоисточник («Коммерсантъ»). «Бизнес
Online» пересказывает «Коммерсантъ»: первым в src ставится он, а адрес, с которого приток узнал
о сделке, уходит в discovery_src (docs/card_reading.md, «Агрегатор пересказал чужую статью»).

Почему не FIXES: элемент списка events[] и порядок src таблицей не правятся.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g5a866fd1'
BO = 'https://www.business-gazeta.ru/news/718985'
KO = 'https://www.kommersant.ru/doc/9208509'
OLD_START = 'Крупнейшая российская брокерская компания «БКС» может перейти под контроль ВТБ.'
NOTE = ('По словам трех участников фондового рынка, владельцы БКС ищут покупателя на брокера, и им '
        'может стать ВТБ. БКС продажу отрицает, ВТБ не комментирует.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'negotiations', card['events']
    ev = card['events'][0]
    assert ev['note'] == NOTE or ev['note'].startswith(OLD_START), ev['note']
    urls = [s[1] for s in card['src']]
    assert KO in urls, urls
    changed = ev['note'] != NOTE or urls[0] != KO or BO in urls
    print(ID, 'events[0] и src:', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev['note'] = NOTE
        ev['source'] = ['Коммерсантъ', KO]
        bo = [s for s in card['src'] if s[1] == BO]
        ko = [s for s in card['src'] if s[1] == KO]
        rest = [s for s in card['src'] if s[1] not in (BO, KO)]
        card['src'] = ko + rest
        if bo and BO not in [s[1] for s in card.get('discovery_src') or []]:
            card.setdefault('discovery_src', []).extend(bo)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
