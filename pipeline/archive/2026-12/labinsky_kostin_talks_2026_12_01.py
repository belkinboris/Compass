# -*- coding: utf-8 -*-
"""«Просторы» / «Лабинский» (g97679d43): заявление Костина 1 декабря 2026.

Приток 1 декабря 2026, 19:20: сырье d85486255 (ПРАЙМ, «Костин рассказал о переговорах по
продаже сельскохозяйственных активов ВТБ») — не новая сделка, а продолжение этой карточки.
К law.struct дописано одно предложение (review.py дописывать к прозе не умеет), статья
добавлена в источники.

    python3 pipeline/archive/2026-12/labinsky_kostin_talks_2026_12_01.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')

URL = 'https://1prime.ru/20261201/kostin-875712012.html'
TAIL = 'По неофициальным данным, сделка состоялась в середине сентября; банк этого не подтвердил.'
ADD = (' 1 декабря 2026 года глава ВТБ Андрей Костин сказал, что переговоры о продаже '
       'сельскохозяйственных активов почти завершены, а зампред правления Виталий Сергейчук '
       'пообещал объявить о результате до конца года.')
QUOTE = ('"Мы ведем переговоры со всеми, по всем активам. Вот по сельскохозяйству мы продвинулись, '
         'по-моему, почти окончательно уже", - сказал Костин. "Действительно, мы продвинулись '
         'достаточно далеко и до конца года объявим", - добавил зампред правления ВТБ Виталий Сергейчук.')


def main(write):
    data = json.load(open(DATA, encoding='utf-8'))      # перечитано прямо перед записью
    d = next(x for x in data['deals'] if x['id'] == 'g97679d43')
    if any(s[1] == URL for s in d['src']):
        print('УЖЕ ПРИМЕНЕНО')
        return 0
    assert d['law']['struct'].endswith(TAIL), d['law']['struct'][-120:]
    assert d['status'] == 'Подписана', d['status']
    d['law']['struct'] += ADD
    d['src'].append(['ПРАЙМ', URL])
    d.setdefault('fact_log', []).append({
        'field': 'law.struct', 'new': ADD.strip(), 'quote': QUOTE, 'url': URL,
        'by': 'intake_oneoff_labinsky_2026_12_01', 'date': '2026-12-01'})
    print('g97679d43: law.struct += заявление Костина 1 декабря; src += ПРАЙМ')
    if write:
        json.dump(data, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('Записано.')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
