# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 10 декабря 2026 (рутина «качество», партия h03, уровень month) — правки текста.

Дописки в «Контекст»/«Оценку» g4c30b416, g47188b89, g9e27d3f1, g0858a500 не прошли проверку чисел
старого текста — в отчете партии (not_written).

Поиск источников:
  g4c30b416 — Nord Axis/Trafigura: англ. и рус. запросы, Hong Kong filings; AK&M (подписка), S&P Global (403),
              NGW (подписка), Trafigura «In the news» (пересказ Reuters) — нового нет; Warsaw Institute:
              Nord Axis зарегистрирована 15.02.2022 — в src и «Контекст»; ЕГРЮЛ (API-ФНС) «Восток Ойл» — в src.
  g373439fe — Electrolux/«Е.Кампани»: ИНН по API-ФНС не нашелся («Е.Кампани», «Электролюкс Рус»);
              TASS, Reuters — нового нет; New Retail 22.06.2023 о запуске VÄRD — в src.
  g47188b89 — Inchcape: Reuters 28.04.2022 — убыток ~240 млн фунтов; заявление Inchcape 15.03.2022 — в src.
  g1def0d4f — Lindab/«Венткрафт»: TASS (то же, что Cision); ЕГРЮЛ (API-ФНС) — в src; отток 12 млн крон из Cision.
  g9e27d3f1 — Iveco/«АМТ Н.В.»: Interfax 07.11.2023 (Hongyan) — в src; ЕАН 15.07.2022 — нового нет; ЕГРЮЛ — в src.
  g34074060 — AFRY: российское юрлицо не нашлось (API-ФНС: «Пёйри», «АФРИ», «АФРИ РУС», «Джей Пи»; WebSearch).
  g0858a500 — Mazda/«Соллерс»: Interfax 17.07.2023 (перезапуск, пикапы) — в src; Interfax 30.10.2026 (телевизоры
              на части площадки) — не о сделке; ЕГРЮЛ (API-ФНС) ООО «АИТ» — в src.
  gab63a02f — X5/Prisma: ESM (Reuters), pravo.ru (другое дело), пресс-релизы X5 (404) — нового нет.

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g1def0d4f']

FIXES = [{'id': 'g1def0d4f',
  'field': 'eco.val',
  'old': 'Цена не раскрыта. Lindab оценила разовые расходы на выход в 22 млн шведских крон (в первом '
         'квартале ожидала 19 млн).',
  'new': 'Цена не раскрыта. Lindab оценила разовые расходы на выход в 22 млн шведских крон (в первом '
         'квартале ожидала 19 млн). Отток денег по сделке — 12 млн шведских крон.',
  'quote': 'In the quarterly report for the first quarter, the one-off costs related to the exit were '
           'estimated at SEK 19 million. The final one-off costs that affect the operating profit amount to '
           'SEK 22 million, of which SEK 3 million will impact the result in the third quarter. The '
           'transaction has a negative cash flow effect of SEK 12 million.',
  'url': 'https://news.cision.com/lindab/r/lindab-has-completed-the-exit-from-russia,c3617679',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); дописка: денежный эффект сделки из уже привязанного '
         'сообщения Lindab'}]
