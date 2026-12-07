# -*- coding: utf-8 -*-
"""Вычитка 7 декабря 2026, партия a (тексты статей — data/inbox/triage/sources_2026_12_07_a.json;
история участников — наш API-ФНС, pipeline/fns_owners.py).

Десять карточек досье a, все «изменены после проверки». Отметку получают семь. Без отметки:
  g1f402dc5 (Saber / Embracer) — ждет ответа владельца на вопрос g1f402dc5-is-deal-2026-12-03; четыре
    источника открыты заново, нового нет, правок нет.
  g6e759772 («Пятый элемент», Тюмень) и g75283fd4 (помещения «Магнита» в ТРЦ «Премьер») — объявления о
    продаже без покупателя (находка open_lot, бэклог E24). URA.RU отдает роботу страницу-заглушку с
    проверкой браузера (urllib, curl, WebFetch); AiF Тюмень о «Премьере» открыт. Правок нет.

Было → стало:
g5192332c (Equinor → «Зарубежнефть», Харьяга): покупатель «АО «Зарубежнефть»» текстом → профиль «Зарубежнефть»
  (ИНН 7701350084: API-ФНС и saby.ru); date_basis — нет → «announcement» (2 сентября 2022 года Equinor объявила о
  завершении выхода; дня закрытия источники не называют); «Дополнительно»: «правительство одобрило соглашение с
  Вьетнамом» → «одобрило проект соглашения» (Интерфакс: «одобрило проект соглашения»).
g3c3b789c (Sokos): «Команда сделки» «Не раскрывались» → Castrén & Snellman, юридический консультант продавца
  (сайт фирмы, в src с 26 ноября); «Цель сделки» — добавлен мотив покупателей (ComNews: «Основная причина покупки –
  диверсификация активов»), факт об уходе S Group остался вторым предложением; «Контекст»: снято «Сейчас отели
  работают под маркой Wone Hotels» — нет ни в одном из пяти источников, ComNews пишет обратное («будут работать под
  своими текущими названиями»), поиск не нашел; профиль g1a50dda8: «владелец товарных знаков Sokos Hotels» →
  «вела бизнес отелей Sokos Hotels… права на марку Sokos в сделку не вошли» (Castrén: «did not include any rights to
  use S Group trademarks»).
g1d7832e2 (Tchibo → «МВК»): покупатель «ООО «МВК» (Михаил Ковалевский)» текстом → профиль «МВК» (ИНН 7714486237:
  история участников «Чибо СНГ» в API-ФНС и saby.ru); «Как устроена сделка»: событие июля 2023 года (у «МВК» 100%)
  → в «Контекст»; «Цель сделки» «Уход немецкой Tchibo GmbH из России.» (без сказуемого) → «Немецкая Tchibo GmbH
  объявила об уходе из России.» (Retail.ru); «Финансы предмета»: + чистая прибыль 2020–2021 годов (Интерфакс);
  date_basis — нет → «registry» (14 июля 2022 года Tchibo вышла из участников по ЕГРЮЛ; в статьях только «в июле»).
g8fd370fb (L’Occitane): «Контекст»: + по ЕГРЮЛ в декабре 2023 года Шумов вышел, доля Коваленко — 54%.
gee7be9ef (IBS / Luxoft): «Контекст»: «IBS … уступила свой пакет DXC за $2 млрд» → $2 млрд — цена всей Luxoft
  (Сноб, AIN); «в 2024 году OFAC и BIS ограничились…» → «к маю 2024 года» (JD Supra: отчет DXC от 17 мая 2024 года,
  самораскрытие — август и ноябрь 2023 года).
g070084ad (Wärtsilä → Норцев): «Условия сделки»: объявление 21 июля 2022 года о завершении ухода (событие после
  закрытия) → в «Контекст».
g9a5a4ca9 (Equinor → «Роснефть»): date_basis — нет → «announcement» (25 мая 2022 года — день объявления Equinor о
  передаче долей; приемка: «этого дня нет ни в одном источнике», в Интерфаксе он только английским «May 25»). Сумма остается «Не раскрыта»: три отраслевых источника Reuters
  называют один евро (это уже в «Оценке»), но запись «€1» не проходит проверку формы суммы
  (review.sum_is_supported требует «млн/млрд»), а fact_edit_guard без нее правку не примет.
Заметки о реестре (checked.registry_owners) — у g3c3b789c, g1d7832e2, g8fd370fb, gee7be9ef, g070084ad; заметки
no_profile о продавце: «datanewton» → API-ФНС.

Поиск источников:
  g9a5a4ca9 — interfax.com, equinor ×2, kommersant, devdiscourse (Reuters) открыты.
  g5192332c — equinor.com, interfax.com ×2, kommersant 5448063, interfax.ru открыты; neftegaz.ru — страница-заглушка
    (urllib, WebFetch), факт о распоряжении № 2034-р остается (Интерфакс 81651 подтверждает само распоряжение);
    fns_owners.py --find «Зарубежнефть» → 7701350084, saby.ru/profile/7701350084.
  g3c3b789c — dp.ru, comnews, tourdom, kommersant 5459061, castren.fi открыты; WebSearch «Wone Hotels Palace Bridge»
    — ничего; fns_owners.py 7841338200.
  g1d7832e2 — kommersant, retail.ru, bfm.ru, interfax.com открыты; fns_owners.py 7710502329 и 7714486237,
    saby.ru/profile/7714486237.
  g8fd370fb — vedomosti, adindex, retail.ru, new-retail открыты; rbc.ru — пустая страница (urllib), его факты
    (рассрочка, онлайн-продажи) остаются: retail.ru и New Retail пересказывают ту же статью РБК; fns_owners.py
    7707591760.
  gee7be9ef — interfax.com, habr, dxc.com, ain.ua, snob, jdsupra, cnews открыты; fns_owners.py 7713605227 и
    7713127154, saby.ru/profile/7713127154 (ООО «ИБС» = ООО «Информационные бизнес системы»).
  g070084ad — dp.ru, wartsila.com, portnews открыты; fns_owners.py 7841339690.
  g1f402dc5 — wnhub ×2, shazoo ×2 открыты.
  g75283fd4 — tmn.aif.ru открыт; ura.news — заглушка.
  g6e759772 — ura.news — заглушка; WebSearch ×2 («Пятый элемент» Тюмень продажа) — нет.

Запуск: REVIEW_ONLY=reread_2026_12_07_a python3 pipeline/ingest/review.py [--write]
        python3 pipeline/ingest/fixes/reread_2026_12_07_a.py [--write]          (разовая часть, ПОСЛЕ review.py)
"""

