# -*- coding: utf-8 -*-
"""Карточка g1c67696d — заглушка из решения владельца «это сделка — в работу»
(сырье d08772440, Интерфакс, 1 декабря 2026: губернатор Свердловской области
сказал, что «Ключевский завод ферросплавов» «взяло под контроль государство»).
Скрипт ставит структурные поля; проза — через write_card.py. Образец —
fix_fill_take_stub_g2102fa4a_2026_11_30.py.

Механизма губернатор не назвал. Поиск нашел саму сделку по материалам
арбитражного дела (Накануне.RU, 26.11.2026; ЕАН, 27.11.2026): договор
купли-продажи 13 февраля 2025, 17 февраля 2025 ВТБ перевел акции в депозитарий
«НК Банк», конечный получатель — «Техноимпульс Инвест», позже АО «ПромИнвест».
Спорный пакет — 50,02%, истцы требуют вернуть его Midural Industrial Group
Limited (до сделки 75,02% завода, уведомление на kzf.ru от 14.08.2024). Связь
покупателя с «Технодинамикой»/«Ростехом» источники дают словом «называют», суд
привлекать «Технодинамику» отказался — в полях сторон ее нет, она в прозе.
Дата — день перевода акций (смена года через review.py не проходит: date_quote).
Цены сделки нет нигде; 3 млрд руб. за 50,02% — оценка из отчета 2023 года.

Запуск: python3 pipeline/fix_fill_take_stub_g1c67696d_2026_12_01.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'ingest'))
PENDING = os.path.join(ROOT, '..', 'static', 'data', 'pending.json')

ID = 'g1c67696d'
IFX = 'https://www.interfax.ru/business/1132662'
NAK = 'https://www.nakanune.ru/articles/125323/'
EAN = ('https://eanews.ru/ekaterinburg/20261127170643/vladeltsy-sverdlovskogo-zavoda-delyat-ego-na-'
       'fone-dolgov-po-zarplate-i-ugrozy-bankrotstva')
KZF = 'https://kzf.ru/upload/iblock/ecc/msvdqo1xj6qnx7ahidggwjm1cef9q7ms.pdf'
OLD_TITLE = '«Ключевский завод ферросплавов» перешел под контроль государства'


def build(card):
    assert card['title'] == OLD_TITLE and card['status'] == 'Обсуждается', 'карточка уже не заглушка'
    assert not card.get('seller') and not card.get('buyer_name')
    card.update({
        'title': 'АО «ПромИнвест» получило 50,02% «Ключевского завода ферросплавов»',
        'date': '2025-02-17',
        'ind': 'ГМК и добыча',
        'type': 'M&A',
        'status': 'Закрыта',
        'src': [['Накануне.RU', NAK], ['Интерфакс', IFX], ['ЕАН', EAN]],
        'buyer_name': 'АО «ПромИнвест»',
        'seller': 'Midural Industrial Group Limited',
        'seller_src': 'text',
        'asset': 'Ключевский завод ферросплавов',
        'party_evidence': {
            'buyer': [{'value': 'АО «ПромИнвест»', 'field': 'buyer_name',
                       'method': 'manual_source_review', 'url': NAK}],
            'seller': [{'value': 'Midural Industrial Group Limited', 'field': 'seller',
                        'method': 'manual_source_review', 'url': NAK},
                       {'value': 'Midural Industrial Group Limited', 'field': 'seller',
                        'method': 'manual_source_review', 'url': KZF}],
            'target': [{'value': 'Ключевский завод ферросплавов', 'field': 'asset',
                        'method': 'manual_source_review', 'url': IFX}],
        },
    })
    card['eco']['share'] = '50,02% акций АО «Ключевский завод ферросплавов»'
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
