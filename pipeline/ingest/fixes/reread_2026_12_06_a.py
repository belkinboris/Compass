# -*- coding: utf-8 -*-
"""Вычитка 6 декабря 2026, партия a (тексты статей — data/inbox/triage/sources_2026_12_06_a.json;
история участников — наш API-ФНС, pipeline/fns_owners.py).

Десять карточек досье a, все «изменены после проверки». Отметку получают семь. Без отметки:
  g1f402dc5 (Saber / Embracer) — ждет ответа владельца на вопрос g1f402dc5-is-deal-2026-12-03; четыре
    источника открыты заново, нового нет, правок нет.
  g6e759772 («Пятый элемент», Тюмень) и g75283fd4 (помещения «Магнита» в ТРЦ «Премьер») — объявления о
    продаже без покупателя (находка open_lot, бэклог E24). URA.RU роботу отдает пустую страницу (urllib,
    WebFetch); AiF Тюмень о «Премьере» открыт. Правок нет.

Было → стало:
g46b308d6 (Харьяга): продавец «TotalEnergies» текстом → привязан к профилю TotalEnergies (g30486604, то же имя);
  в «Оценку» добавлена вторая оценка с автором — Карен Дашьян (Advance Capital, Коммерсантъ): не выше $20 млн.
  Сумма остается «Не раскрыта»: Кауфман называет «несколько десятков миллионов долларов», Дашьян — не больше
  $20 млн, собеседник «Ъ» — возможно, без денег; оценки спорят друг с другом, числа, на котором они сходятся, нет.
g64f192e9 (Paulig): «Контекст» «около 200 сотрудников» → «200 сотрудников» (Интерфакс, пресс-релиз Paulig).
  Реестр — в checked.registry_owners.
ge5d7cce6 (Samsonite): «Контекст» «В 2026 году «Робинзон Логистикс» выкупил у Андрея Языкова оставшиеся 30%» —
  реестр показывает выход Языкова из участников 05.10.2026, а не покупку → сказано, как в реестре;
  «Оценка»: «По оценке «Infoline-Аналитики»» → названо имя оценщика (гендиректор Михаил Бурмистров, Ведомости);
  «Дополнительно»: «продал ... Андрею Языкову и Вячеславу Шикулову» → 70% купил не Шикулов, а его фирма
  «Робинзон Логистикс» (Ведомости, ЕГРЮЛ). Реестр — в checked.registry_owners.
g340d3e65 (McKinsey): покупатель «Яков Сергиенко и еще четыре управляющих партнера» → все пять имен (Коммерсантъ,
  ЕГРЮЛ; docs/card_parties.md: покупатели-люди — по именам); предмет получил профиль «Яков и партнеры»
  (ИНН 7710708760: API-ФНС и saby.ru). Заметки о реестре — API-ФНС вместо Датаньютона.
g4c30b416 (Восток Ойл): «Контекст» «кто ее владельцы [Nord Axis], не сообщалось» — Bloomberg (источник карточки)
  называет: в мае 2022 года все акции у Адалата Казимли, в июне переданы холдингу в Дубае → вписано;
  «Условия» и «Дополнительно»: «долг, взятый на ее покупку» — в источниках «associated non-recourse bank debt» →
  «связанный с ней банковский долг». Реестр (API-ФНС 2022-12-28; OpenSanctions — CB Entreprises Sarl до 27.12.2022)
  — в checked.registry_owners.
g1def0d4f (Lindab): предмет «Российская дочерняя компания шведского производителя вентиляции» (описание) →
  «ООО «Линдаб» (ныне ООО «Венткрафт»)» и профиль «Венткрафт» (ИНН 7814328481: API-ФНС и saby.ru);
  «Предмет / доля» «Вся компания ООО «Линдаб»…» → «100% доли в ООО «Линдаб»…» (API-ФНС: 100% у Lindab
  Russland AB); переименование из «Как устроена сделка» → в «Контекст» (событие после закрытия); заметки no_profile
  («название юрлица не приводится, ИНН не найден», «имя покупателя не названо») устарели — исправлены.
g9e27d3f1 (Iveco): заголовок «„АМТ“ купил у Iveco 33,3% завода „Ивеко-АМТ“ в Миассе» → «Iveco вышла из капитала
  завода «Ивеко-АМТ» в Миассе»: Iveco долю не продавала, а «передала партнеру» («It's not a matter of finance
  here»), по ЕГРЮЛ — вышла из общества 28.07.2022, доля перешла обществу, 10.08.2022 — ООО «АМТ» 100%
  (стандарт: «Z вышел из капитала Y», владелец 26 ноября 2026); «Как устроена сделка» — без переименования
  (оно уже в «Контексте»); предмет получил профиль «АМТ Н.В.» (ИНН 7415019467: API-ФНС и saby.ru).

Поиск источников:
  g46b308d6 — vedomosti, kommersant, interfax.com, ogj открыты.
  g64f192e9 — interfax, pauliggroup, new-retail, retail.ru, sostav открыты; fns_owners.py 6949003920.
  ge5d7cce6 — vedomosti, retail.ru, sostav, hkexnews (PDF, отчет Samsonite) открыты; fns_owners.py 7706644419.
  g340d3e65 — kommersant, interfax.com, sostav открыты; WebSearch «Tomashevskaya & Partners McKinsey» → pravo.ru
    240831 (открыт, клиента консультанта не называет), forbes.ru — капча; fns_owners.py --find «Яков и партнеры»
    → 7710708760; saby.ru/profile/7710708760.
  g4c30b416 — interfax.com, trafigura, opensanctions, energyconnects (Bloomberg) открыты; fns_owners.py 7727568649.
  g1def0d4f — 1prime, cision ×2, saby открыты; datanewton ×2 — сервер рвет соединение (и для реестра не
    используется, решение владельца 2 декабря 2026), история участников — fns_owners.py 1057812671234.
  g9e27d3f1 — autonews, interfax ×2, yahoo (Reuters), kolesa открыты; datanewton — сервер рвет соединение,
    история участников — fns_owners.py 1027400879890; saby.ru/profile/7415019467.
  g1f402dc5 — wnhub ×2, shazoo ×2 открыты.
  g75283fd4 — tmn.aif.ru открыт; ura.news — пустая страница (urllib, WebFetch).
  g6e759772 — ura.news — пустая страница (urllib, WebFetch).

Запуск: REVIEW_ONLY=reread_2026_12_06_a python3 pipeline/ingest/review.py [--write]
        python3 pipeline/ingest/fixes/reread_2026_12_06_a.py [--write]          (разовая часть, ПОСЛЕ review.py)
"""