# --- адреса
U_EQ_RUSSIA = 'https://www.equinor.com/where-we-are/russia'
U_EQ_0902 = 'https://www.equinor.com/news/20220902-completes-exit-process-from-russia'
U_IFX_ZN = 'https://www.interfax.ru/business/1024795'
U_FNS_ZN = 'https://api-fns.ru/api/egr?req=7701350084'
U_CASTREN = 'https://www.castren.fi/cases/cases-2022/sok2/'
U_COMNEWS = 'https://www.comnews.ru/content/220878/2022-06-23/2022-w25/gruppa-kompaniy-awara-it-popolnilas-setyu-oteley'
U_K_TCHIBO = 'https://www.kommersant.ru/doc/5504485'
U_FNS_MVK = 'https://api-fns.ru/api/egr?req=7714486237'

# --- цитаты (дословно из сохраненных текстов и выдачи API-ФНС)
Q_EQ_DONE = ('2 September 2022: Equinor can now confirm that the full exit from Kharyaga has also been completed.')
Q_EQ_JV = ('25 May 2022: The exit from all Joint Ventures has been completed in accordance with Norwegian and EU '
           'sanctions legislation related to Russia')
Q_FNS_TCHIBO = ('ЕГРЮЛ (API-ФНС), ООО "ЧИБО СНГ", ИНН 7710502329: 2022-07-05 | было: ЧИБО ГМБХ 100% | стало: ООО "МВК" '
                '(ИНН 7714486237) 78%; ЧИБО ГМБХ 22% … 2022-07-14 | было: ООО "МВК" (ИНН 7714486237) 78%; ЧИБО ГМБХ 22% | '
                'стало: ООО "ЧИБО СНГ" (ИНН 7710502329) 22%')
