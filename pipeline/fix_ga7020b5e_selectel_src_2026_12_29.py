# -*- coding: utf-8 -*-
"""Приток 29 декабря 2026: `enrich.py --write` дописал три новости о покупке «Т-Технологиями»
58% Selectel в карточку ga7020b5e («Т-Технологии» купили 100% «Точки») — совпал только
покупатель в кавычках. Источники снимаются с «Точки» (src и список источников этапа
закрытия) и переносятся в карточку самой сделки — g44155306 (Selectel).

`review.py` элемент из `src` снять не умеет — разовый скрипт с assert на старое значение.
База читается прямо перед записью.

Запуск: python3 pipeline/fix_ga7020b5e_selectel_src_2026_12_29.py [--write]
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'data', 'deals_promoted.json')
WRONG, RIGHT = 'ga7020b5e', 'g44155306'
MOVE = [['Ведомости', 'https://www.vedomosti.ru/investments/news/2026/12/29/1424732-kupili-selectel'],
        ['ТАСС', 'https://tass.ru/ekonomika/28463207'],
        ['Sostav.ru', 'https://www.sostav.ru/publication/t-tekhnologii-kupili-kontrolnyj-paket-v-selectel-89917.html']]


def main(write):
    base = json.load(open(BASE, encoding='utf-8'))  # читаем прямо перед записью
    deals = {d['id']: d for d in base['deals']}
    wrong, right = deals[WRONG], deals[RIGHT]
    assert 'Точк' in wrong['title'] and 'Selectel' in right['title'], (wrong['title'], right['title'])
    if not any(s in wrong['src'] for s in MOVE):
        print('уже применено')
        return 0
    wrong['src'] = [s for s in wrong['src'] if s not in MOVE]
    for ev in wrong.get('events') or []:
        if ev.get('sources'):
            ev['sources'] = [s for s in ev['sources'] if s not in MOVE]
    closed = [ev for ev in right.get('events') or [] if ev.get('kind') == 'closed']
    assert len(closed) == 1, closed
    for s in MOVE:
        if s not in right['src']:
            right['src'].append(s)
        if s not in closed[0].setdefault('sources', [closed[0]['source']]):
            closed[0]['sources'].append(s)
    print(WRONG, 'src:', len(wrong['src']), '|', RIGHT, 'src:', [s[0] for s in right['src']])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(base, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
