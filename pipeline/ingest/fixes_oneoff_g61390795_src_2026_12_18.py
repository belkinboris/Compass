# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 10а), очередь pending.json.

g61390795 («Просвещение» / IThub и Ultimate Education): из источников снимается «Коммерсантъ»
(kommersant.ru/doc/7213738, 8 октября 2024) — статья о планах IPO Ultimate Education, не об этой
сделке. Приемка добавила ее ради оценки Алексея Примака; оценка 2024 года из текста уже снята
(второе чтение), и других фактов карточки на этой статье не держится.

Почему не FIXES: поле src в review.py аддитивное, снять адрес таблицей нельзя.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
URL = 'https://kommersant.ru/doc/7213738'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g61390795']
    keep = [s for s in card['src'] if s[1] != URL]
    if len(keep) == len(card['src']):
        print('g61390795 src: уже актуально')
        return
    assert len(keep) == len(card['src']) - 1 and len(keep) >= 2, card['src']
    assert 'Примак' not in json.dumps([card.get('eco'), card.get('law'), card.get('extra')], ensure_ascii=False)
    print('g61390795 src: снят %s, осталось %d' % (URL, len(keep)))
    if write:
        card['src'] = keep
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
