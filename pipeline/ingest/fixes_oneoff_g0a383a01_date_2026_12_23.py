# -*- coding: utf-8 -*-
"""Разовая правка, 23 декабря 2026 (приток, шаг 9), очередь pending.json.

g0a383a01 (СЗ «Лобня-А» / Первая образцовая типография, участок на Ленинском, 139): дата карточки — годом. 23 декабря — день
публикации «Делового Петербурга»; дня договора и регистрации права в источниках нет
(docs/card_status_dates.md; замечание приемки).

Почему не FIXES: review.py принимает дату только в виде ГГГГ-ММ-ДД.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PENDING = os.path.join(ROOT, 'static', 'data', 'pending.json')


def main(write):
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}['g0a383a01']
    if card['date'] == '2026' and not card.get('date_basis'):
        print('g0a383a01 date: уже актуально')
        return
    assert card['date'] == '2026-12-23' and not card.get('date_basis'), (card['date'], card.get('date_basis'))
    print('g0a383a01 date: 2026-12-23 -> 2026')
    if write:
        card['date'] = '2026'
        card.pop('date_basis', None)
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)


def events(write):
    """Этап «Сделка завершена» стоял днем статьи — та же дата годом (events таблицей FIXES не правятся)."""
    data = json.load(open(PENDING, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['cards']}.get('g0a383a01')
    if not card:
        print('g0a383a01: в очереди нет'); return
    ev = card['events'][0]
    if ev['date'] == '2026':
        print('g0a383a01 events[0].date: уже актуально'); return
    assert ev['date'] == '2026-12-23' and ev['kind'] == 'closed', ev
    print('g0a383a01 events[0].date: 2026-12-23 -> 2026')
    if write:
        ev['date'] = '2026'
        json.dump(data, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    events('--write' in sys.argv)
