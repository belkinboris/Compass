# -*- coding: utf-8 -*-
"""gb8e42aa0 («Черкизово» / «Останкино»): первоисточник — первым в `src`.

Карточка пришла по пересказу «Делового Петербурга»; все издания пересказывают
статью «Коммерсанта» от 9 декабря 2026. Первый источник идет в пост
(docs/card_reading.md, «Агрегатор пересказал чужую статью»), поэтому статья
«Коммерсанта» переставляется на первое место. Состав источников не меняется.

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PENDING = os.path.join(HERE, '..', '..', 'static', 'data', 'pending.json')
# 11 декабря 2026, вечер: сделка закрыта — первым идет «Коммерсантъ» о закрытии (второе чтение:
# пост «купила» ссылался на заметку о переговорах). Заметка от 9 декабря остается в списке.
URL = 'https://www.kommersant.ru/doc/9182819'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # читается прямо перед записью
    card = next(c for c in data['cards'] if c['id'] == 'gb8e42aa0')
    src = card['src']
    assert sum(1 for s in src if s[1] == URL) == 1, src
    if src[0][1] == URL:
        print('уже применено')
        return 0
    new = [s for s in src if s[1] == URL] + [s for s in src if s[1] != URL]
    assert sorted(map(tuple, new)) == sorted(map(tuple, src))
    print('src: %s -> %s' % ([s[0] for s in src], [s[0] for s in new]))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    card['src'] = new
    with open(PENDING, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
