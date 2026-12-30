# -*- coding: utf-8 -*-
"""ALUMNI Partners — юридический консультант покупателя в карточке `gb8e42aa0`
(группа «Черкизово» купила Останкинский мясоперерабатывающий комбинат).

ОТКУДА ФАКТ. Пресс-релиз фирмы в ее канале, 14.12.2026 (адрес — в URL):
«ALUMNI Partners консультировала группу «Черкизово» … в сделке по приобретению
100% акций компании «Останкино»». Пришел притоком как возможный дубль карточки
(resolve_duplicates.py, исход enrich: источник внесен записью FIXES
batch_duplicate_resolve_2026_12_14.py), текст прочитан целиком.

ЧТО ДЕЛАЕМ. Строка в `law.adv` (элемент списка — не через review.py,
docs/card_editing_scripts.md), цитата в `fact_log`; источник в `src`, если его
еще нет.

Запуск:
    python3 pipeline/fix_gb8e42aa0_alumni_buyer_adviser_2026_12_14.py            # сухой прогон
    python3 pipeline/fix_gb8e42aa0_alumni_buyer_adviser_2026_12_14.py --write    # запись
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gb8e42aa0'
URL = 'https://t.me/alumnipartnerslawfirm/2928'
SRC = ['ALUMNI Partners', URL]
QUOTE = ('ALUMNI Partners консультировала группу «Черкизово» (МОЕХ: GCHE) в сделке по приобретению '
         '100% акций компании «Останкино»')
ROWS = [['Юридический консультант покупателя', 'ALUMNI Partners',
         'Юридическая проверка, структурирование и согласование условий сделки, подготовка документов. '
         'Команду вели советник Анастасия Кудряшова и партнер Антон Панченков. '
         'Источник: t.me/alumnipartnerslawfirm/2928']]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if all(r in adv for r in ROWS):
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert len(adv) == 1 and adv[0][1] == 'АЛРУД', 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Черкизово' in deal['title'] and 'Останкинск' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal['src'])
    print('%s — %s' % (DEAL_ID, deal['title']))
    for r in ROWS:
        print('law.adv += %r' % r)
    print('src: %s' % ('добавляем ' + repr(SRC) if src_new else 'уже есть'))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    adv.extend(ROWS)
    if src_new:
        deal['src'].append(SRC)
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE, URL,
                        'fix_gb8e42aa0_alumni_buyer_adviser_2026_12_14')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')  # файл в git кончается переводом строки
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