U_FNS_TCHIBO = 'https://projectcompass.ru/api/companies/g7596e45b/fns'
Q_ZN = ('"Зарубежнефть" контролирует 90% долей в соглашении: 70% напрямую (после того, как в 2022 году ей были '
        'переданы доли Equinor и TotalEnergies в 30% и 20% соответственно - ИФ) … ЕГРЮЛ (API-ФНС): АО "ЗАРУБЕЖНЕФТЬ" | '
        'ИНН 7701350084 | ОГРН 1047708046870 | регистрация 2004-10-22')
Q_CASTREN = ('We advised Suomen Osuuskauppojen Keskuskunta when it sold the company responsible for St Petersburg Sokos '
             'Hotels business to the Russian investors Alexander Ermakov and Yury Shumakovare.')
Q_MVK = ('Новым собственником бизнеса стало ООО «МВК» гендиректора «Чибо СНГ» Михаила Ковалевского, доля «МВК» в залоге '
         'у Tchibo GmbH. … ЕГРЮЛ (API-ФНС), ООО "ЧИБО СНГ", ИНН 7710502329: 2022-07-05 | было: ЧИБО ГМБХ 100% | стало: '
         'ООО "МВК" (ИНН 7714486237) 78%; ЧИБО ГМБХ 22% … ООО "МВК", ИНН 7714486237, ОГРН 1227700315237, Действующее')

FIXES = [
    # ---------------- g5192332c — день карточки: объявление Equinor о завершении выхода
    {'id': 'g5192332c', 'field': 'date_basis', 'old': None, 'new': 'announcement',
     'quote': Q_EQ_DONE, 'url': U_EQ_RUSSIA,
     'why': 'вычитка 7 декабря 2026 (подсказка досье: дата похожа на день статьи): дня закрытия источники не '
            'называют; 2 сентября 2022 года Equinor объявила, что выход из Харьяги завершен'},
    {'id': 'g9a5a4ca9', 'field': 'date_basis', 'old': None, 'new': 'announcement',
     'quote': Q_EQ_JV, 'url': U_EQ_RUSSIA,
     'why': 'вычитка 7 декабря 2026 (находка date_not_in_source): 25 мая 2022 года — день объявления Equinor, что '
            'доли в четырех СП переданы «Роснефти»; день подписания или регистрации источники не называют'},
    {'id': 'g5192332c', 'field': 'src', 'old': None, 'new': ['Equinor', U_EQ_RUSSIA],
     'quote': Q_EQ_DONE, 'url': U_EQ_RUSSIA,
     'why': 'вычитка 7 декабря 2026: хронология выхода Equinor с датой объявления о завершении выхода из Харьяги'},
]


# Разовая часть: проза, стороны (с fact_log), профили покупателей, консультант, заметки о реестре.
#     python3 pipeline/ingest/fixes/reread_2026_12_07_a.py [--write]
ONEOFF_BY, ONEOFF_DAY = 'reread_2026_12_07_a_oneoff', '2026-12-07'

