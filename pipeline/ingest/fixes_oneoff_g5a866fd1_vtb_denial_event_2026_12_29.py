# -*- coding: utf-8 -*-
"""Этап «ВТБ заявил, что не ведет переговоров о покупке БКС» в карточке
`g5a866fd1` (ВТБ может купить брокерский бизнес БКС).

ОТКУДА ФАКТ. Приток 29 декабря 2026: заявление первого зампреда правления ВТБ
Дмитрия Пьянова (Интерфакс; то же у РБК, ТАСС, ПРАЙМ, «Бизнес Online» — сырье
d41458971, d53867299, d74659231, d74898928, d41318945). Карточка говорила
«ВТБ не комментирует» — теперь банк ответил. Статус остается «Обсуждается»:
«Не состоялась» при слухе и опровержении ставит владелец
(docs/card_status_dates.md, «Под вопросом»). Вид этапа — `other`, отдельного
поста о нем нет.

Не через review.py: `events` — список (docs/card_editing_scripts.md).
`extra` и `src` — партией fixes/zzzzzzzzzzu_intake_2026_12_29_g5a866fd1_vtb_denial.py.

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
PATH = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'g5a866fd1'
URL = 'https://www.interfax.ru/business/1139536'
QUOTE = ('ВТБ не ведет переговоры и не заинтересован в покупке БКС, заявил первый зампред '
         'правления банка Дмитрий Пьянов.')
EVENT = {'date': '2026-12-29', 'kind': 'other',
         'title': 'ВТБ заявил, что не ведет переговоров о покупке БКС',
         'note': 'Первый зампред правления ВТБ Дмитрий Пьянов заявил, что банк не вел переговоров '
                 'с БКС и покупать компанию не планирует.',
         'source': ['Интерфакс', URL]}


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    events = deal.setdefault('events', [])
    if any(e.get('source', [None, None])[1] == URL for e in events):
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert [e['kind'] for e in events] == ['negotiations', 'other'], 'events изменились, перепроверьте: %r' % events
    assert deal['status'] == 'Обсуждается', deal['status']
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('events += %r' % EVENT)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    events.append(EVENT)
    fact_edit_guard.log(deal, 'events', deal['events'], QUOTE, URL,
                        'fixes_oneoff_g5a866fd1_vtb_denial_event_2026_12_29')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
