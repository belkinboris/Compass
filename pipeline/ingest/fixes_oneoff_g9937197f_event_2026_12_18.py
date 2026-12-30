# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток, шаг 9), очередь pending.json.

g9937197f (RMP Avia Group / Volga-Dnepr Logistics B.V.): событие «Сделка завершена» стояло днем
публикации «Ъ» (16 декабря) и несло в note дословную фразу статьи. День события — 10 ноября 2026,
запись о переходе 100% в реестре Торговой палаты Нидерландов («приобрела 100% нидерландской
Volga-Dnepr Logistics B.V. 10 ноября, следует из имеющейся у “Ъ” выписки из реестра Торговой палаты
Нидерландов»); note пересказан своими словами. Дата карточки уже исправлена таблицей правок
(fixes/zzzq_intake_2026_12_18_g9937197f_structural.py).

Почему не FIXES: review.py не правит элементы events[].
Карточка ищется и в очереди, и в базе: публикация могла ее перенести. Без ключа — сухой прогон.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OLD_NOTE_START = 'RMP Avia Group L.L.C-FZ, зарегистрированная в Дубае в феврале 2026 года, приобрела 100%'
NEW_NOTE = ('По выписке из реестра Торговой палаты Нидерландов, 10 ноября 2026 года 100% Volga-Dnepr '
            'Logistics B.V. перешли к RMP Avia Group из Дубая.')


def main(write):
    for name in ('pending.json', 'deals_promoted.json'):
        path = os.path.join(ROOT, 'static', 'data', name)
        data = json.load(open(path, encoding='utf-8'))   # перечитано прямо перед записью
        for card in data.get('cards') or data.get('deals') or []:
            if card.get('id') != 'g9937197f':
                continue
            ev = card['events'][0]
            if ev['date'] == '2026-11-10' and ev['note'] == NEW_NOTE:
                print('g9937197f events[0]: уже актуально')
                return 0
            assert len(card['events']) == 1 and ev['kind'] == 'closed' and ev['date'] == '2026-12-16', ev
            assert ev['note'].startswith(OLD_NOTE_START), ev['note']
            assert card['date'] == '2026-11-10' and card.get('date_basis') == 'registry', card['date']
            print('%s g9937197f events[0]: date 2026-12-16 -> 2026-11-10; note -> %r' % (name, NEW_NOTE))
            if write:
                ev['date'] = '2026-11-10'
                ev['note'] = NEW_NOTE
                json.dump(data, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                print('Записано.')
            return 0
    print('карточка не найдена')
    return 1


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