# (карточка, поле, было, стало) — замена куска прозы
REPLACE = (
    ('g5192332c', 'extra',
     'В мае 2025 года правительство одобрило соглашение с Вьетнамом:',
     'В мае 2025 года правительство одобрило проект соглашения с Вьетнамом:'),
    ('g3c3b789c', 'eco.rationale',
     'Финская S Group в марте 2022 года объявила об уходе из России и начала искать покупателей.',
     'Покупатели объясняют сделку прежде всего диверсификацией своих вложений: они ждут роста спроса на гостиницы '
     'внутри страны и туристов из дружественных стран, а гостиничный бизнес считают одним из главных рынков для '
     'своей ИТ-компании WONE IT. Финская S Group в марте 2022 года объявила об уходе из России и начала искать '
     'покупателей.'),
    ('g3c3b789c', 'eco.context',
     ' Сейчас отели работают под маркой Wone Hotels.',
     ''),
    ('g1d7832e2', 'law.struct',
     ' перешли самому ООО «Чибо СНГ», а в июле 2023 года у «МВК» стало 100%.',
     ' перешли самому ООО «Чибо СНГ».'),
    ('g1d7832e2', 'eco.context',
     'позже ею стала Tibio.',
     'позже ею стала Tibio. В июле 2023 года 22%, числившиеся за самим обществом, перешли к «МВК», и у него стало '
     '100% долей.'),
    ('g1d7832e2', 'eco.rationale',
     'Уход немецкой Tchibo GmbH из России.',
     'Немецкая Tchibo GmbH объявила об уходе из России.'),
    ('g1d7832e2', 'eco.target_fin',
     'больше 70% продаж в 2020 году дала продукция местного производства.',
     'больше 70% продаж в 2020 году дала продукция местного производства. Чистая прибыль за 2021 год — 103,6 млн ₽ '
     'против 119,9 млн ₽ годом ранее.'),
    ('g8fd370fb', 'eco.context',
     'может сохранить влияние прежнего владельца.',
     'может сохранить влияние прежнего владельца. По ЕГРЮЛ, в декабре 2023 года Алексей Шумов вышел из числа '
     'участников, и доля Ростислава Коваленко выросла до 54%.'),
    ('gee7be9ef', 'eco.context',
     'уступила свой пакет американской DXC Technology за $2 млрд;',
     'продала свой пакет американской DXC Technology, которая купила всю Luxoft примерно за $2 млрд;'),
    ('gee7be9ef', 'eco.context',
     'в 2024 году OFAC и Бюро промышленности',
     'к маю 2024 года OFAC и Бюро промышленности'),
    ('g070084ad', 'law.terms',
     '; о полном уходе из России Wärtsilä объявила 21 июля 2022 года.',
     '.'),
    ('g070084ad', 'eco.context',
     'и закрыла петербургский офис Wärtsilä Digital Technologies.',
     'и закрыла петербургский офис Wärtsilä Digital Technologies. О завершении ухода из России компания объявила '
     '21 июля 2022 года.'),
)

# Факты: (карточка, поле, было, стало, цитата, адрес).
FACTS = (
    ('g5192332c', 'buyer_name', 'АО «Зарубежнефть»', None, Q_ZN, U_IFX_ZN),
    ('g1d7832e2', 'buyer_name', 'ООО «МВК» (Михаил Ковалевский)', None, Q_MVK, U_K_TCHIBO),
    ('g1d7832e2', 'date_basis', None, 'registry', Q_FNS_TCHIBO, U_FNS_TCHIBO),
    ('g3c3b789c', 'law.adv',
     [['Стороны сделки', 'Не раскрывались', 'Юридические консультанты в публичных источниках не раскрывались']],
     [['Юридический консультант продавца (SOK)', 'Castrén & Snellman',
       'Продажа компании, которая вела петербургский бизнес Sokos Hotels, Александру Ермакову и Юрию Шумакову. '
       'Источник: castren.fi']],
     Q_CASTREN, U_CASTREN),
)
LOGGED = ('buyer_name', 'law.adv', 'buyer', 'date_basis')

