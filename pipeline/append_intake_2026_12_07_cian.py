# -*- coding: utf-8 -*-
"""Приток 7 декабря 2026: дополнение известной карточки вместо новой.

g9b4c2e71 («Т-Технологии» собираются купить до 100% «Циана») — событие: совет директоров
«Циана» рекомендовал акционерам принять добровольное предложение (сообщение «Циана»,
пересказ VC.ru, 07.12.2026). Сырье d30014769 помечено дополнением этой карточки.

Источник добавлен партией fixes/intake_2026_12_07_cian.py (поле src).
Запуск: python3 pipeline/append_intake_2026_12_07_cian.py [--write]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.dirname(HERE), 'static', 'data', 'deals_promoted.json')

EVENT = {
    'kind': 'negotiations',
    'date': '2026-12-07',
    'title': 'Совет директоров «Циана» рекомендовал принять предложение',
    'note': 'Директора «Циана» сочли 993,05 ₽ за акцию справедливой и обоснованной на сегодня ценой, '
            'хотя на долгом горизонте видят у бизнеса и у акций существенный потенциал роста. О планах '
            '«Т-Технологий» в отношении компании и ее сотрудников совет судить не взялся: в предложении '
            'их нет. Решение о продаже остается за каждым акционером; срок — до 24 февраля 2027 года.',
    'source': ['VC.ru', 'https://vc.ru/money/3304677-cian-rekomendoval-prinyat-predlozhenie-t-tehnologiy?from=rss'],
}


def main(write):
    data = json.load(open(BASE, encoding='utf-8'))   # перечитываем прямо перед записью
    card = {d['id']: d for d in data['deals']}['g9b4c2e71']
    events = card['events']
    if any(e.get('date') == EVENT['date'] and e.get('title') == EVENT['title'] for e in events):
        print('Правок: 0')
        return
    assert events[-1]['date'] == '2026-11-24' and events[-1]['kind'] == 'offer', events[-1:]
    assert card['status'] == 'Обсуждается', card['status']
    events.append(EVENT)
    print('Правок: 1')
    if write:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон. Запись — с ключом --write.')


if __name__ == '__main__':
    main('--write' in sys.argv)
