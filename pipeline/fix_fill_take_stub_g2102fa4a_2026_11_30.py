# -*- coding: utf-8 -*-
"""Карточка g2102fa4a — заглушка из решения владельца «это сделка — в работу»
(сырье d07972525, Абирег, 30 ноября 2026: Александр Кремнев уступил 50% ООО
«Лебедяньмолоко» Игорю Кремневу). Скрипт ставит структурные поля; проза —
через write_card.py / review.py. Образец — fix_fill_three_take_stub_cards_2026_11_23.py
(соседняя сделка той же семьи, ga187c62e, «Молочная столица»).

Дата — день записи ЕГРЮЛ о новых участниках (27.11.2026, история участников
Датаньютона по ОГРН 1024800671928): Кремнев А. Н. 100% (10 000 руб.) -> 50%
(5 000 руб.), новый участник Кремнев И. А. 50% (5 000 руб.); капитал не вырос —
это переход доли, не вклад. Цена и основание перехода не названы нигде.

Запуск: python3 pipeline/fix_fill_take_stub_g2102fa4a_2026_11_30.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'ingest'))
PENDING = os.path.join(ROOT, '..', 'static', 'data', 'pending.json')

ID = 'g2102fa4a'
ABIREG = ('https://abireg.ru/newsitem/119700-lipetskoe-lebedyanmoloko-razdelilo-biznes-'
          'popolam-mezhdu-kremnevymi/')
NEWSLIPETSK = 'https://newslipetsk.ru/fn_2005989.html'
REGISTRY = ('https://datanewton.ru/api/v2/history?ogrn=1024800671928&startDate=2000-01-01'
            '&attributes=OWNERS')
OLD_TITLE = 'Липецкое «Лебедяньмолоко» разделило бизнес пополам между Кремневыми'


def build(card):
    assert card['title'] == OLD_TITLE and card['status'] == 'Обсуждается', 'карточка уже не заглушка'
    assert not card.get('seller') and not card.get('buyer_name')
    card.update({
        'title': 'Александр Кремнев передал сыну 50% «Лебедяньмолока»',
        'date': '2026-11-27',
        'date_basis': 'registry',
        'ind': 'Пищепром и напитки',
        'type': 'M&A',
        'status': 'Закрыта',
        'src': [['Абирег', ABIREG], ['Новости Липецка', NEWSLIPETSK]],
        'buyer_name': 'Игорь Кремнев',
        'seller': 'Александр Кремнев',
        'seller_src': 'text',
        'asset': 'Лебедяньмолоко',
        'party_evidence': {
            'buyer': [{'value': 'Игорь Кремнев', 'field': 'buyer_name',
                       'method': 'manual_source_review', 'url': ABIREG}],
            'seller': [{'value': 'Александр Кремнев', 'field': 'seller',
                        'method': 'manual_source_review', 'url': ABIREG}],
            'target': [{'value': 'Лебедяньмолоко', 'field': 'asset',
                        'method': 'registry_owners', 'url': REGISTRY}],
        },
    })
    card['eco']['share'] = '50% доли в ООО «Лебедяньмолоко»'
    return card


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    cards = [c for c in pending['cards'] if c['id'] == ID]
    assert len(cards) == 1, 'заглушки нет в очереди'
    card = build(cards[0])
    import tag_themes
    print(card['title'], '|', card['date'], '| темы:', tag_themes.add_themes(card))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
