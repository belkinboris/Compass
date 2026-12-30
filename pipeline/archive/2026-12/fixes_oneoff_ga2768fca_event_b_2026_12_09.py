# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, 17:20), очередь pending.json.

ga2768fca: второе чтение — заметка этапа events[0] говорила «за акции
заплачено», а URA.RU об оплате не пишет («Акции крупного предприятия приобрело
ООО «Юграпромбезопасность» за 226,8 млн рублей»). Стало «акции куплены за».

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
OLD = 'за акции заплачено 226,8 млн ₽'
NEW = 'акции куплены за 226,8 млн ₽'


def main(write):
    for path, key in ((PENDING, 'cards'), (BASE, 'deals')):
        data = json.load(open(path, encoding='utf-8'))   # перечитано прямо перед записью
        hit = [d for d in data[key] if d['id'] == 'ga2768fca']
        if not hit:
            continue
        ev = hit[0]['events'][0]
        if NEW in ev['note']:
            print('уже применено:', path)
            return
        assert ev['note'].count(OLD) == 1, ev['note']
        ev['note'] = ev['note'].replace(OLD, NEW)
        print(os.path.basename(path), '->', ev['note'])
        if write:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            print('Записано.')
        else:
            print('Сухой прогон. Запись — --write.')
        return
    raise SystemExit('карточки ga2768fca нет ни в очереди, ни в базе')


if __name__ == '__main__':
    main('--write' in sys.argv)
