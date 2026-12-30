# -*- coding: utf-8 -*-
"""Карточка g9d9e7ab6 («Группа Астра», 18,7%) — источник TAdviser, приток 30 декабря 2026.
Черновик TAdviser («1С» стал совладельцем — по данным источников) разобран как дополнение:
версия о покупателе внесена в eco.context (batch_duplicate_resolve_2026_12_30.py), здесь — сам источник.

Запуск: python3 pipeline/ingest/review.py --write
"""
TA = "https://www.tadviser.ru/a/559228"
FIXES = [
 {"id": "g9d9e7ab6", "field": "src", "old": None, "new": ["TAdviser", TA],
  "quote": "Официально инвестор назван не был.", "url": TA,
  "why": "источник версии о покупателе (1С) в eco.context"},
]
