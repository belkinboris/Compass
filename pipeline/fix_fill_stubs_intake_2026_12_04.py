# -*- coding: utf-8 -*-
"""Приток 4 декабря 2026: структурные поля трех черновиков очереди (образец —
fix_fill_stub_g2193455a_2026_12_04.py). Проза — через write_card.py, заголовки — review.py.

g6a1f3aee — распоряжение Президента от 02.12.2026 № 459-рп: ЛУКОЙЛу и подконтрольным лицам
  разрешено купить у Lukoil International GmbH 133 750 акций (12,5%) АО «КТК-Р» (ИНН 2310040800).
  Сумма не раскрыта, о подписании не сообщалось — статус «Согласование получено».
g27b7743b — АО «Стокманн» продало 100% ООО «Линк Фэшн» (бывшее «Хьюго Босс Рус», ИНН 7705998285,
  профиль hugoboss) ООО «Индекс Групп» (ИНН 7706441440); запись ЕГРЮЛ 29.06.2026. Первоисточник —
  «Известия» (ДП их пересказывает).
g93f4b1e9 — ООО «Просвещение-Союз» (ИНН 7707442567) купило 50,1% ООО ТД «Никея» (ИНН 7707379820)
  у Кирилла Петрова, Дарьи Бреевой и Сергея Комарова; запись ЕГРЮЛ 05.10.2026. Первоисточник —
  «Ведомости» (Sostav их пересказывает).

Запуск: python3 pipeline/fix_fill_stubs_intake_2026_12_04.py [--write]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'ingest'))
PENDING = os.path.join(ROOT, '..', 'static', 'data', 'pending.json')

IFX = 'https://www.interfax.ru/business/1132936'
KOMM = 'https://www.kommersant.ru/doc/9148297'
IZ = 'https://iz.ru/2212909/denis-kuznetcov/stokmann-prodal-byvshie-magaziny-hugo-boss-v-rossii'
DP = 'https://www.dp.ru/a/2026/12/04/stokmann-prodal-rossijskij'
VED = 'https://www.vedomosti.ru/media/articles/2026/12/04/1417913-gk-prosveschenie-zaimetsya-vipuskom'
SOSTAV = ('https://www.sostav.ru/publication/prosveshchenie-priobrelo-kontrolnuyu-dolyu-v-izdatelstve-'
          'dukhovnoj-literatury-89151.html')


def ev(value, field, url):
    return [{'value': value, 'field': field, 'method': 'manual_source_review', 'url': url}]


def lukoil(card):
    assert card['title'].startswith('Путин разрешил') and not card.get('buyer_name'), 'уже не черновик'
    card.update({
        'ind': 'Нефть и газ',
        'src': [['Интерфакс', IFX], ['Коммерсантъ', KOMM],
                ['The Insider', 'https://theins.ru/news/300213'],
                ['БИЗНЕС Online', 'https://www.business-gazeta.ru/news/717268'],
                ['Фонтанка', 'https://www.fontanka.ru/2026/12/02/76806722/']],
        'buyer': 'g5c8c6494',
        'seller': 'Lukoil International GmbH',
        'seller_src': 'text',
        'asset': '12,5% АО «Каспийский Трубопроводный Консорциум-Р»',
        'party_evidence': {'buyer': ev('ЛУКОЙЛ', 'buyer', IFX),
                           'seller': ev('Lukoil International GmbH', 'seller', IFX),
                           'target': ev('12,5% АО «Каспийский Трубопроводный Консорциум-Р»', 'asset', KOMM)},
    })


def stockmann(card):
    assert card['date'] == '2026-12-04' and card['asset'].startswith('российский бизнес Hugo Boss на фоне'), \
        'уже не черновик'
    card.update({
        'date': '2026-06-29',
        'date_basis': 'registry',
        'ind': 'Ритейл',
        'src': [['Известия', IZ], ['Деловой Петербург', DP]],
        'seller': 'Стокманн',
        'seller_id': 'stockmann',
        'buyer_name': 'ООО «Индекс Групп»',
        'target': 'hugoboss',
        'asset': 'ООО «Линк Фэшн» (бывшее «Хьюго Босс Рус»)',
        'events': [{'kind': 'closed', 'date': '2026-06-29', 'title': 'Сделка завершена',
                    'note': 'По ЕГРЮЛ 29 июня 2026 года 100% ООО «Линк Фэшн» перешли от АО «Стокманн» к ООО «Индекс Групп».',
                    'source': ['Известия', IZ]}],
        'party_evidence': {'buyer': ev('ООО «Индекс Групп»', 'buyer_name', IZ),
                           'seller': ev('Стокманн', 'seller', IZ),
                           'target': ev('ООО «Линк Фэшн» (бывшее «Хьюго Босс Рус»)', 'asset', IZ)},
    })


def nikeya(card):
    assert card['date'] == '2026-12-04' and card['asset'] == 'контрольная доля в издательстве «Никея»', \
        'уже не черновик'
    card.update({
        'date': '2026-10-05',
        'date_basis': 'registry',
        'src': [['Ведомости', VED], ['Sostav.ru', SOSTAV]],
        'buyer_name': 'ООО «Просвещение-Союз»',
        'seller': 'Кирилл Петров, Дарья Бреева и Сергей Комаров',
        'seller_src': 'text',
        'asset': '50,1% ООО «Торговый дом Никея»',
        'events': [{'kind': 'closed', 'date': '2026-10-05', 'title': 'Сделка завершена',
                    'note': 'По ЕГРЮЛ 5 октября 2026 года ООО «Просвещение-Союз» стало участником ООО ТД «Никея» с долей 50,1%.',
                    'source': ['Ведомости', VED]}],
        'party_evidence': {'buyer': ev('ООО «Просвещение-Союз»', 'buyer_name', VED),
                           'seller': ev('Кирилл Петров, Дарья Бреева и Сергей Комаров', 'seller', VED),
                           'target': ev('50,1% ООО «Торговый дом Никея»', 'asset', VED)},
    })


BUILD = {'g6a1f3aee': lukoil, 'g27b7743b': stockmann, 'g93f4b1e9': nikeya}


def main(write):
    pending = json.load(open(PENDING, encoding='utf-8'))  # читаем прямо перед записью
    import tag_themes
    for cid, build in BUILD.items():
        cards = [c for c in pending['cards'] if c['id'] == cid]
        assert len(cards) == 1, 'черновика %s нет в очереди' % cid
        build(cards[0])
        print(cid, '|', cards[0]['date'], '| темы:', tag_themes.add_themes(cards[0]))
    if not write:
        print('Сухой прогон. Запись — с ключом --write.')
        return 0
    json.dump(pending, open(PENDING, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('ЗАПИСАНО')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
