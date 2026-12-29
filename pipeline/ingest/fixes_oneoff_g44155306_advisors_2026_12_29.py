# -*- coding: utf-8 -*-
"""Юридические консультанты сторон в карточке `g44155306`
(«Т-Технологии» купили 58% Selectel): ALUMNI Partners — покупателя,
White Square — продавцов (акционеров Selectel).

ОТКУДА ФАКТ. Приток 29 декабря 2026, 14:20 МСК: сообщения фирм в своих
каналах, ворота отложили оба черновика как возможные дубли карточки
(`resolve_duplicates.py`). Событие то же (закрытая покупка 58%), новое —
консультанты сторон, роль каждой названа дословно.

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

DEAL_ID = 'g44155306'
ITEMS = [
    {'url': 'https://t.me/alumnipartnerslawfirm/2950',
     'src': ['ALUMNI Partners (Telegram)', 'https://t.me/alumnipartnerslawfirm/2950'],
     'quote': 'ALUMNI Partners консультировала МКПАО «Т-Технологии» (MOEX: Т) в сделке по '
              'приобретению 58% акций АО «Селектел» (бренд Selectel)',
     'row': ['Юридический консультант покупателя («Т-Технологии»)', 'ALUMNI Partners',
             'Юридическая проверка группы и ее активов, подготовка и согласование документов сделки, '
             'получение согласия ФАС, поддержка на переговорах и при подписании. Команду возглавил '
             'партнер Антон Панченков при поддержке партнера Юрия Чернобривцева (по сообщению фирмы). '
             'Источник: https://t.me/alumnipartnerslawfirm/2950']},
    {'url': 'https://t.me/whitesquarenews/1743',
     'src': ['White Square (Telegram)', 'https://t.me/whitesquarenews/1743'],
     'quote': 'White Square выступила юридическим консультантом акционеров одного из крупнейших '
              'провайдеров облачных сервисов и услуг дата-центров Selectel',
     'row': ['Юридический консультант продавцов (акционеры Selectel)', 'White Square',
             'Сопровождение акционеров Selectel при продаже «Т-Технологиям» более 58% акций '
             'АО «Селектел» (по сообщению фирмы). Источник: https://t.me/whitesquarenews/1743']},
]


def main(write):
    # Файл читается прямо перед записью: чужой пуш не затираем (docs/card_editing.md).
    data = json.load(open(PATH, encoding='utf-8'))
    old = copy.deepcopy(data)
    deal = next(d for d in data['deals'] if d['id'] == DEAL_ID)
    assert 'Selectel' in deal['title'], deal['title']
    adv = deal.setdefault('law', {}).setdefault('adv', [])
    todo = [it for it in ITEMS if it['row'] not in adv]
    if not todo:
        print('%s: уже применено' % DEAL_ID)
        return 0
    assert [r[1] for r in adv if isinstance(r, list)] == [it['row'][1] for it in ITEMS if it['row'] in adv], \
        'law.adv изменился, перепроверьте: %r' % adv
    print('%s — %s' % (DEAL_ID, deal['title']))
    for it in todo:
        print('law.adv += %r' % it['row'])
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    import fact_edit_guard
    import mass_edit_guard
    for it in todo:
        adv.append(it['row'])
        if not any(len(s) > 1 and s[1] == it['url'] for s in deal.setdefault('src', [])):
            deal['src'].append(it['src'])
        fact_edit_guard.log(deal, 'law.adv', deal['law']['adv'], it['quote'], it['url'],
                            'fixes_oneoff_g44155306_advisors_2026_12_29')
    mass_edit_guard.check(old, data)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('ЗАПИСАНО:', PATH)
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
