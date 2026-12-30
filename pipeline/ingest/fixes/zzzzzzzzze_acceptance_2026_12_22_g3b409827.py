# -*- coding: utf-8 -*-
"""Карточка g3b409827 (ГК ВСК / John Crane / «ДКИ Компрессорное оборудование») — приемка
22 декабря 2026: мотив продавца из заявления представителя Smiths Group (июнь 2024 года)
стоял в контексте при пустом «Зачем» — перенесен в eco.rationale.

Запуск: python3 pipeline/ingest/review.py --write
"""
ID = 'g3b409827'
U_EUR = 'https://www.eureporter.co/world/russia/2024/06/14/controversial-presence-of-uks-smiths-group-in-russia-raises-questions/'
Q_EXIT = ('we confirmed that we had suspended all sales to Russia and that our interests in Russia had been '
          'fully written down. This continues to be the case, and John Crane receives nothing from this joint '
          'venture. Further, we sought (on various fronts) and continue to seek an exit from the John Crane '
          'Iskra joint venture.')
FIXES = [
 {'id': ID, 'field': 'eco.rationale', 'old': '—',
  'new': 'John Crane добивалась выхода из совместного предприятия. Представитель Smiths Group, в которую '
         'она входит, заявлял, что группа остановила продажи в Россию, полностью списала российские активы '
         'и ничего не получает от пермской компании.',
  'quote': Q_EXIT + ' … John Crane входит в состав производственного концерна Smiths Group.', 'url': U_EUR,
  'why': 'приемка: мотив продавца его же словами — в «Зачем», а не в контекст'},
]
