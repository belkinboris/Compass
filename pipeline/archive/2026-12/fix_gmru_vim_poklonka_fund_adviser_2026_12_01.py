# -*- coding: utf-8 -*-
"""gmru-vim-poklonka («Поклонка плейс»): покупатель — фонд, а не управляющая компания;
NF Group — консультант сделки.

ЧТО СЛОМАНО. Карточка заведена в июле по переговорам: покупателем стоял профиль УК
«ВИМ Сбережения» (g50c327a7). 1 декабря 2026 сделка закрыта, и источники называют
покупателем фонд — ЗПИКФ «ВИМ Недвижимость» под управлением этой УК; у остальных покупок
фонда («Фрейм», «Дельта Плаза», башня «Империя», «Кувекино») покупатель — профиль фонда
g59f4de1d. `law.adv` пуст, а NF Group названа консультантом сделки.

ОТКУДА ФАКТ. «Ведомости», 1 декабря 2026 (адрес — в URL), цитаты — в QUOTE_*.
Чью сторону вела NF Group, источники не говорят — роль «Консультант сделки».

Не через review.py: смена профиля стороны и элемент списка `law.adv`
(docs/card_editing_scripts.md); цитаты пишутся в `fact_log`.

Запуск:
    python3 pipeline/fix_gmru_vim_poklonka_fund_adviser_2026_12_01.py            # сухой прогон
    python3 pipeline/fix_gmru_vim_poklonka_fund_adviser_2026_12_01.py --write    # запись
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PATH = os.path.join(HERE, '..', 'static', 'data', 'deals_promoted.json')

DEAL_ID = 'gmru-vim-poklonka'
OLD_BUYER, NEW_BUYER = 'g50c327a7', 'g59f4de1d'
URL = 'https://www.vedomosti.ru/realty/articles/2026/12/01/1416881-kompaniya-vim-sberezheniya'
QUOTE_BUYER = ('Закрытый паевой инвестиционный комбинированный фонд «Вим недвижимость» под управлением '
               'компании «Вим сбережения» приобрел деловой квартал «Поклонка плейс»')
QUOTE_ADV = 'Эту информацию подтвердили в NF Group, которая выступала консультантом данной сделки.'
ROW = ['Консультант сделки', 'NF Group',
       'Названа консультантом сделки; чью сторону вела, источники не говорят. Источник: ' + URL]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if deal.get('buyer') == NEW_BUYER and ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert deal.get('buyer') == OLD_BUYER, 'покупатель изменился: %r' % deal.get('buyer')
    assert adv == [], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Поклонка' in deal['title'], deal['title']
    assert 'ВИМ Недвижимость' in data['companies'][NEW_BUYER]['name']
    assert any(len(s) > 1 and s[1] == URL for s in deal['src']), 'источника нет в src — сначала review.py'
    print('%s — %s' % (DEAL_ID, deal['title']))
    print('buyer %s (%s) -> %s (%s)' % (OLD_BUYER, data['companies'][OLD_BUYER]['name'],
                                        NEW_BUYER, data['companies'][NEW_BUYER]['name']))
    print('law.adv [] -> %r' % ROW)
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    deal['buyer'] = NEW_BUYER
    adv.append(ROW)
    fact_edit_guard.log(deal, 'buyer', NEW_BUYER, QUOTE_BUYER, URL,
                        'fix_gmru_vim_poklonka_fund_adviser_2026_12_01')
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE_ADV, URL,
                        'fix_gmru_vim_poklonka_fund_adviser_2026_12_01')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')  # файл в git кончается переводом строки
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
