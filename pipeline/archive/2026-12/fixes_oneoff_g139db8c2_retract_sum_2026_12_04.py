# -*- coding: utf-8 -*-
"""Разовая правка, 4 декабря 2026 (приток): g139db8c2 (S8 Capital / «Аквариус»).
enrich.py по заметке CNews от 3 декабря предлагает записать сумму сделки «10 млрд ₽».
Это не цена покупки, а вложения новых акционеров в компанию после сделки (уже
записаны в eco.context). Чтобы статья не вернула число в поле суммы, оно
записывается в retracted.sum (docs/intake_run_known.md, «Шаг 13: откат значения»).
Без ключа — сухой прогон, запись — --write.
"""
import json, sys, os
BASE = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'deals_promoted.json')
VALUE = '10 млрд ₽'


def main():
    base = json.load(open(BASE, encoding='utf-8'))          # перечитываем прямо перед записью
    deal = next(d for d in base['deals'] if d['id'] == 'g139db8c2')
    assert deal.get('sum') == 'Не раскрыта', deal.get('sum')
    gone = deal.setdefault('retracted', {}).setdefault('sum', [])
    if VALUE in gone:
        print('g139db8c2 retracted.sum: уже записано')
    else:
        gone.append(VALUE)
        print('g139db8c2 retracted.sum: +', VALUE)
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
