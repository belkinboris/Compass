# -*- coding: utf-8 -*-
"""Приемка 30 декабря 2026, карточка g9cf55eed (Лорс Мизаев купил «Агроном-Сад» у Ольги Белявцевой).

1) Порядок `src`: первой о сделке написал «Абирег» (25 декабря, с финансами и сведениями о
   покупателе), «Бизнес Журнал. Центр» — 29 декабря, newslipetsk.ru его пересказывает («сообщает
   „Бизнес Журнал“»). В `src` пересказ стоял первым, и в пост канала шла бы ссылка на него
   (docs/card_reading.md, «Агрегатор пересказал чужую статью»). Становится: «Абирег», «Бизнес
   Журнал. Центр», остальное в прежнем порядке.
2) Этап «Сделка завершена» стоял 29 декабря (день пересказа) со ссылкой на пересказ; дата карточки —
   24 декабря, день записи в ЕГРЮЛ (date_basis registry). Этапу — тот же день, источник — «Бизнес
   Журнал. Центр» («Запись о переходе доли появилась в ЕГРЮЛ 24 декабря»), и подпись.

`review.py` порядок `src` и поля этапа менять не умеет — разовый скрипт с assert на старое значение.
pending.json читается прямо перед записью.

Запуск: python3 pipeline/ingest/fixes_oneoff_g9cf55eed_src_event_2026_12_30.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'static', 'data', 'pending.json')
CID = 'g9cf55eed'
AB = 'https://abireg.ru/newsitem/120627-ubytochnyy-lipetskiy-proizvoditel-yablok-poluchil-novogo-vladeltsa-i-direktora/'
BJ = 'https://center.business-magazine.online/fn_2030369.html'
NOTE = 'Запись о переходе 100% долей к Лорсу Мизаеву внесена в ЕГРЮЛ 24 декабря 2026 года.'


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    cards = [c for c in pending['cards'] if c.get('id') == CID]
    assert len(cards) == 1, 'карточки %s в очереди нет (или уже в базе — тогда правится там)' % CID
    card = cards[0]
    assert 'Агроном-Сад' in card['title'], card['title']
    assert card['date'] == '2026-12-24' and card.get('date_basis') == 'registry', (card['date'], card.get('date_basis'))
    src = card['src']
    head = [s for u in (AB, BJ) for s in src if s[1] == u]
    assert len(head) == 2, src
    new_src = head + [s for s in src if s[1] not in (AB, BJ)]
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['date'] in ('2026-12-29', '2026-12-24') and ev.get('note') in ('', NOTE), ev
    new_ev = dict(ev, date='2026-12-24', note=NOTE, source=list(head[1]))
    if new_src == src and new_ev == ev:
        print('уже применено')
        return 0
    print(CID, 'src:', [s[1] for s in new_src])
    print(CID, 'events[0]:', new_ev)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    card['src'] = new_src
    ev.update(new_ev)
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
