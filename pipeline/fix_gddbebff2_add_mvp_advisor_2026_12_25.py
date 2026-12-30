# -*- coding: utf-8 -*-
"""«Меллинг, Войтишкин и Партнеры» — юридический консультант продавца в
карточке `gddbebff2` (Akzo Nobel продала свои активы в России).

ОТКУДА ФАКТ. Владелец переслал в тему «Клод» пост фирмы (25.12.2026,
message_id 5326); пост прочитан по адресу в SRC: «выступила консультантом
AkzoNobel ... в сделке по продаже трех российских производственных компаний –
ООО «Акзо Нобель Лакокраска», ЗАО «Акзо Нобель Декор» и ООО «Акзо Нобель
Коутингс» – российскому инвестору». Клиент назван дословно, три общества те же,
что в карточке. Покупатель и в посте не назван («российскому инвестору») —
поле покупателя не трогаем.

Не через review.py: `law.adv` — элемент списка (docs/card_editing_scripts.md),
цитата пишется в `fact_log`. Образец — fix_gcd8fe39c_add_denuo_advisor_2026_12_21.py.
Без ключа — сухой прогон, запись по --write.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gddbebff2'
URL = 'https://t.me/mvplegal/893'
SRC = ['«Меллинг, Войтишкин и Партнеры»', URL]
QUOTE = ('«Меллинг, Войтишкин и Партнеры» выступила консультантом AkzoNobel, мирового лидера '
         'в производстве лакокрасочных материалов и покрытий, в сделке по продаже трех '
         'российских производственных компаний … российскому инвестору. … Мы выступили '
         'консультантом по российскому праву на всех этапах сделки.')
ROW = ['Юридический консультант продавца (Akzo Nobel)', '«Меллинг, Войтишкин и Партнеры»',
       'Консультант по российскому праву на всех этапах сделки. Сделку вел партнер Сергей '
       'Крохалев; в команде управляющий партнер Сергей Войтишкин, партнер Маргарита Дивина, '
       'старший юрист Федор Муходанов, юристы Анастасия Матунова и Екатерина Выпирайло. '
       'Источник: t.me/mvplegal/893']


def main(write):
    data = json.load(open(PATH, encoding='utf-8'))   # читаем прямо перед записью
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert adv == [], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Akzo Nobel' in deal['title'], deal['title']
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
                        'fix_gddbebff2_add_mvp_advisor_2026_12_25')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