# --- адреса
U_K_KHAR = 'https://kommersant.ru/doc/5448063'
U_K_MCK = 'https://www.kommersant.ru/doc/5355464'
U_FNS_MCK = 'https://api-fns.ru/api/egr?req=7710708760'
U_FNS_LINDAB = 'https://api-fns.ru/api/egr?req=7814328481'
U_FNS_AMT = 'https://api-fns.ru/api/egr?req=7415019467'
U_REUTERS_IVECO = 'https://ca.finance.yahoo.com/news/iveco-partner-hyundai-fuel-cells-105218209.html'
U_SABY_LINDAB = 'https://saby.ru/profile/7814328481'

# --- цитаты (дословно из сохраненных текстов и выдачи API-ФНС)
Q_K_MCK = ('Как следует из Единого государственного реестра юридических лиц (ЕГРЮЛ), 13 мая владельцами ООО '
           '«Мак-Кинзи и компания СиАйЭс» стали российские партнеры McKinsey — гендиректор Яков Сергиенко (33%), '
           'по 16,75% у Сергея Заборова, Елены Кузнецовой, Тиграна Саакяна и Виктора Суркова.')
Q_LINDAB = ('ООО "ВЕНТКРАФТ", ИНН 7814328481, ОГРН 1057812671234 … 2022-08-01 | было: ЛИНДАБ РУССЛАНД АБ 100% | '
            'стало: Устинов Владимир Валентинович (ИНН 511005208406) 100% … '
            '"new":"ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ \\"ВЕНТКРАФТ\\""')
