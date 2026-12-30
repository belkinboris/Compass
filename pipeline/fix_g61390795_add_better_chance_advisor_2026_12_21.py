# -*- coding: utf-8 -*-
"""Better Chance — юридический консультант покупателя в карточке `g61390795`
(«Просвещение» покупает 71,6% объединенной компании IThub и Ultimate Education).

ОТКУДА ФАКТ. Пост фирмы в канале LawFirms от 21.12.2026 (адрес — в SRC),
пришел сырьем притока (draft d52717366): «Команда Better Chance сообщает, что
она обеспечила полное юридическое сопровождение сделки ГК «Просвещение» по
приобретению группы IThub…». Клиент назван дословно. Структура и доли
(71,6% / 14,9% / 10,1%) совпадают с карточкой — источник о той же сделке,
других новых фактов в посте нет.

Не через review.py: `law.adv` — элемент списка (docs/card_editing_scripts.md),
цитата пишется в `fact_log`. Образец — archive/2026-11/fix_g9b4c2e71_add_kkmp_advisor_2026_11_26.py.
Без ключа — сухой прогон, запись по --write.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'g61390795'
URL = 'https://t.me/LawFirms/11818'
SRC = ['LawFirms', URL]
QUOTE = ('Команда Better Chance сообщает, что она обеспечила полное юридическое сопровождение '
         'сделки ГК «Просвещение» по приобретению группы IThub')
ROW = ['Юридический консультант покупателя (ГК «Просвещение»)', 'Better Chance',
       'Полное юридическое сопровождение покупки группы IThub, объединенной с Ultimate Education. '
       'Команда: партнер практики корпоративного права и M&A Артем Тамаев, советник Андрей Шевчук, '
       'старший юрист Ани Тангян, юрист Олеся Шлапак, помощник юриста Георгий Усольцев. '
       'Источник: ' + URL]


def main(write):
    data = json.load(open(PATH, encoding='utf-8'))   # читаем прямо перед записью
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert adv == [], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Просвещение' in deal['title'] and 'IThub' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal['src'])
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('law.adv [] -> %r' % ROW)
    print('src: %s' % ('добавляем ' + repr(SRC) if src_new else 'уже есть'))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    adv.append(ROW)
    if src_new:
        deal['src'].append(SRC)
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE, URL,
                        'fix_g61390795_add_better_chance_advisor_2026_12_21')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
