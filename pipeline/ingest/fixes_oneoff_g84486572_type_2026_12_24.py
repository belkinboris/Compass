# -*- coding: utf-8 -*-
"""Разовая правка, 24 декабря 2026 (приток), очередь pending.json.

g84486572 (бренд Moroshka / Giper.fm): тип «M&A» -> «Передача в управление». ООО «Морошка» дало Giper.fm
исключительную лицензию на бренд до конца 2029 года, Giper.fm ведет операционное управление брендом;
собственность не переходит («Ъ»: «Giper.fm взял под управление бренд Moroshka», «заключил лицензионный
договор … и займется его операционным управлением»).

Дата: «2026-12-23» -> «2026» (review.py принимает только ГГГГ-ММ-ДД).

Почему не FIXES: словарь review.TYPE_WORDS ждет «в управление»/«управляющ»/«управления», а в статьях
«под управление» и «управлением».
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g84486572'
NEW = 'Передача в управление'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    assert card['type'] in ('M&A', NEW), card['type']
    # Второе чтение: день подписания договора не назван ни в одном источнике, 23 декабря 2026 —
    # день публикации «Ъ» и CNews; нет дня — только год (docs/card_status_dates.md).
    assert card['date'] in ('2026-12-23', '2026'), card['date']
    changed = card['type'] != NEW or card['date'] != '2026'
    print(ID, 'type, date:', 'правим' if changed else 'уже актуально')
    if changed and write:
        card['type'] = NEW
        card['date'] = '2026'
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