Q_IVECO = ('"The decision has been taken, we have transferred our stake to our (former) local partner, we\'re out," '
           'Marx said … Asked about the financial terms of the transaction, he replied "It\'s not a matter of finance '
           'here". … ЕГРЮЛ (API-ФНС), ООО "АМТ Н.В.", ИНН 7415019467: 2022-07-28 | было: ИВЕКО ГРУП Н.В. 33,3% | '
           'стало: ООО "АМТ Н.В." (ИНН 7415019467) 33,3%; 2022-08-10 | стало: ООО "АМТ" (ИНН 7415049380) 100%')
Q_MCK_FNS = ('ООО "ЯКОВ И ПАРТНЁРЫ", ИНН 7710708760, ОГРН 1087746280225 … 2022-05-13 | было: КОРПОРАЦИЯ МАККИНЗИ '
             'РАША ХОЛДИНГС, ИНК. 100% | стало: Заборов Сергей Александрович 16,75%; Кузнецова Елена Евгеньевна '
             '16,75%; Саакян Тигран Юрьевич 16,75%; Сергиенко Яков Вячеславович 33%; Сурков Виктор Павлович 16,75%')
Q_TOTAL = '«Зарубежнефть» приобретет у французской TotalEnergies, которая выходит из российской нефтяной отрасли, ее долю в 20% в Харьягинском месторождении.'

FIXES = []


# Разовая часть: проза, стороны и заголовок (с fact_log), профили предмета, заметки о реестре.
#     python3 pipeline/ingest/fixes/reread_2026_12_06_a.py [--write]
ONEOFF_BY, ONEOFF_DAY = 'reread_2026_12_06_a_oneoff', '2026-12-06'

# (карточка, поле, было, стало) — замена куска прозы
REPLACE = (
    ('g46b308d6', 'eco.val',
     'аналитик «Финама» Сергей Кауфман оценивал возможную цену в несколько десятков миллионов долларов.',
     'аналитик «Финама» Сергей Кауфман оценивал возможную цену в несколько десятков миллионов долларов. '
     'Управляющий партнер Advance Capital Карен Дашьян считал цену доли скорее договорной, чем рыночной, и '
     'оценивал ее не выше $20 млн.'),
    ('g64f192e9', 'eco.context',
     'обжарочный завод в Твери и около 200 сотрудников.',
     'обжарочный завод в Твери и 200 сотрудников.'),
    ('ge5d7cce6', 'eco.context',
     'В 2026 году «Робинзон Логистикс» выкупил у Андрея Языкова оставшиеся 30%.',
     'По ЕГРЮЛ, 5 октября 2026 года Андрей Языков вышел из участников, и все 100% теперь у «Робинзон Логистикс».'),
    ('ge5d7cce6', 'eco.val',
     'По оценке «Infoline-Аналитики»,',
     'По оценке гендиректора «Infoline-Аналитики» Михаила Бурмистрова,'),
    ('ge5d7cce6', 'extra',
     'продал российскую компанию ее руководителям — Андрею Языкову и Вячеславу Шикулову;',
     'продал российскую компанию ее гендиректору Андрею Языкову и фирме президента компании Вячеслава Шикулова;'),
    ('g4c30b416', 'eco.context',
     'зарегистрированная в Гонконге; кто ее владельцы, не сообщалось.',
     'зарегистрированная в Гонконге. По ее корпоративным документам, в мае 2022 года все обыкновенные акции '
     'получил гражданин Азербайджана Адалат Казимли, а в июне он передал их холдинговой компании в Дубае.'),
    ('g4c30b416', 'law.terms',
     'Вместе с долей к покупателю перешел банковский долг, взятый на ее покупку.',
     'Вместе с долей к покупателю перешел связанный с ней банковский долг без права регресса.'),
    ('g4c30b416', 'extra',
     'вместе с долгом, взятым на их покупку.',
     'вместе со связанным с ними банковским долгом.'),
    ('g1def0d4f', 'law.struct',
     ' В октябре 2022 года компанию переименовали в ООО «Венткрафт».',
     ''),
    ('g1def0d4f', 'eco.context',
     'Покупатель — местный управляющий директор; под новым названием компания перейдет на местных поставщиков.',
     'Покупатель — местный управляющий директор; компания должна была сменить название и перейти на местных '
     'поставщиков, и в октябре 2022 года ООО «Линдаб» переименовали в ООО «Венткрафт».'),
    ('g9e27d3f1', 'law.struct',
     'ее 33,3% перешли самому обществу; 2 августа 2022 года общество переименовано в ООО «АМТ Н.В.», 10 августа '
     'ООО «АМТ» стало владельцем 100%.',
     'и ее 33,3% перешли самому обществу; 10 августа 2022 года владельцем 100% стало ООО «АМТ».'),
)

