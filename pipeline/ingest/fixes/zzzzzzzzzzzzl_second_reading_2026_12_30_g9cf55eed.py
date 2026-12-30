# -*- coding: utf-8 -*-
"""Второе чтение 30 декабря 2026, g9cf55eed («Агроном-Сад»): снято поле extra.
Запуск: python3 pipeline/ingest/review.py --write
"""
FIXES = [{'id': 'g9cf55eed', 'field': 'extra', 'old': '«Агроном-Сад» продан после четырех убыточных лет подряд и с отрицательными чистыми активами.', 'new': '—', 'quote': 'Компания меняет собственника после самого тяжелого года в своей отчетности.', 'url': 'https://abireg.ru/newsitem/120627-ubytochnyy-lipetskiy-proizvoditel-yablok-poluchil-novogo-vladeltsa-i-direktora/', 'why': 'второе чтение: поле повторяло показатели компании, нового факта в нем не было'}]
