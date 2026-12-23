# -*- coding: utf-8 -*-
"""Карточка gd8efc91a (фонд «Бумеранг капитал» купил сеть кофеен «Кофепорт») —
структурные поля, приток 21 декабря 2026.

Запуск: python3 pipeline/ingest/review.py --write
"""
SOSTAV = "https://www.sostav.ru/publication/bumerang-kapital-priobr-l-set-kofeen-kofeport-89668.html"
RETAIL = "https://www.retail.ru/news/novym-vladeltsem-seti-kofeport-stal-investitsionnyy-fond-bumerang-kapital--21-dekabrya-2026-285889/"
FIXES = [
 {"id": "gd8efc91a", "field": "title",
  "old": "«Бумеранг капитал» приобрел сеть кофеен «Кофепорт»",
  "new": "Фонд «Бумеранг капитал» купил сеть кофеен «Кофепорт»",
  "quote": "Инвестиционный фонд «Бумеранг капитал», подконтрольный бывшему руководителю «Сбербанк капитала» Вагану Гаспаряну, приобрел сеть кофеен «Кофепорт».",
  "url": SOSTAV,
  "why": "формула «X купил Y», как в карточке о «Даблби» (g56989e44)"},
 {"id": "gd8efc91a", "field": "ind",
  "old": "Не определена", "new": "Пищепром и напитки",
  "quote": "Помимо напитков, в меню представлены завтраки, выпечка, десерты и готовые блюда.",
  "url": SOSTAV,
  "why": "сеть кофеен со своим производством; та же отрасль, что у карточек о «Даблби» и Baggins Coffee"},
 {"id": "gd8efc91a", "field": "src", "old": None,
  "new": ["Retail.ru", RETAIL],
  "quote": "Инвестиционный фонд «Бумеранг Капитал» приобрел сеть кофеен «Кофепорт», объединяющую более 100 заведений.",
  "why": "второй источник о сделке: 106 точек, доли фонда в «Цехе 85» и Baggins Coffee"},
]
