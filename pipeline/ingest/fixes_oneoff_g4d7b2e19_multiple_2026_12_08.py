# -*- coding: utf-8 -*-
"""Разовая правка, 8 декабря 2026 (приток, шаг 14): g4d7b2e19 (Альфа-Банк / «Медси»).
Сырье d72217993 (АБН, пересказ РБК) — та же новость о фонде для клиентов банка, что внесена
7 декабря; нового в ней одно: оценка «Медси» на этапе pre-IPO. Фраза дописывается к extra
(таблица FIXES дописывать к прозе не умеет). Без ключа — сухой прогон, запись — --write.
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'static', 'data', 'deals_promoted.json')
SRC = ['АБН', 'https://abn.agency/2026/12/08/alfa-bank-vyvodit-medsi-na-pre-ipo/']
# цитата: «На этапе pre-IPO стоимость «Медси» определена исходя из мультипликатора 8,3x EV/OIBDA за 2026 год.»
TAIL = 'После октябрьской сделки в совете директоров «Медси» появился представитель банка.'
ADD = ' Для этого предложения «Медси» оценили с мультипликатором 8,3x EV/OIBDA за 2026 год.'


def main():
    data = json.load(open(DATA, encoding='utf-8'))        # перечитываем прямо перед записью
    c = next(d for d in data['deals'] if d['id'] == 'g4d7b2e19')
    assert c['extra'].endswith(TAIL) or c['extra'].endswith(ADD), c['extra'][-200:]
    if not c['extra'].endswith(ADD):
        c['extra'] += ADD
    if SRC[1] not in {s[1] for s in c['src']}:
        c['src'].append(list(SRC))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import proofread
    proofread.absorb_fixes(c, {'extra'})
    print('g4d7b2e19 extra: …' + c['extra'][-170:])
    if '--write' in sys.argv:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
