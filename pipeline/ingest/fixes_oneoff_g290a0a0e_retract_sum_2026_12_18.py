# -*- coding: utf-8 -*-
"""Разовая правка, 18 декабря 2026 (приток): g290a0a0e (акции банка «Агропромкредит» обращены в доход государства).
enrich.py по заметке Право.ру от 18 декабря (отказ Верховного суда Бикову) предлагает записать сумму «40 млрд ₽».
Это не оценка банка, а совокупная стоимость всех изъятых по иску активов (уже
записана в eco.val). Чтобы статья не вернула число в поле суммы, оно
записывается в retracted.sum (docs/intake_run_known.md, «Шаг 13: откат значения»).
Без ключа — сухой прогон, запись — --write.
"""
import json, sys, os
BASE = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'deals_promoted.json')
VALUE = '40 млрд ₽'


def main():
    base = json.load(open(BASE, encoding='utf-8'))          # перечитываем прямо перед записью
    deal = next(d for d in base['deals'] if d['id'] == 'g290a0a0e')
    assert not deal.get('sum'), deal.get('sum')
    gone = deal.setdefault('retracted', {}).setdefault('sum', [])
    if VALUE in gone:
        print('g290a0a0e retracted.sum: уже записано')
    else:
        gone.append(VALUE)
        print('g290a0a0e retracted.sum: +', VALUE)
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
