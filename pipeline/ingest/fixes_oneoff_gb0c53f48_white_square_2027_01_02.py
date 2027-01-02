# -*- coding: utf-8 -*-
"""White Square — юридический консультант АФК «Система» в карточке
`gb0c53f48` (Альфа-Банк довел долю в «Медси» до 7,06%).

ОТКУДА ФАКТ. Приток 2 января 2027: сообщение фирмы в каналах
@whitesquarenews (1753) и @LawFirms (11865); фильтр счел его не сделкой,
в сырье оно не попало. Событие то же (декабрьская покупка, 4,85% -> 7,06%),
новое одно — консультант АФК «Система». Кем «Система» была в сделке,
сообщение не говорит («в рамках сделки»), продавцом ее не называет —
в роль продавца не выводится, `seller` остается пустым.

Не через review.py: `law.adv` — элемент списка (docs/card_editing_scripts.md),
цитата пишется в `fact_log` (`fact_edit_guard.log`).

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
PATH = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gb0c53f48'
URL = 'https://t.me/LawFirms/11865'
SRC = ['Телеграм-канал @LawFirms', URL]
QUOTE = ('White Square выступила юридическим консультантом АФК «Система» в рамках сделки, '
         'в результате которой Альфа-Банк увеличил свою долю в капитале группы компаний «Медси»')
ROW = ['Юридический консультант АФК «Система»', 'White Square',
       'Сопровождение АФК «Система» в сделке, после которой доля Альфа-Банка в «Медси» выросла '
       'с 4,85% до 7,06% (по сообщению фирмы). Источник: ' + URL]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert adv == [], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Медси' in deal['title'] and '7,06' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in (deal.get('discovery_src') or []))
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('law.adv += %r' % ROW)
    print('discovery_src: %s' % ('добавляем ' + repr(SRC) if src_new else 'уже есть'))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    adv.append(ROW)
    if src_new:
        deal['discovery_src'] = (deal.get('discovery_src') or []) + [SRC]  # @LawFirms — агрегатор: не в видимые источники (test_data)
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE, URL,
                        'fixes_oneoff_gb0c53f48_white_square_2027_01_02')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