# Факты: (карточка, поле, было, стало, цитата, адрес).
FACTS = (
    ('g340d3e65', 'buyer_name', 'Яков Сергиенко и еще четыре управляющих партнера',
     'Яков Сергиенко, Сергей Заборов, Елена Кузнецова, Тигран Саакян и Виктор Сурков', Q_K_MCK, U_K_MCK),
    ('g1def0d4f', 'asset', 'Российская дочерняя компания шведского производителя вентиляции',
     'ООО «Линдаб» (ныне ООО «Венткрафт»)', Q_LINDAB, U_FNS_LINDAB),
    ('g1def0d4f', 'eco.share', 'Вся компания ООО «Линдаб» (с октября 2022 года — ООО «Венткрафт»).',
     '100% доли в ООО «Линдаб» (с октября 2022 года — ООО «Венткрафт»)', Q_LINDAB, U_FNS_LINDAB),
    ('g9e27d3f1', 'title','«АМТ» купил у Iveco 33,3% завода «Ивеко-АМТ» в Миассе',
     'Iveco вышла из капитала завода «Ивеко-АМТ» в Миассе', Q_IVECO, U_REUTERS_IVECO),
    ('g46b308d6', 'seller_id', None, 'g30486604', Q_TOTAL, U_K_KHAR),
)
LOGGED = ('title', 'buyer_name', 'asset', 'seller_id', 'target', 'eco.share')

