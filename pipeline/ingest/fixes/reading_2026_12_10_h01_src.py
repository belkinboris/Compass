# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 10 декабря 2026 (рутина «качество», партия h01), новые источники.

Уровень: month — g6797d158, g4fb4d8b0, ge0af58de, g083ec8ce, gef7d7e86, g5442f060, g2b958c12, g0ecc5666.
Дописки в прозу (eco.context, eco.target_fin) не прошли проверку чисел старого текста — готовыми фразами в отчете партии.

Поиск источников:
  ge0af58de — Interfax (англ., 13 сентября 2022) о закрытии: смена совета директоров Global Ports — в src.
  g2b958c12 — «Фонтанка» (18 февраля 2026): «Сетново» вошло в капитал Runko Group, финансы за 2024 год — в src.
  g0ecc5666 — www1.ru (15 апреля 2026): ФНС подала иск о банкротстве АО «Метеор Лифт Щербинка» — в src.
  Остальные карточки — нового нет (подробно в отчете партии).

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['ge0af58de', 'g2b958c12', 'g0ecc5666']

FIXES = [
    {
        'id': 'ge0af58de',
        'field': 'src',
        'old': None,
        'new': ['Интерфакс', 'https://interfax.com/newsroom/top-stories/83053/'],
        'quote': 'Global Ports said three APMT directors - Soren Jakobsen, Mogens Petersen and Kristian Bai Hollund - left its board on September 13.',
        'url': 'https://interfax.com/newsroom/top-stories/83053/',
        'why': 'месячная дельта 10 декабря 2026 (партия h01); сообщение о закрытии сделки и смене совета директоров',
    },
    {
        'id': 'g2b958c12',
        'field': 'src',
        'old': None,
        'new': ['Фонтанка', 'https://www.fontanka.ru/2026/02/18/76270903/'],
        'quote': 'Структуры компании «Сетново», ранее принадлежавшие финско-шведской Stora Enso, вошли в капитал ГК Runko Group из Ленобласти, которая занимается заготовкой и переработкой древесины.',
        'url': 'https://www.fontanka.ru/2026/02/18/76270903/',
        'why': 'месячная дельта 10 декабря 2026 (партия h01); судьба купленных заводов после сделки',
    },
    {
        'id': 'g0ecc5666',
        'field': 'src',
        'old': None,
        'new': ['www1.ru', 'https://www1.ru/news/2026/04/15/fns-podala-isk-o-bankrotstve-struktury-meteor-lift.html'],
        'quote': 'Метеор Лифт Щербинка» — структуры группы Meteor Lift, созданной на базе бывшего бизнеса Otis в России. Заявление направлено в Арбитражный суд Москвы 9 апреля 2026 года.',
        'url': 'https://www1.ru/news/2026/04/15/fns-podala-isk-o-bankrotstve-struktury-meteor-lift.html',
        'why': 'месячная дельта 10 декабря 2026 (партия h01); иск ФНС о банкротстве структуры бывшего бизнеса Otis',
    },
]
