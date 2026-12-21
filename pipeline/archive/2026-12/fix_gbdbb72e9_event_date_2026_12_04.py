# -*- coding: utf-8 -*-
"""Карточка gbdbb72e9 (очередь pending.json): этап «Сделка завершена» стоял днем статьи
(4 декабря 2026), а переход акций записан в ЕГРЮЛ 2 декабря 2026 (дата карточки,
date_basis registry). Находка второго чтения 4 декабря 2026.

Без ключа — сухой прогон; запись — --write.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID, OLD, NEW = 'gbdbb72e9', '2026-12-04', '2026-12-02'


def find(data):
    for path in ('pending.json', 'deals_promoted.json'):
        full = os.path.join(ROOT, 'static', 'data', path)
        data = json.load(open(full, encoding='utf-8'))
        for c in data.get('cards') or data.get('deals') or []:
            if c.get('id') == ID:
                return full, data, c
    raise SystemExit('карточки нет')


def main(write):
    full, data, card = find(None)          # читаем прямо перед записью
    ev = [e for e in card.get('events') or [] if e.get('kind') == 'closed']
    assert len(ev) == 1, ev
    if ev[0]['date'] == NEW:
        print('уже применено')
        return 0
    assert ev[0]['date'] == OLD and card.get('date') == NEW, (ev[0]['date'], card.get('date'))
    print('%s (%s): closed %s -> %s' % (ID, os.path.basename(full), OLD, NEW))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    ev[0]['date'] = NEW
    json.dump(data, open(full, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('Записано.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
