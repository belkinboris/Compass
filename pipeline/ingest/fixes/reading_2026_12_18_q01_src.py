# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 18 декабря 2026 (рутина «качество», партия q01, уровень week), новые источники.

Карточки: ga2768fca, gfbd30e67, g7cc7660e, g348802f3, gb8e42aa0, g758cbc3f.

Новые источники:
  g7cc7660e — Market Power 10 декабря: аналитика о покупке «МелТЭКа» (влияние на прибыль ЮГК около
              1 млрд ₽ в год, полный эффект — в 2027 году).
  gb8e42aa0 — Право.ру 16 декабря: АЛРУД консультировал всех продавцов «Останкино», состав команды.
  g758cbc3f — El CEO 27 октября: Carso готовит «агрессивный» план инвестиций в Ichalkil и Pokoch на 2027 год.
Без новых источников: ga2768fca, gfbd30e67, g348802f3.

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g7cc7660e', 'gb8e42aa0', 'g758cbc3f']

MP = 'https://marketpower.pro/publications/ugol-v-zolotoi-oprave-chto-poluchit-iugk-ot-pokupki-melteka'
PRAVO = 'https://pravo.ru/company_news/267226/'
ELCEO = 'https://elceo.com/negocios/carso-inversiones-petroleo-2027/'

FIXES = [
 {'id': 'g7cc7660e', 'field': 'src', 'old': None,
  'new': ['Market Power', MP],
  'quote': 'При сохранении текущей конъюнктуры МелТЭК может увеличивать чистый убыток или сокращать чистую '
           'прибыль ЮГК примерно на ₽1 млрд в год.',
  'url': MP,
  'why': 'недельная дельта 18 декабря 2026 (партия q01): оценка аналитиков Market Power, как «МелТЭК» '
         'повлияет на прибыль ЮГК'},
 {'id': 'gb8e42aa0', 'field': 'src', 'old': None,
  'new': ['Право.ру', PRAVO],
  'quote': 'Команда АЛРУД выступила юридическим консультантом всех продавцов в одной из наиболее значимых '
           'M&A-сделок на российском продовольственном рынке за последние годы.',
  'url': PRAVO,
  'why': 'недельная дельта 18 декабря 2026 (партия q01): сообщение АЛРУД о сделке — консультант всех '
         'продавцов, руководитель проекта'},
 {'id': 'g758cbc3f', 'field': 'src', 'old': None,
  'new': ['El CEO', ELCEO],
  'quote': 'Aunque no detalló montos, el directivo explicó que las inversiones en ambos campos se enfocarán en '
           'la rehabilitación y perforación de pozos , así como en la posible adquisición de una o dos '
           'plataformas marinas.',
  'url': ELCEO,
  'why': 'недельная дельта 18 декабря 2026 (партия q01): планы Carso по Ichalkil и Pokoch после покупки'},
]
