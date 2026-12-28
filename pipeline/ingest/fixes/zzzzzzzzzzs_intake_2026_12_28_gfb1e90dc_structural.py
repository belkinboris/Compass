# -*- coding: utf-8 -*-
"""Приток 28 декабря 2026, gfb1e90dc (Parus Asset Management / склад в Красноярске): структурные поля.
Продавец полем не записан: его назвали не стороны, а два консультанта (второе чтение).
Запуск: python3 pipeline/ingest/review.py --write
"""
FIXES = [{'field': 'date_basis',
  'id': 'gfb1e90dc',
  'new': 'publication',
  'old': None,
  'quote': 'Управляющая компания Parus Asset Management закрыла сделку по покупке строящегося в Красноярске складского '
           'комплекса класса А площадью около 200 000 кв. м.',
  'url': 'https://www.vedomosti.ru/realty/articles/2026/12/28/1424338-parus-asset-management-priobrela',
  'why': 'день закрытия не назван; дата карточки — день сообщения'},
 {'field': 'title',
  'id': 'gfb1e90dc',
  'new': 'Parus Asset Management купила строящийся складской комплекс в Красноярске',
  'old': 'Parus Asset Management приобрела крупный склад в Красноярске',
  'quote': 'Управляющая компания Parus Asset Management закрыла сделку по покупке строящегося в Красноярске складского '
           'комплекса класса А площадью около 200 000 кв. м. … Речь идет о логопарке компании «Мегастрой», уточнили '
           'два работавших с ней консультанта.',
  'url': 'https://www.vedomosti.ru/realty/articles/2026/12/28/1424338-parus-asset-management-priobrela',
  'why': 'стандарт заголовка: X купил Y у Z'}]