# Профили покупателя: (карточка, роль, ключ для id, профиль, цитата, адрес, причина для реестра ИНН)
PROFILES = (
    ('g5192332c', 'buyer', 'Зарубежнефть 7701350084', {
        'name': 'Зарубежнефть', 'ind': 'Нефть и газ',
        'desc': ('Государственная нефтегазовая компания. Через дочернюю «Зарубежнефть — Добыча Харьяга» — оператор '
                 'Харьягинского СРП в Ненецком автономном округе; крупнейший российский актив — «Русвьетпетро» (51%).'),
        'kpi': [], 'inn': '7701350084', 'legal_short': 'АО «Зарубежнефть»'},
     Q_ZN, U_FNS_ZN,
     'Вычитка g5192332c (2026-12-07): АО «Зарубежнефть», ОГРН 1047708046870, Москва: (1) API-ФНС (поиск по имени) — '
     'действующее АО с этим ИНН, зарегистрировано 22.10.2004 (правопреемник РВО «Зарубежнефть»); (2) saby.ru — те же '
     'ИНН и ОГРН, ОКВЭД 06.10.1 «Добыча нефти»; Коммерсантъ и Интерфакс — государственная нефтяная компания.'),
    ('g1d7832e2', 'buyer', 'МВК 7714486237', {
        'name': 'МВК', 'ind': 'Пищепром и напитки',
        'desc': ('Компания гендиректора «Чибо СНГ» Михаила Ковалевского; с июля 2022 года владеет ООО «Чибо СНГ», '
                 'бывшей российской дочерней компанией Tchibo.'),
        'kpi': [], 'inn': '7714486237', 'legal_short': 'ООО «МВК»'},
     Q_MVK, U_FNS_MVK,
     'Вычитка g1d7832e2 (2026-12-07): ООО «МВК», ОГРН 1227700315237, Москва, зарегистрировано 01.06.2022: (1) API-ФНС — '
     'участник ООО «Чибо СНГ» (78% с 05.07.2022, 100% с 14.07.2023), единственный участник МВК — Михаил Ковалевский; '
     '(2) saby.ru — те же ИНН и ОГРН, гендиректор Ковалевский.'),
)

# Описание профиля: (профиль, было, стало)
PROFILE_DESC = (
    ('g1a50dda8',
     'Петербургская гостиничная компания (ранее ООО «Сокотель»), владелец товарных знаков Sokos Hotels в Петербурге; '
     'в 2022 году бизнес отелей Sokos перешел к Александру Ермакову и Юрию Шумакову.',
     'Петербургская гостиничная компания, бывшее ООО «Сокотель»: вела бизнес отелей Sokos Hotels в Петербурге. В 2022 '
     'году ее купили у финской S Group Александр Ермаков и Юрий Шумаков; права на марку Sokos в сделку не вошли.'),
)

