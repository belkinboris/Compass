# -*- coding: utf-8 -*-
"""Приток 12 декабря 2026: Finn Flare (g11d3ff3a), этап «Переговоры».

Заметка этапа была списана с New Retail (11 слов подряд). Пересказана; день и источник этапа —
первоисточник, «Ведомости» от 10 декабря (на этот день переведена и дата карточки, таблица FIXES).

Без ключа — сухой прогон; запись — `--write`. pending.json перечитывается прямо перед записью.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
CID = 'g11d3ff3a'
OLD = ('Владелица российской сети магазинов одежды Finn Flare Ксения Рясова рассматривает возможность продажи '
       'до 50% бизнеса стратегическому инвестору.')
NEW = 'Ксения Рясова сообщила, что готова продать половину Finn Flare стратегическому инвестору; покупателя пока нет.'
SRC = ['Ведомости', 'https://www.vedomosti.ru/business/articles/2026/12/10/1419805-vladelitsa-finn-flare-dopustila']


def fix(cards):
    out = []
    c = next(x for x in cards if x['id'] == CID)
    ev = c['events']
    assert len(ev) == 1 and ev[0]['kind'] == 'negotiations', ev
    if ev[0]['note'] != NEW:
        assert ev[0]['note'] == OLD and ev[0]['date'] == '2026-12-11', ev
        assert c['date'] == '2026-12-10' and SRC in c['src'], (c['date'], c['src'])
        ev[0]['note'] = NEW
        ev[0]['date'] = '2026-12-10'
        ev[0]['source'] = SRC
        out.append('events[0]: заметка пересказана, день и источник — «Ведомости» 10 декабря')
    return out


def main():
    write = '--write' in sys.argv
    with open(PENDING, encoding='utf-8') as f:      # читаем прямо перед записью
        data = json.load(f)
    lines = fix(data['cards'])
    for line in lines:
        print(CID, line)
    if not lines:
        print('нечего менять')
    elif write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main()
