# -*- coding: utf-8 -*-
"""Карточка очереди ga37b2764 («Западнодвинская ЛК»), приемка 7 декабря 2026: этап «Сделка
завершена» родился из телеграм-поста «Сделки M&A» — в заметку попал обрезанный на полуслове
пост (со значком статуса и ошибкой «продали по 80%»), датой стал день появления поста, а
источником — агрегатор. Закрытие — 25 ноября 2026 года: это дата карточки (review.py,
structural_2026_12_07_intake.py), ее называет пост («закрыта 25 ноября 2026 года») и запись
ЕГРЮЛ (fns_owners.py 6950180899: 2026-11-25). Первоисточник — «Коммерсантъ», он уже стоит в src.
review.py элемент списка не адресует, proofread.py заметку не берет (пропадает слово «Статус»
из служебной строки поста) — поэтому разовый скрипт с assert на старое значение
(docs/card_editing_scripts.md).

Запуск: python3 pipeline/fix_ga37b2764_event_2026_12_07.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'pending.json')
CID = 'ga37b2764'
OLD_DATE, NEW_DATE = '2026-12-07', '2026-11-25'
OLD_NOTE_TAIL = 'Компания осуществляет лесоуправление и заготовку древесины на…'
NEW_NOTE = ('25 ноября 2026 года Алексей Грибанов и Руслан Пряников завершили продажу 80% долей '
            'ООО «Западнодвинская ЛК», лесозаготовительной компании из Тверской области.')
OLD_SOURCE = ['Телеграм-канал: Сделки M&A', 'https://t.me/dealsma/7663']
NEW_SOURCE = ['Коммерсантъ', 'https://www.kommersant.ru/doc/9164676']


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    card = next(c for c in pending['cards'] if c['id'] == CID)
    events = card['events']
    assert len(events) == 1 and events[0]['kind'] == 'closed', events
    ev = events[0]
    if ev['note'] == NEW_NOTE and ev['date'] == NEW_DATE and ev['source'] == NEW_SOURCE:
        print('уже применено')
        return 0
    assert ev['date'] == OLD_DATE, ev['date']
    assert ev['note'].endswith(OLD_NOTE_TAIL), ev['note']
    assert ev['source'] == OLD_SOURCE, ev['source']
    assert card['date'] == NEW_DATE and NEW_SOURCE in card['src'], (card['date'], card['src'])
    ev['date'], ev['note'], ev['source'] = NEW_DATE, NEW_NOTE, list(NEW_SOURCE)
    print(CID, 'events[0]:', NEW_DATE, '|', NEW_NOTE, '|', NEW_SOURCE[1])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
