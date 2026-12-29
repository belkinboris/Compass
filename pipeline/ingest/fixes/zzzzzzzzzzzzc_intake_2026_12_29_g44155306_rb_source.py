# -*- coding: utf-8 -*-
"""Приток 29 декабря 2026, g44155306 («Т-Технологии» / Selectel): источник карточки-дубля gf86dee8a
(RB.RU) перенесен в карточку сделки; новых фактов в нем нет.
Запуск: python3 pipeline/ingest/review.py --write
"""
U = 'https://rb.ru/news/t-tehnologii-kupili-58-it-kompanii-selectel-summa-sdelki-sostavila-bolee-46-mlrd/'
FIXES = [{'id': 'g44155306', 'field': 'src', 'old': None, 'new': ['RB.RU', U],
          'quote': 'Т-Технологии приобрели 58% провайдера IT-инфраструктуры Selectel, сообщили в пресс-службе группы. Сумма сделки составила 46,4 млрд рублей.',
          'url': U, 'why': 'еще одно издание о той же сделке; источник дубля gf86dee8a'}]
