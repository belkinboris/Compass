# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 11 декабря 2026 (рутина «качество», партия k02), новые источники.

Уровень: month — g8981b3fd, gdf6f72b9, g37be7b6a, g90a3128a, g0e9b1b92, g3b95a20e, g3766be95, gf0796603.
Дописки в прозу (eco.context, eco.rationale, eco.target_fin) не прошли проверку чисел старого текста или пресс-атрибуции — готовыми фразами в отчете партии.

Поиск источников:
  g8981b3fd — передача Slava Банку России и переезд, консультанты: нового не нашлось.
  gdf6f72b9 — ЕГРЮЛ (наш API-ФНС): после сделки 51% ушло «Хит Моторз Рус», с сентября 2026 — «Проектные решения».
  g37be7b6a — сделка «Аэрофлота», торги и банкротство «Сиракуз»: нового по этой сделке нет.
  g90a3128a — СФН/«Центр агротехнологий», итоги складского рынка Башкирии: нового нет.
  g0e9b1b92 — РАПСИ (7 февраля 2022): ФАС отклонила жалобы офшоров Махлая на организатора торгов.
  g3b95a20e — Интерфакс (англ., 1 февраля 2022): планы покупателя после сделки.
  g3766be95 — разрешение, высота, владелец проекта: нового по сделке нет.
  gf0796603 — Интерфакс (англ., 29 июля 2024): второй претендент Sezar Invest, мощности комбината.

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g0e9b1b92', 'g3b95a20e', 'gdf6f72b9', 'gf0796603']

FIXES = [{'id': 'gdf6f72b9',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «Тракс Восток Рус»', 'https://projectcompass.ru/api/companies/gc081f520/fns'],
  'quote': '2023-01-13 | было: ДАЙМЛЕР КАМАЗ ТРАКС ХОЛДИНГ ГМБХ 100% | стало: ПАО "КАМАЗ" (ИНН 1650032058) 100%',
  'url': 'https://projectcompass.ru/api/companies/gc081f520/fns',
  'why': 'месячная дельта 11 декабря 2026 (партия k02); запись о переходе 100% к «КАМАЗу» и дальнейшая судьба доли по нашему API-ФНС'},
 {'id': 'g0e9b1b92',
  'field': 'src',
  'old': None,
  'new': ['РАПСИ', 'https://rapsinews.ru/incident_news/20220207/307709202.html'],
  'quote': 'Федеральная антимонопольная служба (ФАС) РФ отклонила жалобы четырех офшоров, принадлежащих совладельцу ТоАЗа Сергею Махлаю, на действия организатора торгов акциями ПАО «Тольяттиазот», '
           'назначенных на 8 февраля.',
  'url': 'https://rapsinews.ru/incident_news/20220207/307709202.html',
  'why': 'месячная дельта 11 декабря 2026 (партия k02); ФАС отклонила жалобы офшоров Махлая на организатора торгов'},
 {'id': 'g3b95a20e',
  'field': 'src',
  'old': None,
  'new': ['Интерфакс', 'https://www.interfax.com/newsroom/top-stories/73757/'],
  'quote': 'After the takeover by RIS, there are plans to carry out programs at Quadra facilities to increase the efficiency and reliability of heat supplies, compile a map of green projects with '
           'regions, and introduce digital technologies into the operations of the energy and heat network.',
  'url': 'https://www.interfax.com/newsroom/top-stories/73757/',
  'why': 'месячная дельта 11 декабря 2026 (партия k02); планы покупателя после сделки из пресс-релизов сторон'},
 {'id': 'gf0796603',
  'field': 'src',
  'old': None,
  'new': ['Интерфакс', 'https://interfax.com/newsroom/top-stories/104615/'],
  'quote': 'Sezar Invest, a division of developer Sezar Group that acquired the Syktyvkar LPK pulp and paper mill (formerly Mondi Syktyvkar) in 2023, was also interested in buying the Kama mill, '
           'Kommersant said.',
  'url': 'https://interfax.com/newsroom/top-stories/104615/',
  'why': 'месячная дельта 11 декабря 2026 (партия k02); второй претендент на комбинат и мощности «Камы»'}]
