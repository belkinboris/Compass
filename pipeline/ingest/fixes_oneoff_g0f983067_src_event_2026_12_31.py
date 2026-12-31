# -*- coding: utf-8 -*-
"""Приток 31 декабря 2026, карточка g0f983067 (АО «ПластКапитал» купило «Бипласт» у Ольги Белявцевой).

1) Порядок `src`: первым о сделке вышло сообщение стороны на «Интерфаксе» (29 декабря), «Абирег»
   написал 31 декабря. Становится: «Интерфакс», «Абирег», остальное в прежнем порядке.
2) Этап «Сделка завершена» стоял 31 декабря (день статьи) с заголовком статьи в подписи. Дата
   карточки — 28 декабря (день сделки по сообщению стороны). Этапу — тот же день, источник —
   «Интерфакс», подпись своими словами.

`review.py` порядок `src` и поля этапа менять не умеет — разовый скрипт с assert на старое значение.
pending.json читается прямо перед записью.

Запуск: python3 pipeline/ingest/fixes_oneoff_g0f983067_src_event_2026_12_31.py [--write]
"""
import json
import os
import sys

PENDING = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'static', 'data', 'pending.json')
CID = 'g0f983067'
AB = 'https://abireg.ru/newsitem/120815-olga-belyavtseva-prodala-lipetskiy-biplast-novorozhdennoy-kompanii-s-kapitalom-10-tysyach-rubley/'
IF = 'https://www.interfax.ru/pressreleases/1139548'
OLD_NOTE = 'Ольга Белявцева продала липецкий «Бипласт» новорожденной компании с капиталом 10 тысяч рублей'
NOTE = 'АО «ПластКапитал» 28 декабря 2026 года получило от Ольги Белявцевой 100% ООО «Бипласт».'


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    cards = [c for c in pending['cards'] if c.get('id') == CID]
    assert len(cards) == 1, 'карточки %s в очереди нет (или уже в базе — тогда правится там)' % CID
    card = cards[0]
    assert 'Бипласт' in card['title'] and card['date'] == '2026-12-28', (card['title'], card['date'])
    src = card['src']
    head = [s for u in (IF, AB) for s in src if s[1] == u]
    assert len(head) == 2, src
    new_src = head + [s for s in src if s[1] not in (IF, AB)]
    assert len(card['events']) == 1 and card['events'][0]['kind'] == 'closed', card['events']
    ev = card['events'][0]
    assert ev['date'] in ('2026-12-31', '2026-12-28') and ev.get('note') in (OLD_NOTE, NOTE), ev
    new_ev = dict(ev, date='2026-12-28', note=NOTE, source=list(head[0]))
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
