# -*- coding: utf-8 -*-
"""Карточка g18098a5d — заглушка из решения владельца «это сделка — в работу»
(сырье d58198120, АБН, 30 ноября 2026: совет директоров ЮГК определяет позицию
по сделке ООО «Соврудник» — покупке долей в уставных капиталах хозяйственных
обществ дороже 10% балансовой стоимости активов ЮГК). Скрипт ставит структурные
поля; проза — через write_card.py. Образец — fix_fill_take_stub_g2102fa4a_2026_11_30.py.

Первоисточник — сообщение ЮГК о повестке совета директоров (e-disclosure,
перепечатка Smart-lab): какие общества, какие доли, у кого и за сколько — не
названо нигде (искали: раскрытие ЮГК за ноябрь 2026, АБН, Интерфакс, Прайм, ТАСС,
Финмаркет, ugold.ru, семь веб-запросов). Образец карточки без названного
предмета — c4fcc6d29 («МГКЛ» собирается купить банк).

Запуск: python3 pipeline/fix_fill_take_stub_g18098a5d_2026_11_30.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'ingest'))
PENDING = os.path.join(ROOT, '..', 'static', 'data', 'pending.json')

ID = 'g18098a5d'
ABN = ('https://abn.agency/2026/11/30/yuzhuralzoloto-rassmotrit-pokupku-dolej-v-drugih-'
       'kompaniyah-cherez-sovrudnik/')
SMARTLAB = 'https://smart-lab.ru/blog/1381333.php'
OLD_TITLE = '«Южуралзолото» рассмотрит покупку долей в других компаниях через «Соврудник»'


def build(card):
    assert card['title'] == OLD_TITLE and card['ind'] == 'Не определена', 'карточка уже не заглушка'
    assert not card.get('seller') and not card.get('buyer_name') and not card.get('buyer')
    card.update({
        'title': 'ЮГК собирается купить доли в нескольких компаниях через «Соврудник»',
        'date': '2026-11-30',
        'date_basis': 'announcement',
        'ind': 'ГМК и добыча',
        'type': 'M&A',
        'status': 'Обсуждается',
        'src': [['АБН', ABN], ['Smart-Lab (сообщение ЮГК)', SMARTLAB]],
        'buyer_name': 'ООО «Соврудник»',
        'party_evidence': {
            'buyer': [{'value': 'ООО «Соврудник»', 'field': 'buyer_name',
                       'method': 'manual_source_review', 'url': SMARTLAB}],
        },
    })
    card['eco']['share'] = ('Доли в уставных капиталах хозяйственных обществ; какие это общества '
                            'и какого размера доли, ЮГК не раскрывает.')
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
