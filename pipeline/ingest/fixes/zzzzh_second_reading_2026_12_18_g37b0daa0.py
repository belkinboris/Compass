# -*- coding: utf-8 -*-
"""Карточка g37b0daa0 (Павел Леонов / PROLABS) — правка по второму чтению, 18 декабря 2026
(проза eco.context и eco.rationale — через proofread.py).

Запуск: python3 pipeline/ingest/review.py --write
"""
FIXES = [{'id': 'g37b0daa0',
  'field': 'extra',
  'old': 'Леонов вышел из ООО «Ивитерапи» за месяц до регистрации ООО «Контур здоровья», в котором получил 40%.',
  'new': '—',
  'quote': 'Согласно сведениям ЕГРЮЛ, Павлу Леонову принадлежит 40% организации',
  'url': 'https://incrussia.ru/news/investor-iz-iv-therapy-moscow-vlozhilsya-v-agregator-meditsinskih-analizov-prolabs/',
  'why': 'второе чтение: поле повторяло другие разделы, нового факта в нем не было'}]
