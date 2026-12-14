# -*- coding: utf-8 -*-
"""Приемка 14 декабря 2026: карточка g01ddb9cd (аутлет Zsar Outlet Village).

Основание даты: 14 декабря 2026 года — день заключения договора, названный в
статье словами, а не день публикации.

Запуск: python3 pipeline/ingest/review.py --write
"""
CARDS = ['g01ddb9cd']

FIXES = [
    {'id': 'g01ddb9cd', 'field': 'date_basis', 'old': None, 'new': 'signing', 'quote': 'Договор был заключён в понедельник, 14 декабря.', 'url': 'https://www.dp.ru/a/2026/12/14/peterburgskij-investor-pokupaet', 'why': 'день подписания договора назван в статье'},
]
