# -*- coding: utf-8 -*-
"""Карточка g2193455a — черновик притока по заметке ПРАЙМ от 3 декабря 2026
(«РЖД продали 25% ПНК по преимущественному праву акционеру»), просьба партнера
в теме «Клод» (сообщение 4472). Скрипт ставит структурные поля; проза — через
write_card.py. Образец — fix_fill_take_stub_g1c67696d_2026_12_01.py.

Источники: ПРАЙМ и «Коммерсантъ» 3.12.2026 (слова РЖД: акционер воспользовался
преимущественным правом 20 ноября, сделка закрыта 26 ноября — акции оплачены и
перешли владельцу; сумма не названа; аукцион 4 декабря со стартом 1,9 млрд руб.
отменен), Market Power 22.09.2026 (совет директоров РЖД 21 сентября, финансы
ПНК за 2025 год, история продажи 75% минус 2 акции в 2014 году).
Покупатель — ООО «ПНК-Урал» (ИНН 7417018878; по ЕГРЮЛ с 2014 года участник —
Артем Чайка, с 18.06.2024 сведения об участниках в реестре не показаны).
Предмет — профиль gbcf3f414 (АО «ПНК», ИНН 7708670326).

Запуск: python3 pipeline/fix_fill_stub_g2193455a_2026_12_04.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'ingest'))
PENDING = os.path.join(ROOT, '..', 'static', 'data', 'pending.json')

ID = 'g2193455a'
PRIME = 'https://1prime.ru/20261203/rzhd-875754845.html'
KOMM = 'https://www.kommersant.ru/doc/9148646'
MP = 'https://marketpower.pro/publications/rzhd-vernulis-k-planam-po-prodazhe-svoei-doli-v-pervoi-nerudnoi-kompanii'
OLD_TITLE = 'РЖД продали 25% ПНК по преимущественному праву акционеру'


def build(card):
    assert card['title'] == OLD_TITLE and card['date'] == '2026-12-03', 'карточка уже не черновик'
    assert card.get('seller') == 'РЖД' and not card.get('buyer_name')
    card.update({
        'title': '«ПНК-Урал» купила у РЖД 25% «Первой нерудной компании»',
        'date': '2026-11-26',
        'ind': 'ГМК и добыча',
        'type': 'M&A',
        'status': 'Закрыта',
        'src': [['ПРАЙМ', PRIME], ['Коммерсантъ', KOMM], ['Market Power', MP]],
        'buyer_name': 'ООО «ПНК-Урал»',
        'seller': 'РЖД',
        'seller_src': 'text',
        'asset': 'Первая нерудная компания',
        'events': [{'kind': 'closed', 'date': '2026-11-26', 'title': 'Сделка завершена',
                    'note': 'По словам РЖД, 26 ноября акции оплачены и перешли к ООО «ПНК-Урал».',
                    'source': ['ПРАЙМ', PRIME]}],
        'party_evidence': {
            'buyer': [{'value': 'ООО «ПНК-Урал»', 'field': 'buyer_name',
                       'method': 'manual_source_review', 'url': PRIME}],
            'seller': [{'value': 'РЖД', 'field': 'seller',
                        'method': 'manual_source_review', 'url': PRIME}],
            'target': [{'value': 'Первая нерудная компания', 'field': 'asset',
                        'method': 'manual_source_review', 'url': PRIME}],
        },
    })
    return card


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    cards = [c for c in pending['cards'] if c['id'] == ID]
    assert len(cards) == 1, 'черновика нет в очереди'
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
