# -*- coding: utf-8 -*-
"""Карточка g707211ba (консорциум Тодда Боэли / LUKOIL International GmbH): в «Ход сделки»
дописан этап 11 декабря 2026 — заявка на разрешение сделки подана в OFAC (слова Вагита
Алекперова, РБК со ссылкой на ТАСС). Статус карточки не меняется: согласования нет,
это не новость для отдельного поста. Элемент списка `events` таблица FIXES не пишет
(docs/card_editing_scripts.md), тексты разделов — fixes/zzv_g707211ba_ofac_filing_2026_12_11.py.

Запуск: python3 pipeline/fix_g707211ba_ofac_filing_event_2026_12_11.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CARD_ID = 'g707211ba'
URL = 'https://www.rbc.ru/business/11/12/2026/6b1bcb854841177d15299624'
# Источник: «Основатель ЛУКОЙЛа подчеркнул, что Управление по контролю за иностранными активами
# (OFAC) Минфина США пока не одобрило сделку … но заявка уже подана»; «Пока все. Но там дальше
# может все измениться».
EVENT = {
    'kind': 'other',
    'date': '2026-12-11',
    'title': 'Заявка в OFAC подана',
    'note': ('Основатель ЛУКОЙЛа Вагит Алекперов сообщил, что заявка на разрешение сделки подана в OFAC, '
             'но ведомство ее пока не согласовало. По его словам, состав продаваемых активов еще может '
             'измениться.'),
    'source': ['РБК', URL],
}


def main(write):
    # файл читается прямо перед записью: чужой пуш не затирается
    data = json.load(open(PATH, encoding='utf-8'))
    card = next(d for d in data['deals'] if d['id'] == CARD_ID)
    events = card.setdefault('events', [])
    if any(e.get('source', [None, None])[1] == URL for e in events):
        print('этап уже записан')
        return
    assert card.get('status') == 'Подписана', card.get('status')
    assert [e.get('kind') for e in events] == ['signed', 'negotiations'], events
    events.append(dict(EVENT))
    print('%s: этап %s %s — %s' % (CARD_ID, EVENT['kind'], EVENT['date'], EVENT['title']))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
