# -*- coding: utf-8 -*-
"""Приток 9 декабря 2026: структурные поля новой карточки g58971980.

Распоряжение президента № 469-рп от 8 декабря 2026: Soihl Hong Kong Holding
Limited разрешено купить 28 236 обыкновенных акций АО «НИПИгазпереработка»
(4,4% уставного капитала) у Soihl Cyprus Investment Limited. Обе — структуры
Sinopec. Владелец взял новость в работу из консоли (take_log, d73503206).

Запуск: python3 pipeline/ingest/review.py --write
"""
ID = 'g58971980'
_I = 'https://www.interfax.ru/business/1134221'
_N = ('https://neftegaz.ru/news/Acquisitions/944399-v-putin-razreshil-gonkongskoy-strukture-sinopec-kupit-4-4-'
      'nipigaza-u-kiprskoy-kompanii-gruppy/')
_R = 'https://ria.ru/20261208/putin-2137073409.html'
_B = 'https://www.bfm.ru/news/626321'
_K = 'https://www.kommersant.ru/doc/9166515'
_P = 'http://publication.pravo.gov.ru/document/0001202612080020'
Q_DEAL = ('разрешил Soihl Hong Kong Holding Limited совершить сделку по покупке 28236 (4,4% уставного капитала - ИФ) '
          'акций "НИПИгазпереработки" у Soihl Cyprus Investment Limited (дочерняя компания Sinopec)')
Q_P = ('Распоряжение Президента Российской Федерации от 08.12.2026 № 469-рп "О специальном решении о совершении '
       'сделки с акциями акционерного общества "НИПИгазпереработка" Номер опубликования: 0001202612080020 Дата '
       'опубликования: 08.12.2026')
Q_N = ('разрешается совершение Соихл Гонконг Холдинг Лимитед (Soihl Hong Kong Holding Limited) сделки по '
       'приобретению 28 236 обыкновенных акций АО НИПИгазпереработка, принадлежащих Соихл Сайпрус Инвестмент '
       'Лимитед (Soihl Cyprus Investment Limited)')
Q_R = 'Таким образом, от одной структуры другой передана доля в 5%.'
Q_B = 'Разрешение распространяется на покупку 28 236 обыкновенных акций «Нипигаза» у кипрской Soihl Cyprus Investment Limited.'
Q_K = 'Распоряжение опубликовано на портале правовой информации.'
Q_IND = ('НИПИГАЗ – российский инжиниринговый центр, один из главных подрядчиков СИБУРа и др. нефте- и '
         'газоперерабатывающих предприятий России.')
OLD_T = 'Путин разрешил гонконгской «дочке» Sinopec купить акции НИПИгаза у ее кипрской структуры'

FIXES = [
 {'id': ID, 'field': 'src', 'old': None, 'new': ['Официальный интернет-портал правовой информации', _P],
  'quote': Q_P, 'why': 'первоисточник: само распоряжение'},
 {'id': ID, 'field': 'src', 'old': None, 'new': ['Neftegaz.RU', _N], 'quote': Q_N,
  'why': 'пересказывает текст распоряжения и структуру владения сторон'},
 {'id': ID, 'field': 'src', 'old': None, 'new': ['РИА Новости', _R], 'quote': Q_R, 'why': 'уставный капитал и доля'},
 {'id': ID, 'field': 'src', 'old': None, 'new': ['BFM.ru', _B], 'quote': Q_B, 'why': 'акции обыкновенные; чем занимается общество'},
 {'id': ID, 'field': 'src', 'old': None, 'new': ['Коммерсантъ', _K], 'quote': Q_K, 'why': 'основание для разрешения'},
 {'id': ID, 'field': 'asset', 'old': None, 'new': '28 236 обыкновенных акций АО НИПИгазпереработка', 'quote': Q_N, 'url': _N,
  'why': 'предмет — пакет акций общества'},
 {'id': ID, 'field': 'buyer_name', 'old': None, 'new': 'Soihl Hong Kong Holding Limited', 'quote': Q_DEAL, 'url': _I,
  'why': 'покупатель назван в распоряжении'},
 {'id': ID, 'field': 'seller', 'old': None, 'new': 'Soihl Cyprus Investment Limited', 'quote': Q_DEAL, 'url': _I,
  'why': 'продавец назван в распоряжении'},
 {'id': ID, 'field': 'title', 'old': OLD_T,
  'new': 'Гонконгская структура Sinopec покупает 4,4% НИПИГАЗа у кипрской компании той же группы',
  'quote': Q_DEAL, 'url': _I, 'why': 'стандарт «X покупает Y», своя конструкция, а не заголовок источника'},
]
