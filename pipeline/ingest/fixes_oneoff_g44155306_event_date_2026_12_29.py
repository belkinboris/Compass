# -*- coding: utf-8 -*-
"""Разовая правка, 29 декабря 2026 (тема «Клод»), база deals_promoted.json.

g44155306 («Т-Технологии» купили 58% Selectel): событие «Сделка завершена» стояло днем сообщения,
29 декабря. По существенному факту «Т-Технологий» (п. 2.9, https://e-disclosure.azipi.ru/messages/4625216/)
акции перешли 25 декабря 2026 года — та же дата записана в поле date правкой FIXES
(zzzzzzzzzzx_claude_topic_2026_12_29_g44155306_sellers.py). Заодно снята устаревшая заметка приемки
«продавцов стороны не назвали»: продавцы теперь стоят в seller и в law.struct.

Почему не FIXES: дата события и заметки приемки таблицей не правятся.
Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
ID = 'g44155306'
NOTE = ('Продавцов двое названных, одним профилем они не записываются: Servertech Holding Ltd (ОАЭ, контролирующее '
        'лицо — Вячеслав Мирилашвили; пакет с 38,594% до 6,504%) и инвестиционное товарищество «Тир Пять Инвестиций» '
        'под управлением АО «Солнечный ветер» Геворка Вермишяна (с 28,8643% до 4,8643%) — по сообщениям АО «Селектел» '
        'на e-disclosure 29.12.2026 и Интерфаксу; остальных продавцов-миноритариев стороны не назвали. История '
        'участников ЕГРЮЛ (API-ФНС, fns_owners.py, ИНН 7810962785) проверена: АО «Селектел» — акционерное общество, '
        'акционеров реестр не показывает.')


def main(write):
    data = json.load(open(BASE, encoding='utf-8'))   # перечитано прямо перед записью
    card = {c['id']: c for c in data['deals']}[ID]
    assert card['date'] == '2026-12-25' and card.get('seller'), (card['date'], card.get('seller'))
    ev = [e for e in card['events'] if e['kind'] == 'closed']
    assert len(ev) == 1 and ev[0]['date'] in ('2026-12-29', '2026-12-25'), ev
    notes = card['accepted_notes']['no_profile']
    assert notes['seller'].startswith('Продавцов 58% стороны не назвали') or notes['seller'] == NOTE, notes['seller'][:80]
    todo = []
    if ev[0]['date'] != '2026-12-25':
        todo.append('events.closed.date: 2026-12-29 -> 2026-12-25')
    if notes['seller'] != NOTE:
        todo.append('accepted_notes.no_profile.seller: продавцы названы')
    print(ID, '; '.join(todo) or 'уже актуально')
    if write and todo:
        ev[0]['date'] = '2026-12-25'
        notes['seller'] = NOTE
        json.dump(data, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Записано.')


if __name__ == '__main__':
    main('--write' in sys.argv)
