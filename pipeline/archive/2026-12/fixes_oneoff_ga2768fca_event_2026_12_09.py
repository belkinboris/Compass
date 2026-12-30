# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток), очередь pending.json.

ga2768fca («Юграпромбезопасность» / «Ямальская противофонтанная часть»):
заметка этапа events[0] писалась по анонсу URA.RU и говорила «цена продажи не
опубликована». Полный текст статьи (прочитан браузером, лежит на диске) цену
называет — 226,8 млн ₽, а лот 9 декабря на площадке завершен.

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_TAIL = 'цена продажи не опубликована.'
NOTE = ('«Ямальскую противофонтанную часть», принадлежавшую ЯНАО, купило на государственных торгах '
        'ООО «Юграпромбезопасность» из ХМАО. По сообщению URA.RU, за акции заплачено 226,8 млн ₽ — '
        'столько же составляла начальная цена лота.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['ga2768fca']
    ev = card['events'][0]
    assert ev['kind'] == 'closed' and ev['date'] == '2026-12-07', ev
    assert ev['note'].endswith(OLD_TAIL) or ev['note'] == NOTE, ev['note']
    changed = int(ev['note'] != NOTE)
    ev['note'] = NOTE
    print('изменений: %d' % changed)
    if write and changed:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('записано')
    elif not write:
        print('сухой прогон, запись — --write')


if __name__ == '__main__':
    main('--write' in sys.argv)
