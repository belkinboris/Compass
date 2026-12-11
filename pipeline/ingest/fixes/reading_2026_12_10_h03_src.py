# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 10 декабря 2026 (рутина «качество», партия h03, уровень month) — новые источники.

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

CARDS = ['g0858a500', 'g1def0d4f', 'g373439fe', 'g47188b89', 'g4c30b416', 'g9e27d3f1']

FIXES = [{'id': 'g4c30b416',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «Восток Ойл»',
          'https://projectcompass.ru/api/companies/g7393665f/fns'],
  'quote': '2021-04-30 | было: ООО "РН-ТРЕЙД" (ИНН 7804303914) 90%; СИБИ ЭНТЕРПРАЙСИС ПТЕ. ЛТД. 10% | стало: '
           'СИБИ ЭНТЕРПРАЙСИС САРЛ 10%',
  'url': 'https://projectcompass.ru/api/companies/g7393665f/fns',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); доля CB Enterprises Sarl в 10% по нашему API-ФНС'},
 {'id': 'g4c30b416',
  'field': 'src',
  'old': None,
  'new': ['Warsaw Institute',
          'https://warsawinstitute.org/trafigura-sells-stake-vostok-oil-mysterious-buyer/'],
  'quote': 'Commodity trader Trafigura has sold a multibillion-dollar stake in a giant Russian oil project '
           'to Nord Axis Limited, an obscure Hong Kong company that was incorporated only on February 15, '
           '2022.',
  'url': 'https://warsawinstitute.org/trafigura-sells-stake-vostok-oil-mysterious-buyer/',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); дата регистрации покупателя в Гонконге'},
 {'id': 'g373439fe',
  'field': 'src',
  'old': None,
  'new': ['New Retail', 'https://new-retail.ru/novosti/retail/na_rynok_vyshel_novyy_rossiyskiy_brend_v_rd/'],
  'quote': '21 июня в Москве состоялась официальная презентация бытовой техники под новым российским брендом '
           'VÄRD.',
  'url': 'https://new-retail.ru/novosti/retail/na_rynok_vyshel_novyy_rossiyskiy_brend_v_rd/',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); запуск марки Vard в 2023 году (в «Контексте»)'},
 {'id': 'g47188b89',
  'field': 'src',
  'old': None,
  'new': ['Reuters', 'https://sg.finance.yahoo.com/news/car-distributor-inchcape-sell-russia-064237170.html'],
  'quote': 'The sale will result in an exceptional non-cash loss before tax of about 240 million pounds '
           '($300 million), of which 140 million pounds is due to accumulated foreign exchange translation '
           'losses, Inchcape said.',
  'url': 'https://sg.finance.yahoo.com/news/car-distributor-inchcape-sell-russia-064237170.html',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); убыток от продажи'},
 {'id': 'g47188b89',
  'field': 'src',
  'old': None,
  'new': ['Inchcape', 'https://www.inchcape.com/en/news-and-insights/2022/update-on-russian-operations'],
  'quote': 'Update on Russian operations March 15, 2022 … The remaining business contributed £750m of '
           'revenue in 2021 (c.10% of Group sales)',
  'url': 'https://www.inchcape.com/en/news-and-insights/2022/update-on-russian-operations',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); объявление об уходе 15 марта 2022 года'},
 {'id': 'g1def0d4f',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «Венткрафт»',
          'https://projectcompass.ru/api/companies/g6ee5e17b/fns'],
  'quote': '2022-08-01 | было: ЛИНДАБ РУССЛАНД АБ 100%; ЛИНДАБ РУССЛАНД АБ 100% | стало: Устинов Владимир '
           'Валентинович (ИНН 511005208406) 100%',
  'url': 'https://projectcompass.ru/api/companies/g6ee5e17b/fns',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); переход 100% по нашему API-ФНС вместо datanewton'},
 {'id': 'g9e27d3f1',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «АМТ Н.В.»',
          'https://projectcompass.ru/api/companies/g392f4f52/fns'],
  'quote': '2022-07-28 | было: ИВЕКО ГРУП Н.В. 33,3% | стало: ООО "АМТ Н.В." (ИНН 7415019467) 33,3%',
  'url': 'https://projectcompass.ru/api/companies/g392f4f52/fns',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); выход Iveco по нашему API-ФНС вместо datanewton'},
 {'id': 'g9e27d3f1',
  'field': 'src',
  'old': None,
  'new': ['Интерфакс', 'https://interfax.com/newsroom/top-stories/96226/'],
  'quote': "China's Hongyan has partnered with AMT H.B. LLC [former Iveco-AMT LLC, renamed after the "
           "withdrawal of Italy's Iveco], the Russian company said in a statement.",
  'url': 'https://interfax.com/newsroom/top-stories/96226/',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); новый партнер завода после выхода Iveco'},
 {'id': 'g0858a500',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «АИТ»', 'https://projectcompass.ru/api/companies/g982e9d1e/fns'],
  'quote': '2022-12-14 | было: ПАО "СОЛЛЕРС" (ИНН 3528079131) 50% | стало: ПАО "СОЛЛЕРС" (ИНН 3528079131) '
           '100%',
  'url': 'https://projectcompass.ru/api/companies/g982e9d1e/fns',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); переход 50% Mazda по нашему API-ФНС'},
 {'id': 'g0858a500',
  'field': 'src',
  'old': None,
  'new': ['Интерфакс', 'https://www.interfax.ru/business/911910'],
  'quote': 'Завод группы "Соллерс" во Владивостоке (ООО "Автомобильные индустриальные технологии", АИТ) '
           'возобновил работу в понедельник, начав выпуск пилотных партий новой линейки пикапов.',
  'url': 'https://www.interfax.ru/business/911910',
  'why': 'месячная дельта 10 декабря 2026 (партия h03); перезапуск завода после сделки'}]
