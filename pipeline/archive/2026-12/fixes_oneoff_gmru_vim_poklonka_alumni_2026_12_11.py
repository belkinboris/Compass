# -*- coding: utf-8 -*-
"""ALUMNI Partners — юридический консультант покупателя в карточке
`gmru-vim-poklonka` (ЗПИФ «ВИМ Недвижимость» купил «Поклонку плейс»).

ОТКУДА ФАКТ. Приток 11 декабря 2026: сообщение фирмы в ее Telegram-канале
(10 декабря 2026) пришло черновиком и отложено воротами как возможный дубль.
Событие то же (закрытая покупка квартала), новое одно — консультант
покупателя и состав команды. Клиент назван дословно, роль не выводится.

ЧЕГО НЕ ДЕЛАЕМ. Сумму не трогаем: «от 20 до 41,9 млрд рублей» у фирмы —
пересказ оценок из СМИ, они в карточке уже есть. Не через review.py:
`law.adv` — элемент списка (docs/card_editing_scripts.md), цитата пишется в
`fact_log` (`fact_edit_guard.log`).

Запуск: без ключа — сухой прогон, запись — `--write`.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
PATH = os.path.join(HERE, '..', '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gmru-vim-poklonka'
URL = 'https://t.me/alumnipartnerslawfirm/2923'
SRC = ['ALUMNI Partners (Telegram)', URL]
QUOTE = ('ALUMNI Partners выступила юридическим консультантом ЗПИКФ «ВИМ Недвижимость» под '
         'управлением УК «ВИМ Сбережения» в сделке по приобретению делового квартала '
         '«Поклонка Плейс»')
ROW = ['Юридический консультант покупателя (ЗПИФ «ВИМ Недвижимость»)', 'ALUMNI Partners',
       'Готовила и согласовывала документы сделки, участвовала в переговорах с командой '
       'продавца. Команда: партнер Рустам Алиев и советник Дмитрий Ильин (по сообщению '
       'фирмы). Источник: ' + URL]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert [r[1] for r in adv] == ['NF Group'], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Поклонка' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal['src'])
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('law.adv += %r' % ROW)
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
                        'fixes_oneoff_gmru_vim_poklonka_alumni_2026_12_11')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
