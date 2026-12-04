# -*- coding: utf-8 -*-
"""Приток 4 декабря 2026, карточка g81d0b5d1 (ГК «Развитие» купила шесть площадок с
недостроями в Подмосковье): дата годом. 4 декабря — день сводного сообщения компании;
площадки покупались в разное время (в сообщении компании 16 ноября «Саввинский» и
«Гардарика Клаб» уже названы в портфеле), дней сделок источники не называют
(docs/card_status_dates.md, «Нет дня — только год»). review.py год не принимает.
По приемке очищено extra: оно повторяло «Оценку и цену» и «Финансовый контекст».

Запуск: python3 pipeline/fix_g81d0b5d1_year_date_2026_12_04.py [--write]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingest'))
ID = 'g81d0b5d1'


def main(write):
    import promote
    pending = promote.load_pending()
    card = next(c for c in pending['cards'] if c['id'] == ID)
    assert card['date'] in ('2026-12-04', '2026'), card['date']
    card['date'] = '2026'
    card.pop('date_basis', None)
    assert card['events'][0]['kind'] == 'closed', card['events'][0]
    card['events'][0]['date'] = '2026'
    card['extra'] = None
    print(card['date'], card['events'][0])
    if write:
        promote.save_pending(pending)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
