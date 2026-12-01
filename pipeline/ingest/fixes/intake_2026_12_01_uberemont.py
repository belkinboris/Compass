# -*- coding: utf-8 -*-
"""Приток 1 декабря 2026: «Уберемонт» (gde630f71) — структурные поля по
посту «Русского Венчура», анонсу Forbes и заметке atnow.ru.
Запуск: python3 pipeline/ingest/review.py --write
"""

Q_RUSVEN = ('Платформа “Уберемонт” привлекла 33,6 млн рублей от основателя фонда '
            'FPI Innovation Fund Александра Тимофеева.')
Q_ATNOW = ('Инвестором выступил Александр Тимофеев — основатель и управляющий партнер '
           'FPI Innovation Fund. О сделке первым сообщил Forbes.')
Q_FORBES = ('Платформа «Уберемонт» привлекла 33,6 млн рублей от основателя фонда '
            'FPI Innovation Fund Александра Тимофеева, рассказали Forbes в первой.')

FIXES = [
 {'id': 'gde630f71', 'field': 'buyer_name', 'old': None, 'new': 'Александр Тимофеев',
  'quote': Q_ATNOW, 'url': 'https://atnow.ru/deals/uberemont-fpi',
  'why': 'инвестор назван человеком — основатель FPI Innovation Fund, а не сам фонд'},
 {'id': 'gde630f71', 'field': 'type', 'old': 'M&A', 'new': 'Инвестиция',
  'quote': 'Инвестиционные сделки Елена Коваль 28 ноября в 14:36 «Уберемонт» привлек 33,6 млн рублей от фонда Александра Тимофеева',
  'url': 'https://atnow.ru/deals/uberemont-fpi',
  'why': 'компания привлекла деньги инвестора — это инвестиция, продавца нет'},
 {'id': 'gde630f71', 'field': 'status', 'old': 'Обсуждается', 'new': 'Закрыта',
  'quote': Q_RUSVEN, 'url': 'https://t.me/rusven/7882',
  'why': 'все три источника пишут о привлечении как о состоявшемся: «привлекла»'},
 {'id': 'gde630f71', 'field': 'src', 'old': None,
  'new': ['Atnow.ru', 'https://atnow.ru/deals/uberemont-fpi'],
  'quote': Q_ATNOW, 'url': 'https://atnow.ru/deals/uberemont-fpi',
  'why': 'самый полный пересказ: кто инвестор, выручка с запуска'},
 {'id': 'gde630f71', 'field': 'src', 'old': None,
  'new': ['Телеграм-канал Forbes Russia', 'https://t.me/forbesrussia/103609'],
  'quote': Q_FORBES, 'url': 'https://t.me/forbesrussia/103609',
  'why': 'первым о сделке сообщил Forbes; сама статья отдает капчу, прочитан анонс издания'},
]
