# -*- coding: utf-8 -*-
"""Приемка g5ca943ae (ООО «ЕвроАвтоЦентр» купило «НИКО-БАНК»), 4 декабря 2026:
две правки, которые не ложатся ни в review.py, ни в proofread.py. Карточка в
очереди (pending.json), не в базе.

1. Дата «2026-12-04» — день статьи ЕАН. Дня сделки источники не называют:
   пакеты продавали в сентябре (четыре сделки) и в ноябре (остаток) 2026 года,
   10.11.2026 — день предписания Банка России, а не сделки. По
   docs/card_status_dates.md («Нет дня — только год») дата и этап — «2026»;
   review.py день до года не снимает.
2. «Как устроена сделка»: доли Зеленцовых — по отчетности за 2021 год (ЕАН:
   «По последней открытой отчетности банка на 2021 год»); proofread.py новое
   число в прозу не пускает.

Запуск: python3 pipeline/fix_g5ca943ae_acceptance_2026_12_04.py [--write]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'ingest'))

ID = 'g5ca943ae'
EAN = 'https://eanews.ru/orenburg/20261204164515/orenburgskiy-oligarh-aleksandr-zelentsov-prodal-svoy-niko-bank'
Q_DATE = ('сначала в сентябре прошли четыре сделки по купле-продаже пакетов акций «Нико-банка», но информация о '
          'покупателях и размере проданных долей не раскрывалась. Было известно только, что держатели акций '
          'полностью вышли из капитала банка. Затем в ноябре были проданы оставшиеся акции банка.')
Q_2021 = ('По последней открытой отчетности банка на 2021 год, его основным владельцем являлся местный '
          'предприниматель и меценат Александр Зеленцов с долей 85,7426% напрямую и через три компании.')
OLD_DAY, NEW_DATE = '2026-12-04', '2026'
OLD_TAIL = 'По последней открытой отчетности ему принадлежало 85,7426%'
NEW_TAIL = 'По последней открытой отчетности банка, за 2021 год, ему принадлежало 85,7426%'


def apply(card):
    import fact_edit_guard
    n = 0
    if card.get('date') != NEW_DATE:
        assert card.get('date') == OLD_DAY and not card.get('date_basis'), (card.get('date'), card.get('date_basis'))
        card['date'] = NEW_DATE
        fact_edit_guard.log(card, 'date', NEW_DATE, Q_DATE, EAN, 'accept_2026_12_04_nikobank', '2026-12-04')
        n += 1
    ev = card['events'][0]
    if ev.get('date') != NEW_DATE:
        assert ev.get('kind') == 'closed' and ev.get('date') == OLD_DAY, ev
        ev['date'] = NEW_DATE
        n += 1
    struct = card['law']['struct']
    if NEW_TAIL not in struct:
        assert struct.count(OLD_TAIL) == 1, struct
        card['law']['struct'] = struct.replace(OLD_TAIL, NEW_TAIL)
        fact_edit_guard.log(card, 'law.struct', NEW_TAIL, Q_2021, EAN, 'accept_2026_12_04_nikobank', '2026-12-04')
        n += 1
    return n


def main(write):
    import promote
    pending = promote.load_pending()          # перечитывается прямо перед записью
    card = next(c for c in pending['cards'] if c['id'] == ID)
    n = apply(card)
    if not n:
        print('Уже применено.')
        return
    print('дата: %s; этап: %s' % (card['date'], card['events'][0]['date']))
    print(card['law']['struct'])
    if write:
        promote.save_pending(pending)
        print('Записано: %d правок.' % n)
    else:
        print('Сухой прогон: %d правок. Запись — с ключом --write.' % n)


if __name__ == '__main__':
    main('--write' in sys.argv[1:])