# Профили предмета: (карточка, ключ для id, профиль, цитата, адрес, причина для реестра ИНН)
PROFILES = (
    ('g1def0d4f', 'Венткрафт 7814328481', {
        'name': 'Венткрафт', 'ind': 'Машиностроение',
        'desc': ('Производитель вентиляционного оборудования, бывшая российская дочерняя компания шведской Lindab. '
                 'До октября 2022 года называлась ООО «Линдаб»; с августа 2022 года принадлежит гендиректору '
                 'Владимиру Устинову.'),
        'kpi': [], 'inn': '7814328481', 'legal_short': 'ООО «Венткрафт»'},
     Q_LINDAB, U_FNS_LINDAB,
     'Вычитка g1def0d4f (2026-12-06): ООО «Венткрафт» (до октября 2022 года — ООО «Линдаб»), ОГРН 1057812671234: '
     '(1) API-ФНС egr — Lindab Russland AB 100% до 01.08.2022, затем Устинов В. В.; (2) saby.ru — те же ИНН и ОГРН, '
     'гендиректор Устинов с 22.05.2018, сайт lindab.ru.'),
    ('g9e27d3f1', 'АМТ Н.В. 7415019467', {
        'name': 'АМТ Н.В.', 'ind': 'Автопром',
        'desc': ('Завод тяжелых грузовиков в Миассе Челябинской области, бывшее совместное предприятие Iveco и '
                 'российской компании «АМТ». До августа 2022 года — ООО «Ивеко-АМТ»; с 2022 года целиком '
                 'принадлежит ООО «АМТ» Владимира и Андрея Новиков.'),
        'kpi': [], 'inn': '7415019467', 'legal_short': 'ООО «АМТ Н.В.»'},
     Q_IVECO, U_FNS_AMT,
     'Вычитка g9e27d3f1 (2026-12-06): ООО «АМТ Н.В.» (до 2022 года — ООО «Ивеко-АМТ»), ОГРН 1027400879890, Миасс: '
     '(1) API-ФНС egr — Iveco Group N.V. 33,3% вышла 28.07.2022, ООО «АМТ» 100% с 10.08.2022; (2) saby.ru — те же '
     'ИНН и ОГРН, гендиректор Владимир Новик (как у Интерфакса).'),
    ('g340d3e65', 'Яков и партнеры 7710708760', {
        'name': 'Яков и партнеры', 'ind': 'Профессиональные услуги',
        'desc': ('Консалтинговая компания, бывший российский офис McKinsey. До ноября 2022 года — ООО «Мак-Кинзи и '
                 'компания СиАйЭс»; в мае 2022 года ее выкупили пять бывших управляющих партнеров McKinsey во главе '
                 'с Яковом Сергиенко, с 2023 года единственный участник — АО «Яков и партнеры».'),
        'kpi': [], 'inn': '7710708760', 'legal_short': 'ООО «Яков и партнеры»'},
     Q_MCK_FNS, U_FNS_MCK,
     'Вычитка g340d3e65 (2026-12-06): ООО «Яков и партнеры» (до 2022 года — ООО «Мак-Кинзи и компания СиАйЭс»), '
     'ОГРН 1087746280225: (1) API-ФНС egr — «Корпорация МакКинзи Раша Холдингс» 100% до 13.05.2022, затем пять '
     'партнеров с теми же долями, что у Коммерсанта; (2) saby.ru — те же ИНН и ОГРН, гендиректор Яков Сергиенко.'),
)

