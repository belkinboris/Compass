# -*- coding: utf-8 -*-
"""Приток 29 декабря 2026, c51d0bb64 (ВТБ / WB Банк): источник карточки-дубля g386baa06 (RB.RU)
перенесен в карточку сделки; новых фактов в нем нет (пересказ слов Дмитрия Пьянова РБК).
Запуск: python3 pipeline/ingest/review.py --write
"""
U = 'https://rb.ru/news/vtb-zavershil-sdelku-po-pokupke-doli-v-finteh-aktivah-wildberries-bank-vlozhil-pochti-375-mlrd/'
FIXES = [{'id': 'c51d0bb64', 'field': 'src', 'old': None, 'new': ['RB.RU', U],
          'quote': 'На покупку банк направил практически все средства, привлечённые в ходе допэмиссии, — почти 375 млрд руб. Ключевым приобретённым активом стала доля в WB Банке — её размер не раскрывается.',
          'url': U, 'why': 'еще одно издание о той же сделке; источник дубля g386baa06'}]
