# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026 (приток, шаг 13): карточка g2d90c4d5
(ИНГ Банк / «Глобал Девелопмент»). «Абирег» 8 декабря пересказал то же
распоряжение № 467-рп от 7 декабря; `enrich.py` предлагал завести второй
этап `approval` с датой публикации (8 декабря) поверх стоящего с утра этапа
от 7 декабря. Статья прочитана целиком: новых фактов нет. Источник дописан к
стоящему этапу и в `src`, второй этап не создается — после этого `enrich.py`
узнает адрес и молчит (docs/intake_run_known.md, шаг 13).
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
CID = 'g2d90c4d5'
# полный адрес — по нему enrich.py узнает уже привязанный источник
ABIREG = ['Абирег', 'https://abireg.ru/newsitem/120044-putin-razreshil-global-development-kupit-4-77-mln-aktsiy-ing-banka/']


def edit(card):
    ev = [e for e in card['events'] if e.get('kind') == 'approval']
    assert len(ev) == 1 and ev[0]['date'] == '2026-12-07', ev
    assert card['status'] == 'Согласование получено', card['status']
    if ABIREG[1] not in {s[1] for s in ev[0]['sources']}:
        ev[0]['sources'].append(list(ABIREG))
    if ABIREG[1] not in {s[1] for s in card['src']}:
        card['src'].append(list(ABIREG))


def main():
    old = json.load(open(DATA, encoding='utf-8'))
    new = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    card = next(d for d in new['deals'] if d['id'] == CID)
    edit(card)
    print('%s: этапов: %d | источников этапа: %d | источников: %d' % (
        CID, len(card['events']),
        len([e for e in card['events'] if e.get('kind') == 'approval'][0]['sources']), len(card['src'])))
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
