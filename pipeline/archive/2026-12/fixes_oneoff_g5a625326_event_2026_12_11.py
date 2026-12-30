# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 9), очередь pending.json.

g5a625326 («Сетново» / «Кириши Леспром»): этап закрытия стоял датой статьи (11 декабря) с
пустой заметкой; доля перешла 4 декабря 2026 года (ЕГРЮЛ, API-ФНС). Источник этапа — 47news
(называет день). Тема «Продажа с торгов» снята: торгов не было, слово — из пояснения эксперта.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
NOTE = 'ООО «Сетново» стало владельцем 100% ООО «Кириши Леспром»: запись в ЕГРЮЛ внесена 4 декабря 2026 года.'
SRC = ['47news', 'https://47news.ru/articles/296963/']   # день 4 декабря называет 47news (СПАРК), «Коммерсантъ» — только месяц


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g5a625326']
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['date'] in ('2026-12-11', '2026-12-04'), ev
    changed = (ev['date'] != '2026-12-04' or ev['note'] != NOTE or ev.get('source') != SRC
               or 'Продажа с торгов' in (card.get('themes') or []))
    print('g5a625326 events[0]:', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev.update(date='2026-12-04', note=NOTE, source=SRC)
        card['themes'] = [t for t in card.get('themes') or [] if t != 'Продажа с торгов']
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