NOTES = {
    'g64f192e9': {'checked': {'registry_owners': (
        'История участников ЕГРЮЛ ООО «Милфудс» (ИНН 6949003920, до мая 2022 года — ООО «Паулиг Рус») по API-ФНС, '
        '6 декабря 2026 года: с 2011 года Oy Gustav Paulig Ab (материнская компания группы Paulig) 100%; 04.05.2022 '
        '100% → Викас Сои. Продажа доли, не вход через капитал.')}},
    'ge5d7cce6': {'checked': {'registry_owners': (
        'История участников ЕГРЮЛ ООО «Чемодан Про» (ИНН 7706644419, до июля 2022 года — ООО «Самсонайт») по API-ФНС, '
        '6 декабря 2026 года: с 01.02.2022 Samsonite Europe N.V. 100%; 08.07.2022 → ООО «Робинзон Логистикс» 70% и '
        'Андрей Языков 30%; 05.10.2026 Языков вышел, «Робинзон Логистикс» 100%. Продажа доли.')}},
    'g340d3e65': {
        'no_profile': {
            'seller': ('McKinsey Russia Holdings, Inc. («Корпорация МакКинзи Раша Холдингс, Инк.») — иностранное '
                       'юрлицо; по истории участников ЕГРЮЛ (API-ФНС) владело 100% с 2010 года и вышло 13.05.2022; '
                       'профиль не заводили.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «Яков и партнеры» (ИНН 7710708760) по API-ФНС, 6 декабря 2026 года: с 2010 '
            'года «Корпорация МакКинзи Раша Холдингс, Инк.» 100%; 13.05.2022 → Яков Сергиенко 33%, Сергей Заборов, '
            'Елена Кузнецова, Тигран Саакян, Виктор Сурков по 16,75%; 17.06.2022 → ООО «Т.Партнерс» 75% и ООО «МСК '
            'Капитал» 25%; 04.04.2023 → АО «Яков и партнеры» 100% (последующие перестройки — не эта сделка).')},
    },
    'g4c30b416': {'checked': {'registry_owners': (
        'История участников ЕГРЮЛ ООО «Восток Ойл» (ИНН 7727568649) по API-ФНС, 6 декабря 2026 года: 28.12.2020 '
        'CB Enterprises Pte. Ltd. 10%; 30.04.2021 → CB Enterprises Sarl 10%; следующая смена этой доли записана '
        '28.12.2022 (имена API не показывает); OpenSanctions по ЕГРЮЛ: CB Entreprises Sarl — участник до 27.12.2022, '
        'Nord Axis Ltd — 10%. Продажа доли (через сингапурский холдинг Trafigura).')}},
    'g1def0d4f': {
        'no_profile': {
            'buyer': ('Владимир Устинов — частное лицо, гендиректор общества с 2018 года (saby.ru); по ЕГРЮЛ '
                      '(API-ФНС) — единственный участник с 01.08.2022, ИНН 511005208406. Профиль не заводили.'),
            'seller': ('Lindab — иностранная группа; по истории участников ЕГРЮЛ (API-ФНС) долей владела ее шведская '
                       'Lindab Russland AB (100% до 01.08.2022); профиль не заводили.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «Венткрафт» (ИНН 7814328481, до октября 2022 года — ООО «Линдаб») по '
            'API-ФНС, 6 декабря 2026 года: с 2014 года Lindab Russland AB 100%; 01.08.2022 100% → Владимир Устинов. '
            'Продажа доли.')},
    },
    'g9e27d3f1': {
        'no_profile': {
            'buyer': ('ООО «АМТ», ИНН 7415049380 (история участников ЕГРЮЛ ООО «АМТ Н.В.», API-ФНС); владельцы — '
                      'Владимир (80%) и Андрей (20%) Новики (Интерфакс). Профиль не заводили.'),
            'seller': ('Iveco Group N.V. — иностранная группа; по истории участников ЕГРЮЛ (API-ФНС) владела 33,3% '
                       'ООО «Ивеко-АМТ» с 16.03.2022 (до того — CNH Industrial N.V.); профиль не заводили.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «АМТ Н.В.» (ИНН 7415019467, до августа 2022 года — ООО «Ивеко-АМТ») по '
            'API-ФНС, 6 декабря 2026 года: ООО «АМТ» 66,7% с 2011 года; CNH Industrial N.V. 33,3% с 2014 года, '
            '16.03.2022 → Iveco Group N.V.; 28.07.2022 Iveco вышла, доля перешла обществу; 10.08.2022 → ООО «АМТ» 100%. '
            'Выход участника, не продажа доли покупателю.')},
    },
}
DROP_NO_PROFILE = (('g46b308d6', 'seller'), ('g1def0d4f', 'target'), ('g9e27d3f1', 'target'),
                   ('g340d3e65', 'target'))


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _get(c, field):
    if '.' in field:
        part, key = field.split('.')
        return (c.get(part) or {}).get(key)
    return c.get(field)


def _set(c, field, value):
    if '.' in field:
        part, key = field.split('.')
        c[part][key] = value
    elif value is None:
        c.pop(field, None)
    else:
        c[field] = value


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _absorb(c, field):
    """Запись таблицы правок на это поле остается «примененной»: ее отпечаток — в proofread_absorbed."""
    import review
    for f in review.FIXES:
        if f.get('id') == c['id'] and f.get('field') == field and f.get('new') is not None:
            fp = review.fix_fingerprint(f['new'])
            lst = c.setdefault('proofread_absorbed', {}).setdefault(field, [])
            if fp not in lst:
                lst.append(fp)


