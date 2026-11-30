# -*- coding: utf-8 -*-
"""g6206d0f7 (IPO GloraX): источник об исполнении оферты, обещанной на IPO (приток 30 ноября 2026, 17:20).
Черновик gdb0b6415 — не новая сделка, а продолжение этой карточки. Запуск: python3 pipeline/ingest/review.py --write
"""

CARDS = ['g6206d0f7']

FIXES = [{'id': 'g6206d0f7',
  'field': 'src',
  'old': None,
  'new': ['Ведомости', 'https://www.vedomosti.ru/investments/news/2026/11/30/1416677-gloraks-vikupil'],
  'quote': 'ПАО «Глоракс» (Glorax) приобрело 18,8 млн акций на общую сумму 1,44 млрд руб. в рамках обещанной при IPO оферты.',
  'why': 'новый источник — исполнение оферты, обещанной на IPO (eco.context)'}]
