# -*- coding: utf-8 -*-
"""Разовая правка, 9 декабря 2026 (приток, 17:20), очередь pending.json.

g7cc7660e («Соврудник» / четыре ООО «БТС-Мост Холдинга»): заметка этапа
events[0] была обрывком первого абзаца АБН («…включая…») с днем статьи.
Переписана по фактам, день — запись ЕГРЮЛ 8 декабря 2026 (API-ФНС).

Почему не FIXES: элемент списка events[] таблицей не правится.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')
OLD_TAIL = 'включая…'
NOTE = ('ООО «Соврудник», дочернее общество ЮГК, получило 100% долей в четырех челябинских обществах — '
        '«Бизнес-актив», «УК ЮГК», «Хоум» и «Уралтранскомплект». Раньше они принадлежали «БТС-Мост Холдингу», '
        'основному акционеру ЮГК.')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = [d for d in data['cards'] if d['id'] == 'g7cc7660e']
    assert card, 'карточки g7cc7660e в очереди нет'
    ev = card[0]['events'][0]
    if ev['note'] == NOTE:
        print('уже применено')
        return
    assert ev['note'].endswith(OLD_TAIL), ev['note']
    assert ev['date'] == '2026-12-09', ev['date']
    ev['note'], ev['date'] = NOTE, '2026-12-08'
    print(ev)
    if write:
        with open(PENDING, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