NOTES = {
    'g5192332c': {'notes_reread_2026_12_07': (
        'Дата 2 сентября 2022 года — день объявления Equinor о завершении выхода из Харьяги (date_basis '
        'announcement); дня закрытия ни один источник не называет.')},
    'g3c3b789c': {
        'no_profile': {
            'seller': ('SOK Retail International Oy — финская компания группы S Group (SOK); по истории участников '
                       'ЕГРЮЛ (API-ФНС) владела 100% ООО «Сокотель» до 29.06.2022, российского юрлица-продавца нет.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «Ван Хотелс» (ИНН 7841338200, ранее ООО «Сокотель») по API-ФНС, 7 декабря '
            '2026 года: с 2013 года СОК Ритэйл Инт. Ою 100%; 29.06.2022 → Александр Ермаков 50% и Юрий Шумаков 50%; '
            '15.05.2026 доля Шумакова → Наталья Шумакова (после сделки). Продажа доли.')}},
    'g1d7832e2': {
        'no_profile': {
            'seller': ('Tchibo GmbH — немецкая компания, по истории участников ЕГРЮЛ (API-ФНС) владела 100% «Чибо СНГ» '
                       'напрямую; российского продавца нет.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «Чибо СНГ» (ИНН 7710502329) по API-ФНС, 7 декабря 2026 года: Tchibo GmbH '
            '100%; 05.07.2022 → ООО «МВК» 78%, Tchibo GmbH 22%; 14.07.2022 доля Tchibo (22%) → самому обществу; '
            '14.07.2023 → ООО «МВК» 100%. Продажа доли.')}},
    'g8fd370fb': {
        'no_profile': {
            'seller': ('L’Occitane International S.A. — люксембургская компания; по истории участников ЕГРЮЛ (API-ФНС) '
                       'владела 100% до 10.06.2022, российского продавца нет.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «Л’Окситан Рус» (ИНН 7707591760) по API-ФНС, 7 декабря 2026 года: с 2014 '
            'года L’Occitane International S.A. 100%; 10.06.2022 → Ростислав Коваленко 31%, Наталья Милехина, Ольга '
            'Сабирова, Алексей Шумов по 23%; 04.12.2023 Шумов вышел, Коваленко 54%. Продажа доли.')}},
    'gee7be9ef': {'checked': {'registry_owners': (
        'История участников ЕГРЮЛ ООО «ИБС Инфинисофт» (ИНН 7713605227, до мая 2022 года — ООО «Люксофт Профешнл») по '
        'API-ФНС, 7 декабря 2026 года: с 2012 года Luxoft International Company Limited 99% и Luxoft UK Limited 1% '
        '(запись 2019 года показывает только Luxoft UK — Интерфакс по ЕГРЮЛ называет передавшей 100% Luxoft '
        'International); 20.04.2022 → АО «ИБС ИТ Услуги» 99% и ООО «ИБС» (Информационные бизнес системы, ИНН '
        '7713127154) 1%; в мае 2024 года общество присоединено к другому. Продажа доли.')}},
    'g070084ad': {
        'no_profile': {
            'seller': ('Wärtsilä — финская группа; по истории участников ЕГРЮЛ (API-ФНС) 100% до 11.07.2022 '
                       'принадлежали АО «Вяртсиля Технолоджи» (иностранное юрлицо группы), российского продавца нет.'),
        },
        'checked': {'registry_owners': (
            'История участников ЕГРЮЛ ООО «В-Восток» (ИНН 7841339690, ранее ООО «Вяртсиля Восток») по API-ФНС, '
            '7 декабря 2026 года: с 2010 года АО «Вяртсиля Технолоджи» 100%; 11.07.2022 → Константин Норцев 100%. '
            'Продажа доли.')}},
}
DROP_NO_PROFILE = (('g5192332c', 'buyer'), ('g1d7832e2', 'buyer'))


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
            n += 1
    for cid, role, seed, prof, quote, url, _why in PROFILES:
        c = _card(data, cid)
        pid = _profile_id(data, seed, prof['inn'])
        if c.get(role) != pid:
            assert not c.get(role), (cid, role, c.get(role))
            data['companies'].setdefault(pid, dict(prof))
            c[role] = pid
            fact_edit_guard.log(c, role, pid, quote, url, ONEOFF_BY, ONEOFF_DAY)
            n += 1
    for pid, old, new in PROFILE_DESC:
        p = data['companies'][pid]
        if new not in p['desc']:
            assert p['desc'].count(old) == 1, (pid, p['desc'][:80])
            p['desc'] = p['desc'].replace(old, new)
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
    return [(_profile_id(data, seed, prof['inn']), prof['inn'], why)
            for _c, _r, seed, prof, _q, _u, why in PROFILES]


def _write_registry(data, root):
    import os
    import fns_registry
    have = fns_registry.by_company_id()
    rows = [r for r in _registry_rows(data) if r[0] not in have]
    if not rows:
        return 0
    path = os.path.join(root, 'pipeline', 'fns_registry.py')
    src = open(path, encoding='utf-8').read()
    block = '# Вычитка базы, партия 2026_12_07_a (pipeline/ingest/fixes/reread_2026_12_07_a.py).\nREGISTRY += [\n'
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
