# -*- coding: utf-8 -*-
"""Разовая правка, 22 декабря 2026 (приток, приемка), очередь pending.json.

g3b409827 (ГК ВСК / John Crane / «ДКИ Компрессорное оборудование»), этап «Сделка завершена»:
  * заметка была обрывком поста-находки (многоточие на середине, рубрики «Статус сделки»,
    «Объект сделки») — пересказана целиком;
  * день этапа — 18 декабря 2026 (запись ЕГРЮЛ; «Ъ»: «Обновление зарегистрировано 18 декабря
    2026 года»), а не 21 декабря, день поста;
  * источник этапа — статья «Ъ-Прикамье» из src карточки, а не канал-находка.

Почему не FIXES и не proofread.py: элемент списка events[] таблицей не правится, а вычитка
отказывает («из new пропало имя «Статус», «Объект»» — это рубрики поста, а не имена).
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
ID = 'g3b409827'
OLD_START = 'ГК ВСК выкупила оставшиеся 50% пермского производителя'
NOTE = ('ГК ВСК выкупила у британской John Crane оставшиеся 50% ООО «ДКИ Компрессорное оборудование» '
        'и стала единственным владельцем компании. Переход доли зарегистрирован 18 декабря 2026 года.')
SRC_URL = 'https://www.kommersant.ru/doc/9205171'


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}[ID]
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    assert card['date'] == '2026-12-18' and card.get('date_basis') == 'registry', card['date']
    src = [s for s in card['src'] if s[1] == SRC_URL]
    assert len(src) == 1, card['src']
    ev = card['events'][0]
    assert ev['note'] == NOTE or ev['note'].startswith(OLD_START), ev['note']
    assert ev['date'] in ('2026-12-21', '2026-12-18'), ev['date']
    new = dict(ev, note=NOTE, date='2026-12-18', source=list(src[0]))
    changed = new != ev
    print(ID, 'events[0] (note, date, source):', 'правим' if changed else 'уже актуально')
    if changed and write:
        ev.update(new)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
