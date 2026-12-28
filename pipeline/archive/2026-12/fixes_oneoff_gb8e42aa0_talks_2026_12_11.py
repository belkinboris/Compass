# -*- coding: utf-8 -*-
"""Разовая правка, 11 декабря 2026 (приток, шаг 13), база deals_promoted.json.

gb8e42aa0 («Черкизово» / «Останкино»): enrich.py дописал вторые «Переговоры» (10 декабря,
«Агроинвестор») рядом с «Переговорами» 9 декабря, когда сделка уже закрыта. Лишняя запись
снимается, статья остается вторым источником переговоров 9 декабря. Сам enrich.py исправлен
тем же коммитом (known_issues/intake.md).

Почему не FIXES: элементы списка events[] таблица не правит.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
AGRO = ['Агроинвестор', 'https://www.agroinvestor.ru/companies/news/46960-cherkizovo-mozhet-kupit-'
                        'ostankinskiy-myasopererabatyvayushchiy-kombinat/']


def main(write):
    data = json.load(open(BASE, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['deals']}['gb8e42aa0']
    evs = card['events']
    talks = [e for e in evs if e['kind'] == 'negotiations']
    extra = [e for e in talks if e['date'] == '2026-12-10']
    print('gb8e42aa0 вторые «Переговоры»:', 'правим' if extra else 'уже актуально')
    if not extra:
        return
    assert len(talks) == 2 and talks[0]['date'] == '2026-12-09', talks
    assert extra[0]['source'] == AGRO, extra
    if write:
        first = talks[0]
        first['sources'] = [list(first['source']), AGRO]
        evs.remove(extra[0])
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
