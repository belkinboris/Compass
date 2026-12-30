# -*- coding: utf-8 -*-
"""Denuo — юридический консультант покупателя в карточке `gcd8fe39c`
(Aspace купил сеть коворкингов Multispace).

ОТКУДА ФАКТ. Владелец переслал в тему «Клод» пост Denuo (21.12.2026,
message_id 5143); пресс-релиз фирмы прочитан по адресу в SRC: «Denuo выступила
юридическим консультантом оператора сервисных офисов ASPACE по сделке
приобретения сети гибких офисов Multispace». Клиент назван дословно. Четыре
площадки, 18,2 тыс. м², три в Москве и одна в Петербурге — совпадает с
карточкой, источник о той же сделке; других новых фактов в релизе нет.

Не через review.py: `law.adv` — элемент списка (docs/card_editing_scripts.md),
цитата пишется в `fact_log`. Образец — fix_g61390795_add_better_chance_advisor_2026_12_21.py.
Без ключа — сухой прогон, запись по --write.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gcd8fe39c'
URL = 'https://denuo.legal/ru/insights/releases/261221/'
SRC = ['Denuo', URL]
QUOTE = ('Denuo выступила юридическим консультантом оператора сервисных офисов ASPACE '
         'по сделке приобретения сети гибких офисов Multispace')
ROW = ['Юридический консультант покупателя (Aspace)', 'Denuo',
       'Подготовка и согласование документов по сделке, сопровождение ее закрытия. '
       'Команда: партнер корпоративной практики Игорь Антонян, советник Мария Шевченко, '
       'старший юрист Дмитрий Острей. Источник: ' + URL]


def main(write):
    data = json.load(open(PATH, encoding='utf-8'))   # читаем прямо перед записью
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert adv == [], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Aspace' in deal['title'] and 'Multispace' in deal['title'], deal['title']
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
                        'fix_gcd8fe39c_add_denuo_advisor_2026_12_21')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
