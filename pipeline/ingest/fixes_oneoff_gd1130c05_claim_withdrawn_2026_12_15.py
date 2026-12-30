# -*- coding: utf-8 -*-
"""Разовая правка, 15 декабря 2026 (приток, шаг 14): карточка gd1130c05
(«Арт-Финанс» / российский бизнес Volkswagen). В extra стоял спор сентября
2026 года: «Камея» требовала признать продажу калужского завода
недействительной. 15 декабря «Коммерсантъ» сообщил, что заявление отозвано и
суд 9 декабря прекратил производство (сырье d37571737, текст —
data/inbox/raw/2026-12-15-articles.jsonl). Сделка и ее статус те же; к прозе
дописывается исход спора, карточке добавляется источник.
Почему не FIXES: предложение дописывается к стоящему тексту.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import mass_edit_guard   # noqa: E402

DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
CID = 'gd1130c05'
KOMM = ['Коммерсантъ (15.12.2026)', 'https://www.kommersant.ru/doc/9185112']
OLD_TAIL = 'добивается возврата проданных долей в конкурсную массу концерна.'
ADD = (' В декабре 2026 года «Камея» свое заявление отозвала: 9 декабря Арбитражный суд Москвы принял отказ и '
       'прекратил производство, так что продажу калужского завода больше никто не оспаривает.')
NOT_PARTIES = ('Юрлица из текста источника, не стороны этой сделки (приток, 15 декабря 2026): «Порше Руссланд» и '
               '«Порше Файнэншл Сервисиз Руссланд» — их доли суд включил в конкурсную массу Volkswagen AG, '
               'в продажу 2023 года они не входили.')


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    extra = card['extra']
    assert extra.endswith(OLD_TAIL) or extra.endswith(ADD), extra[-200:]
    if not extra.endswith(ADD):
        card['extra'] = extra + ADD
    if KOMM[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(KOMM))
    # запись FIXES по дописанному полю считается примененной (docs/card_editing.md)
    sys.path.insert(0, HERE)
    import proofread
    proofread.absorb_fixes(card, {'extra'})
    notes = card.setdefault('accepted_notes', {})
    assert notes.get('not_parties') in (None, NOT_PARTIES), notes.get('not_parties')
    notes['not_parties'] = NOT_PARTIES
    print('%s: источников %d | хвост: …%s' % (CID, len(card['src']), card['extra'][-150:]))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
