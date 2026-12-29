# -*- coding: utf-8 -*-
"""Приток 29 декабря 2026: g05c1fb62 (SPO ВТБ) — кто купил акции, со слов Пьянова.

Карточка приводила неофициальные данные РБК о фондах «Томь» и «Гало» среди покупателей.
29 декабря первый зампред ВТБ сообщил: до 10 инвесторов, вместе 24,9% увеличенного
капитала, а эти два фонда акционерами не стали. Дописывается в eco.context, источник — Интерфакс.

Без ключа — сухой прогон, запись по --write. Повторный запуск ничего не меняет.
"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
DATA = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')
CID = 'g05c1fb62'
BY = 'fixes_oneoff_g05c1fb62_buyers_2026_12_29'
URL = 'https://www.interfax.ru/business/1139599'
Q = ('Пьянов рассказал, что в допэмиссии участвовали до 10 инвесторов. Приобретенные ими доли банк не называет. '
     'Совокупно акционеры получили 24,9% в увеличенном уставном капитале.')
ADD = (' 29 декабря 2026 года Пьянов сообщил, что новые акции купили до 10 инвесторов и вместе они получили '
       '24,9% увеличенного капитала банка. Все они — новые акционеры ВТБ; фонды «Томь» и «Гало», по его '
       'словам, акционерами банка не стали.')


def main():
    import fact_edit_guard, mass_edit_guard
    new = json.load(open(DATA, encoding='utf-8'))   # перечитываем прямо перед записью
    old = copy.deepcopy(new)
    card = next(d for d in new['deals'] if d['id'] == CID)
    n = 0
    if ADD not in card['eco']['context']:
        assert '«Томь» и «Гало»' in card['eco']['context']
        card['eco']['context'] += ADD; n += 1
        fact_edit_guard.log(card, 'eco.context', card['eco']['context'], Q, URL, BY)
    for name, url in (('Интерфакс', URL),
                      ('Ведомости', 'https://www.vedomosti.ru/finance/news/2026/12/29/1424876-dolya-v-vtb'),
                      ('ПРАЙМ', 'https://1prime.ru/20261229/dolja-876463714.html')):
        if not any(s[1] == url for s in card['src']):
            card['src'].append([name, url]); n += 1
    print(CID, 'изменений:', n)
    mass_edit_guard.check(old, new)
    if '--write' in sys.argv and n:
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False, indent=1)
        print('Записано.')
    else:
        print('Сухой прогон или нечего менять.')

if __name__ == '__main__':
    main()
