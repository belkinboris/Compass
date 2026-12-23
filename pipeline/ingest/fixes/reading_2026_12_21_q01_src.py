# -*- coding: utf-8 -*-
"""Проверка карточек по сроку 21 декабря 2026 (рутина «качество», партия q01, уровень week), новые источники.

Карточки партии: g11d3ff3a, g39731a2d, g5a625326, g4ac1f541, g9f87ccde.

Новые источники:
  g11d3ff3a — Business FM 11.12.2026 (интервью Рясовой: готова продать и часть доли, и весь бизнес; обратившиеся
              инвесторы не с рынка одежды); Ведомости 15.12.2026 (заседание 14 декабря: требования «Ярренинвеста»
              выросли до 19,02 млн ₽, рассрочка до 15 января 2027 года без ответа Finn Flare, 15 исков на 63,5 млн ₽).
  g5a625326 — история участников ООО «Кириши Леспром» по нашему API-ФНС (переход 100% к ООО «Сетново» 4 декабря 2026).
  g9f87ccde — The National 11.12.2026 (Chevron продажу не подтвердила, соглашения — в ближайшие месяцы); Zawya/Reuters
              16.12.2026 (Basra Oil Company и Chevron подписали документ об основных условиях — рамку переговоров);
              The National 16.12.2026 (Совет министров Ирака одобрил эти документы — слова Тома Баррака).
Без новых источников: g39731a2d (три поиска: застройщик и адрес, «Конструктив» + хлебозавод, продавец Хамидуллина —
  второй публикации нет; «Коммерсантъ» 5889528 — другой хлебозавод, в Москве), g4ac1f541 (четыре поиска: фонд и
  компания, раунд, Stereotech по-английски, фонд и Татарстан — сверх Сноба, CNews и RB ничего).

Запуск: python3 pipeline/ingest/review.py  (сухой прогон; запись — старший)
"""

CARDS = ['g11d3ff3a', 'g5a625326', 'g9f87ccde']


FIXES = [{'id': 'g11d3ff3a',
  'field': 'src',
  'old': None,
  'new': ['Business FM (11.12.2026)', 'https://www.bfm.ru/news/626529'],
  'quote': 'Мы готовы продать и часть доли, и весь бизнес, я больше не могу нести, я устала. Инвесторы, которые к '
           'вам уже обратились, — это тоже кто-то из работающих на фешен-рынке? Ксения Рясова: Нет.',
  'url': 'https://www.bfm.ru/news/626529',
  'why': 'недельная дельта 21 декабря 2026 (партия q01): интервью Рясовой: готова продать и часть, и весь бизнес; '
         'инвесторы не с рынка одежды'},
 {'id': 'g11d3ff3a',
  'field': 'src',
  'old': None,
  'new': ['Ведомости (15.12.2026)',
          'https://www.vedomosti.ru/business/articles/2026/12/15/1420789-vladelets-tts-aura'],
  'quote': 'Владелец ярославского торгового центра «Аура» ООО «Ярренинвест» просит взыскать с продавца одежды '
           'Finn Flare 19,02 млн руб. вместо 17,66 млн руб. Об этом представитель истца сообщил 14 декабря на '
           'предварительном заседании в Арбитражном суде Москвы … После подачи иска ритейлер погасил часть долга '
           'по аренде … но сумма иска выросла из-за перерасчета неустойки … Судья Татьяна Ламонова на это '
           'заявила, что рассмотрит ходатайство на следующем заседании 17 февраля 2027 г. … вторую – до 15 января '
           '2027 г. Он также готов обсудить снижение неустойки. На предложение о рассрочке Finn Flare пока не '
           'ответил … С начала 2026 г. контрагенты двух основных российских юрлиц Finn Flare («ФФ Стайл» и '
           '«Ньюфэшн») предъявили к ним 15 исков на общую сумму 63,5 млн руб., следует из данных СПАРК на 14 '
           'декабря.',
  'url': 'https://www.vedomosti.ru/business/articles/2026/12/15/1420789-vladelets-tts-aura',
  'why': 'недельная дельта 21 декабря 2026 (партия q01): заседание 14 декабря по иску «Ярренинвеста», рассрочка, '
         '15 исков к обществам Finn Flare'},
 {'id': 'g5a625326',
  'field': 'src',
  'old': None,
  'new': ['ЕГРЮЛ: история участников ООО «Кириши Леспром»',
          'https://projectcompass.ru/api/companies/gb382fc6c/fns'],
  'quote': '2026-12-04 | было: Беленький Юрий Иванович (ИНН 781300024244) 100% | стало: ООО "СЕТНОВО" (ИНН '
           '5306006224) 100%',
  'url': 'https://projectcompass.ru/api/companies/gb382fc6c/fns',
  'why': 'недельная дельта 21 декабря 2026 (партия q01): переход 100% долей и его дата по нашему API-ФНС: цитата '
         'law.struct и этап «Сделка завершена» опираются на реестр, а ссылки на него в источниках не было'},
 {'id': 'g9f87ccde',
  'field': 'src',
  'old': None,
  'new': ['The National (11.12.2026)',
          'https://www.thenationalnews.com/business/energy/2026/12/11/lukoil-says-it-has-sold-iraqs-west-qurna-2-stake-to-chevron/'],
  'quote': 'Chevron did not confirm the sale. "Together, we are working towards completing related agreements '
           'over the coming months," a company spokesperson told Reuters. "We are not going to talk specifics on '
           'commercial matters at this stage."',
  'url': 'https://www.thenationalnews.com/business/energy/2026/12/11/lukoil-says-it-has-sold-iraqs-west-qurna-2-stake-to-chevron/',
  'why': 'недельная дельта 21 декабря 2026 (партия q01): Chevron не подтвердила слова Алекперова о продаже'},
 {'id': 'g9f87ccde',
  'field': 'src',
  'old': None,
  'new': ['Zawya (Reuters, 16.12.2026)',
          'https://www.zawya.com/en/business/investment/iraq-signs-agreements-with-us-oil-majors-to-advance-projects-boost-output-2996301'],
  'quote': 'Chevron signed a term sheet setting out a framework for commercial negotiations over the giant West '
           'Qurna 2 oilfield, the company said. The two sides aim to complete further agreements in the coming '
           'months, Chevron said, declining to comment on specific details. Iraq said the agreement outlined '
           'procedures for developing West Qurna 2, which is targeting production capacity of 800,000 barrels per '
           'day.',
  'url': 'https://www.zawya.com/en/business/investment/iraq-signs-agreements-with-us-oil-majors-to-advance-projects-boost-output-2996301',
  'why': 'недельная дельта 21 декабря 2026 (партия q01): 16 декабря Basra Oil Company и Chevron подписали '
         'документ об основных условиях контракта'},
 {'id': 'g9f87ccde',
  'field': 'src',
  'old': None,
  'new': ['The National (16.12.2026)',
          'https://thenationalnews.com/news/mena/2026/12/16/iraq-signs-agreements-with-chevron-and-exxonmobil-to-develop-major-oilfields'],
  'quote': "Iraq's Council of Ministers have approved term sheets with Chevron for Nasiriyah and West Qurna-2 and "
           'with ExxonMobil for Majnoon and the southern export infrastructure',
  'url': 'https://thenationalnews.com/news/mena/2026/12/16/iraq-signs-agreements-with-chevron-and-exxonmobil-to-develop-major-oilfields',
  'why': 'недельная дельта 21 декабря 2026 (партия q01): Совет министров Ирака одобрил этот документ (слова Тома '
         'Баррака)'}]
