# -*- coding: utf-8 -*-
"""«Иванян и партнеры» — юридический консультант продавца в карточке
`gmru-vim-poklonka` (ЗПИФ «ВИМ Недвижимость» купил «Поклонку плейс»).

ОТКУДА ФАКТ. Приток 29 декабря 2026: сообщение бюро в канале @LawFirms
(сырье d08426867, ворота не пропустили: заголовок обрезан). Событие то же
(закрытая покупка квартала), новое одно — консультант продавца и состав
команды. Сторона названа дословно («консультировали продавца»), имя продавца
в сообщении не названо — в роль не выводится.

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

DEAL_ID = 'gmru-vim-poklonka'
URL = 'https://t.me/LawFirms/11848'
SRC = ['Телеграм-канал @LawFirms', URL]
QUOTE = ('«Иванян и партнеры» консультировали продавца в связи с продажей БЦ «Поклонка» '
         '(Poklonka Place), одного из самых престижных бизнес-кварталов в Москве.')
ROW = ['Юридический консультант продавца', 'Иванян и партнеры',
       'Юридическое и налоговое структурирование сделки, подготовка и согласование документов. '
       'Команда: Дмитрий Михайлов, Антон Пустовалов и советник Александр Милосавлевич '
       '(по сообщению бюро). Источник: ' + URL]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    if ROW in adv:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert [r[1] for r in adv] == ['NF Group', 'ALUMNI Partners'], 'law.adv изменился, перепроверьте: %r' % adv
    assert 'Поклонка' in deal['title'], deal['title']
    src_new = not any(len(s) > 1 and s[1] == URL for s in deal.setdefault('discovery_src', []))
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
        deal['discovery_src'].append(SRC)  # @LawFirms — агрегатор: не в видимые источники (test_data)
    fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], QUOTE, URL,
                        'fixes_oneoff_gmru_vim_poklonka_ivanyan_2026_12_29')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
