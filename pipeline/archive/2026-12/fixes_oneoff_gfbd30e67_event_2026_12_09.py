# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, шаг 9), очередь pending.json.

gfbd30e67 («Моторика» / «НьюСтеп»): этап events[0] черновик поставил днем статьи
и заметкой — обрезанным куском статьи АБН. День перехода доли по ЕГРЮЛ —
4 декабря, заметка переписана своими словами, источник этапа и первый источник
карточки — «Коммерсантъ» (АБН его пересказывает).

Почему не FIXES: элемент списка events[] и порядок src таблицей не правятся.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_HEAD = 'Производитель бионических протезов «Моторика» приобрел медтех-стартап'
NOTE = ('Группа «Моторика» стала единственным участником ООО «НьюСтеп»: по ЕГРЮЛ доля перешла к ней от '
        'ООО «СЗЦТТ» 4 декабря. О сделке сообщили обе стороны.')
KOMM = 'https://www.kommersant.ru/doc/9166485'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['gfbd30e67']
    changed = 0
    ev = card['events'][0]
    assert ev['kind'] == 'closed' and ev['date'] in ('2026-12-09', '2026-12-04'), ev
    assert ev['note'].startswith(OLD_HEAD) or ev['note'] == NOTE, ev['note']
    if ev['date'] != '2026-12-04' or ev['note'] != NOTE or ev['source'][1] != KOMM:
        ev['date'], ev['note'], ev['source'] = '2026-12-04', NOTE, ['Коммерсантъ', KOMM]
        changed += 1
    src = card['src']
    assert [s[1] for s in src].count(KOMM) == 1, src
    if src[0][1] != KOMM:
        src.sort(key=lambda s: s[1] != KOMM)
        changed += 1
    print('изменений: %d' % changed)
    if write and changed:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    elif not write:
        print('сухой прогон, запись — --write')


if __name__ == '__main__':
    main('--write' in sys.argv)
