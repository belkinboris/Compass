# -*- coding: utf-8 -*-
"""Этап «переговоры завершены» в карточке `gb6b371c3` (MOL покупает 56,15% NIS).

ОТКУДА ФАКТ. Приток 11 декабря 2026: «Интерфакс» (10 декабря 2026) со ссылкой
на венгерский портал HVG — директор MOL Дьердь Бача сказал, что MOL
договорилась с Сербией и российскими владельцами, переговоры завершены, ждут
одобрения США. Новость пришла отдельной карточкой `gfb2198d4` (сырье, взятое в
работу), но сделка в базе уже есть — это ее этап, а не новая карточка.

ЧЕГО НЕ ДЕЛАЕМ. Статус не двигаем: сделка не закрыта, одобрения США нет.
Не через review.py: элемент списка `events[]` (docs/card_editing_scripts.md),
цитата пишется в `fact_log`.

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
PATH = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gb6b371c3'
URL = 'https://www.interfax.ru/business/1134725'
SRC = ['Интерфакс', URL]
QUOTE = ('Венгерская нефтегазовая компания MOL достигла договоренности с Сербией и российским '
         'владельцем ("Газпром нефтью" и "Газпромом" ) о приобретении контрольной доли в '
         'сербской компании NIS, сообщил венгерский портал HVG со ссылкой на стратегического '
         'исполнительного директора MOL Дьёрде Бача. Переговоры между сторонами завершены, и '
         'сейчас ожидается одобрение со стороны США.')
EVENT = {
    'kind': 'negotiations',
    'date': '2026-12-10',
    'title': 'Переговоры завершены, стороны ждут одобрения США',
    'note': ('Директор MOL по стратегии Дьердь Бача сообщил венгерскому порталу HVG, что MOL '
             'договорилась с Сербией и российскими владельцами NIS — «Газпром нефтью» и '
             '«Газпромом» — о покупке контрольной доли. По его словам, переговоры завершены, '
             'стороны ждут одобрения США, а получение этого одобрения из-за санкций идет '
             'медленно.'),
    'source': SRC,
}


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    events = deal['events']
    if any(e.get('source', [None, None])[1] == URL for e in events):
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert deal['status'] == 'Обсуждается' and 'NIS' in deal['title'], (deal['status'], deal['title'])
    assert [e['kind'] for e in events] == ['negotiations', 'signed', 'other'], events
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal['src'])
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('events += %r' % EVENT)
    print('src: %s' % ('добавляем ' + repr(SRC) if src_new else 'уже есть'))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    events.append(EVENT)
    if src_new:
        deal['src'].append(SRC)
    fact_edit_guard.log(deal, 'events', deal['events'], QUOTE, URL,
                        'fixes_oneoff_gb6b371c3_nis_talks_2026_12_11')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