def _profile_id(data, seed, inn):
    import hashlib
    for i in range(100):
        cid = 'g' + hashlib.md5(('%s:%d' % (seed, i)).encode()).hexdigest()[:8]
        p = data['companies'].get(cid)
        if p is None or p.get('inn') == inn:
            return cid
    raise SystemExit('нет свободного id')


def _oneoff_apply(data):
    import fact_edit_guard
    n = 0
    for cid, field, old, new in REPLACE:
        c = _card(data, cid)
        text = _get(c, field)
        if new and new in text:                    # уже применено
            continue
        if not new and old not in text:            # удаление уже применено
            continue
        assert text.count(old) == 1, (cid, field, old[:60])
        _absorb(c, field)
        _set(c, field, text.replace(old, new))
        n += 1
    for cid, field, old, new, quote, url in FACTS:
        c = _card(data, cid)
        if _get(c, field) != new:
            assert _get(c, field) == old, (cid, field, _get(c, field))
            _absorb(c, field)
            _set(c, field, new)
            if field in LOGGED:
                fact_edit_guard.log(c, field, new, quote, url, ONEOFF_BY, ONEOFF_DAY)
            if field in ('buyer_name', 'asset') and old:
                r = c.setdefault('retracted', {}).setdefault(field, [])
                if old not in r:
                    r.append(old)
            n += 1
    for cid, seed, prof, quote, url, _why in PROFILES:
        c = _card(data, cid)
        pid = _profile_id(data, seed, prof['inn'])
        if c.get('target') != pid:
            assert not c.get('target') and not c.get('asset_id'), (cid, c.get('target'), c.get('asset_id'))
            data['companies'].setdefault(pid, dict(prof))
            c['target'] = pid
            fact_edit_guard.log(c, 'target', pid, quote, url, ONEOFF_BY, ONEOFF_DAY)
            n += 1
    for cid, role in DROP_NO_PROFILE:
        np = (_card(data, cid).get('accepted_notes') or {}).get('no_profile') or {}
        if role in np:
            np.pop(role)
            n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    return n


def _registry_rows(data):
    return [(_profile_id(data, seed, prof['inn']), prof['inn'], why) for _c, seed, prof, _q, _u, why in PROFILES]


def _write_registry(data, root):
    import os
    import fns_registry
    have = fns_registry.by_company_id()
    rows = [r for r in _registry_rows(data) if r[0] not in have]
    if not rows:
        return 0
    path = os.path.join(root, 'pipeline', 'fns_registry.py')
    src = open(path, encoding='utf-8').read()
    block = '# Вычитка базы, партия 2026_12_06_a (pipeline/ingest/fixes/reread_2026_12_06_a.py).\nREGISTRY += [\n'
    for cid, inn, why in rows:
        block += ('    {"company_id": %r, "decision": "confirmed", "inn": %r,\n     "reason": %r,\n     "date": %r},\n'
                  % (cid, inn, why, ONEOFF_DAY))
    block += ']\n\n'
    anchor = 'def by_company_id()'
    assert src.count(anchor) == 1
    open(path, 'w', encoding='utf-8').write(src.replace(anchor, block + anchor))
    return len(rows)


def _oneoff_main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _oneoff_apply(data)
    if not n:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок; профили: %s. Запись — с ключом --write.'
              % (n, ', '.join('%s → %s' % (r[1], r[0]) for r in _registry_rows(data))))
        return 0
    fresh_raw = open(path, encoding='utf-8').read()
    fresh = json.loads(fresh_raw)
    _oneoff_apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    print('ЗАПИСАНО: %d правок; реестр ИНН: +%d.' % (n, _write_registry(fresh, root)))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
