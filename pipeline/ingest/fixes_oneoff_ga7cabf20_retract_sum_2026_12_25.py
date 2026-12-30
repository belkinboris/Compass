# -*- coding: utf-8 -*-
"""Разовая правка, 25 декабря 2026 (приток): ga7cabf20 (РПК купила «Донуголь» у Ахмета Паланкоева).
enrich.py по заметкам «Коммерсанта» от 25 декабря предлагает записать сумму «15 млрд ₽».
Это не цена сделки, а вложения, которые РПК обещает за три года в три шахты («В развитие
трех шахт в регионе РПК хочет вложить 15 млрд руб. за три года»); условия сделки не раскрыты.
Чтобы статья не вернула число в поле суммы, оно записывается в retracted.sum
(docs/intake_run_known.md, «Шаг 13: откат значения»).
Без ключа — сухой прогон, запись — --write.
"""
import json, sys, os
BASE = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'data', 'deals_promoted.json')
VALUE = '15 млрд ₽'


def main():
    base = json.load(open(BASE, encoding='utf-8'))          # перечитываем прямо перед записью
    deal = next(d for d in base['deals'] if d['id'] == 'ga7cabf20')
    assert not deal.get('sum'), deal.get('sum')
    gone = deal.setdefault('retracted', {}).setdefault('sum', [])
    if VALUE in gone:
        print('ga7cabf20 retracted.sum: уже записано')
    else:
        gone.append(VALUE)
        print('ga7cabf20 retracted.sum: +', VALUE)
    if '--write' in sys.argv:
        with open(BASE, 'w', encoding='utf-8') as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон.')


if __name__ == '__main__':
    main()
