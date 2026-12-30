# -*- coding: utf-8 -*-
"""Вычитка 26 декабря 2026, партия l1226a: правки, которые таблица FIXES не принимает (у полей уже есть записи
других партий — прежние отпечатки поглощаются `proofread.absorb_fixes`; дата и стороны по реестру; дописки к прозе;
заметки; источники). Было → стало и доказательства — докстрока pipeline/ingest/fixes/reread_2026_12_26_l1226a.py;
тексты статей — data/inbox/triage/sources_2026-12-26_l1226a.json; реестр — pipeline/fns_owners.py (26.12.2026, без
--write; текст выписок лежит в том же файле источников под адресом страницы реестра).

    python3 pipeline/archive/2026-12/reread_l1226a.py            # сухой прогон
    MASS_OK=reread python3 pipeline/archive/2026-12/reread_l1226a.py --write
"""

DAY = '2026-12-26'
BY = 'вычитка l1226a'
REG = 'https://projectcompass.ru/api/companies/%s/fns'

# ------------------------------------------------------------------ c51d0bb64 (ВТБ / доля в WB Банке)
# «Как устроена сделка» говорила о допэмиссии в будущем времени («проведет», «дала бы»), а 25.12.2026 она закончена:
# «Коммерсантъ» 25.12.2026 (doc/9224434, в src): «ВТБ в ходе допэмиссии разместил 4,3 млрд дополнительных акций по
# цене 87 руб. за бумагу. Так, банк по итогам SPO привлек в капитал 374,9 млрд руб. … Средства привлечены для
# финансирования сделки с группой Wildberries & Russ (RWB).» Потолок 547 млрд — «Ведомости» 12.11.2026 (в src).
C51_STRUCT_OLD = ('ВТБ войдет миноритарием в WB Банк и в остальной финтех и цифровые активы экосистемы RWB. Для этого '
                  'банк проведет допэмиссию собственных акций, при полном размещении она дала бы до 547 млрд ₽.')
C51_STRUCT_NEW = ('ВТБ войдет миноритарием в WB Банк и в остальной финтех и цифровые активы экосистемы RWB. Деньги на '
                  'сделку банк собрал допэмиссией собственных акций: в декабре 2026 года он разместил 4,3 млрд новых '
                  'акций по 87 ₽ и получил 374,9 млрд ₽, хотя при полном размещении мог получить до 547 млрд ₽.')
C51_Q = ('25.12.2026, 19:14 ВТБ в ходе допэмиссии разместил 4,3 млрд дополнительных акций по цене 87 руб. за бумагу. '
         'Так, банк по итогам SPO привлек в капитал 374,9 млрд руб. Это следует из сообщения кредитной организации на '
         'сайте раскрытия информации. Средства привлечены для финансирования сделки с группой Wildberries & Russ (RWB). '
         '|| При полном размещении ВТБ получил бы 547,46 млрд руб.')

# ------------------------------------------------------------------ g1f402dc5 (Embracer / российские студии Saber)
# Находка title_standard (держит отметку): у M&A без названного покупателя при известном продавце — «Z продал Y».
# WN Hub 14.03.2024: «Embracer Group продаст Beacon Interactive все студии, работающие под брендом Saber Interactive»
# … «Все российские сотрудники были переведены в новые структуры». Род — как в одобренном владельцем «Akzo Nobel
# продала свои активы в России» (20.12.2026).
G1F_TITLE_OLD = 'Российские сотрудники Saber Interactive перешли в компании местного руководства при уходе Embracer'
G1F_TITLE_NEW = 'Embracer Group продала российские студии Saber Interactive'
G1F_Q = ('Embracer Group продаст Beacon Interactive все студии, работающие под брендом Saber Interactive … в результате '
         'сделки Embracer Group окончательно прекратила работу на российском рынке. Все российские сотрудники были '
         'переведены в новые структуры, которые полностью принадлежат местному руководству и работают исключительно с '
         'Beacon Interactive.')
G1F_URL = 'https://wnhub.io/ru/news/investment/item-43085'
G1F_REG = ('ООО «Сабер интерактив СГС» (API-ФНС, fns_owners.py --find, 26.12.2026): ИНН 7802705343, ОГРН 1207800040315, '
           'зарегистрировано 18.03.2020, прекращено 08.07.2026 — дата ликвидации в «Контексте» подтверждена реестром.')

# ------------------------------------------------------------------ g93df6a58 (К+ / 50% группы «Комфорт»)
# Реестр (fns_owners.py 5032274250, 26.12.2026): «2026-11-18 | было: ООО "ЭГИДА" (ИНН 7708250804) 100% | стало: ООО
# "МЕЛФЕД" (ИНН 7715935774) 100%» — обе половины «Группы Комфорт» теперь у одного владельца, это сходится с «„К+“
# стала единственным владельцем» («Ведомости»). Datanewton для реестра не используется (владелец, 2.12.2026) —
# в src добавлена страница реестра на сайте (профиль АО «ВК Комфорт»); прежние адреса не сняты: они про эту сделку.
G93_STRUCT_TAIL = 'перешла от ООО «Западная региональная девелоперская компания» к ООО «Терра Винчи».'
G93_STRUCT_ADD = ' С 18 ноября 2026 года ООО «Терра Винчи» целиком принадлежит ООО «Мелфед».'
G93_Q = '2026-11-18 | было: ООО "ЭГИДА" (ИНН 7708250804) 100% | стало: ООО "МЕЛФЕД" (ИНН 7715935774) 100%'
G93_REG = ('Вычитка l1226a (26.12.2026, API-ФНС): ООО «Группа Комфорт» (ИНН 7708261098) — 50% ООО «Мелфед» (ИНН 7715935774, '
           '100% Ирина Мельникова) с 03.09.2018 и 50% ООО «Терра Винчи» (ИНН 5032274250) с 14.09.2026 вместо ООО '
           '«Западная РДК» (ИНН 5032274282, 100% Елена Лысенко); 18.11.2026 «Терра Винчи» целиком перешло к «Мелфеду». '
           'АО «ВК Комфорт» (ИНН 7706724054) — 100% у ООО «Группа Комфорт» с 10.09.2021. Связь «Западной РДК» с ФСК и '
           '«Мелфеда» с «К+» источники не называют — в схеме оставлены стороны из «Ведомостей» (вопрос владельцу).')

# ------------------------------------------------------------------ g0966b2e2 (менеджеры / ООО «Джонс Лэнг ЛаСаль»)
# Реестр (страница реестра профиля g7e554284 — то же юрлицо, ОГРН 1037739102279, в src): 17.05.2022 «Джонс Лэнг
# Ласаль Юропиен Холдингз Лимитед» (100%) вышла, вошли Бумагин 35%, Ефимов 35%, Казарян 15%, Белова 10%, Кротенков 5%.
# Покупатели — люди, вошедшие в реестр (docs/card_parties.md, «Покупатель и продавец в схеме — те, кто в реестре»):
# имена в buyer_name, «Менеджмент» в заголовке — пустая роль. Дата — день записи перехода в ЕГРЮЛ, а не публикация
# New Retail 30.05.2022 (docs/card_status_dates.md, «Дата — день события»).
G09_Q = ('"date":"2022-05-17","kind":"left","owner":{"key":"компания \\"джонс лэнг ласаль юропиен холдингз лимитед\\"" … '
         '"name":"Бумагин Евгений Валерьевич" … "share_percent":35.0 … "name":"Ефимов Алексей Сергеевич" … '
         '"share_percent":35.0 … "name":"Казарян Микаэл Нерсесович" … "share_percent":15.0 … "name":"Белова Екатерина '
         'Владимировна" … "share_percent":10.0 … "name":"Кротенков Игорь Андреевич" … "share_percent":5.0')
G09_URL = REG % 'g7e554284'
G09_BUYER = 'Алексей Ефимов, Евгений Бумагин, Микаэл Казарян, Екатерина Белова и Игорь Кротенков'
G09_DATE = '2022-05-17'
G09_TITLE_OLD = 'Менеджмент купил 100% «Джонс Лэнг ЛаСаль» у Jones Lang LaSalle'
G09_TITLE_NEW = 'Пять руководителей купили 100% «Джонс Лэнг ЛаСаль» у Jones Lang LaSalle'
G09_NOBUYER = ('покупатели — пятеро руководителей компании, физлица: по истории участников ЕГРЮЛ (API-ФНС, ОГРН '
               '1037739102279, запись 17.05.2022) доли получили Алексей Ефимов и Евгений Бумагин (по 35%), Микаэл Казарян '
               '(15%), Екатерина Белова (10%) и Игорь Кротенков (5%); людям профили не заводятся, имена — текстом '
               '(вычитка l1226a)')
G09_REG = ('История участников ЕГРЮЛ ООО «Айбиси Реал Эстейт» (бывшее ООО «Джонс Лэнг ЛаСаль», ИНН 7710257780, ОГРН '
           '1037739102279; страница реестра профиля g7e554284), 26.12.2026: 17.05.2022 Jones Lang LaSalle European '
           'Holdings Limited (100%) вышла, доли получили Ефимов и Бумагин по 35%, Казарян 15%, Белова 10%, Кротенков 5%; '
           'это продажа доли участником, капитал не менялся (115 680 руб.). Дата карточки — по этой записи.')

# ------------------------------------------------------------------ gddbebff2 (Akzo Nobel / российские общества)
# Покупатель не назван ни в одном источнике; юридический консультант продавца («Меллинг, Войтишкин и Партнеры»,
# t.me/mvplegal/893, в src): «…в сделке по продаже трех российских производственных компаний … российскому инвестору».
GDD_STRUCT_TAIL = '(5 935 обыкновенных акций).'
GDD_STRUCT_ADD = (' Покупателя Akzo Nobel не назвала; ее юридический консультант называет его только российским '
                  'инвестором.')
GDD_Q = ('«Меллинг, Войтишкин и Партнеры» выступила консультантом AkzoNobel, мирового лидера в производстве '
         'лакокрасочных материалов и покрытий, в сделке по продаже трех российских производственных компаний – ООО '
         '«Акзо Нобель Лакокраска», ЗАО «Акзо Нобель Декор» и ООО «Акзо Нобель Коутингс» – российскому инвестору.')
GDD_REG_ADD = (' Вычитка l1226a (26.12.2026, API-ФНС): ООО «Акзо Нобель Коутингс» (ИНН 4825041742) — по-прежнему Akzo '
               'Nobel Coatings International B.V. 99,9375% и Panter B.V. 0,062461%, ООО «Акзо Нобель Лакокраска» (ИНН '
               '5034019048) — 99,61% и 0,39%; смены участников в реестре еще нет.')

# ------------------------------------------------------------------ ga900e320 («Глоракс» / выкуп у несогласных)
# Общая сумма раскрыта компанией: Smart-Lab, лента «Глоракса» (в src, сообщение компании): «GloraX выкупил 6 669 190
# собственных акций на общую сумму 297,2 млн руб. в соответствии с законом «Об акционерных обществах». Подробности
# раскрыли в сообщении о существенном факте» (6 669 190 × 44,57 = 297,24 млн — сходится). Фраза «Общая сумма выкупа не
# раскрывалась» в «Оценке» снимается. Там же: «В связи с установленным законом ограничением в 10% стоимости чистых
# активов общества требования были удовлетворены пропорционально» — дописка к «Условиям сделки». Продавец начинался со
# строчной буквы (форма, не факт).
GA9_SUM = '297,2 млн ₽'
GA9_Q = ('GloraX выкупил 6 669 190 собственных акций на общую сумму 297,2 млн руб. в соответствии с законом «Об '
         'акционерных обществах».')
GA9_URL = 'https://smart-lab.ru/forum/GLRX'
GA9_VAL_OLD_TAIL = ' Общая сумма выкупа не раскрывалась.'
GA9_TERMS_OLD = 'По закону на такой выкуп общество может направить не больше 10% стоимости чистых активов.'
GA9_TERMS_NEW = ('По закону на такой выкуп общество может направить не больше 10% стоимости чистых активов, поэтому '
                 'требования акционеров «Глоракс» удовлетворил пропорционально.')
GA9_TERMS_Q = ('В связи с установленным законом ограничением в 10% стоимости чистых активов общества требования были '
               'удовлетворены пропорционально.')
# «Цель сделки» повторяла 10 слов сообщения подряд (находка verbatim:eco.rationale) — пересказ тем же смыслом.
GA9_RAT_OLD = ('«Глоракс» был обязан выкупить акции у тех акционеров, которые голосовали против реорганизации или не '
               'участвовали в голосовании и потребовали выкупа.')
GA9_RAT_NEW = ('Выкуп для «Глоракса» был обязательным: закон дает такое право акционерам, которые не поддержали '
               'реорганизацию на собрании, и компания должна исполнить их требования.')
GA9_RAT_Q = ('Акционеры, голосовавшие против реорганизации или не участвовавшие в голосовании, получили право '
             'потребовать выкупа акций.')
GA9_SELLER_OLD = 'акционеры, не согласные с реорганизацией'
GA9_SELLER_NEW = 'Акционеры, не согласные с реорганизацией'

# ------------------------------------------------------------------ g5a866fd1, g05c1fb62: «Предмет сделки» со строчной
CAPS = {'g5a866fd1': ('доля в БКС', 'Доля в БКС'), 'g05c1fb62': ('акции ВТБ', 'Акции ВТБ')}

# ------------------------------------------------------------------ g4803e120 (покупатель «Инвитро»)
# В схеме покупателем стояло ООО «МС Груп», а по ЕГРЮЛ (fns_owners.py 7730525476, 26.12.2026) 99,9% «МС Груп»
# до 20.07.2023 принадлежали самому продавцу: «2023-06-14 | было: КОМПАНИЯ "ИНВИТРО ХОЛДИНГ ЛИМИТЕД" 100% … | стало:
# КОМПАНИЯ "ИНВИТРО ХОЛДИНГ ЛИМИТЕД" 99,9%; ООО "МЕДБИОФИНАНС" (ИНН 7710884371) 0,1%» и «2023-07-20 | было: КОМПАНИЯ
# "ИНВИТРО ХОЛДИНГ ЛИМИТЕД" 99,9%; ООО "МЕДБИОФИНАНС" (ИНН 7710884371) 0,1% | стало: КОМПАНИЯ "АР-ЭМ ИНВЕСТМЕНТС -
# ФЗКО" (ИНН 9909641720) 99,9%». Переход 100% ООО «Инвитро» к «МС Груп» 03.07.2023 — перекладка внутри группы
# продавца; сделка — 20.07.2023 (дата карточки), когда 99,9% «МС Груп» получила «Ар-Эм Инвестментс — ФЗКО»; Vademecum
# 20.07.2023: «Сейчас 100% компании принадлежит ООО «МС Груп», 99,9% долей которого принадлежит «Инвитро Холдинг
# Лимитед»». Покупатель в схеме — по реестру на дату сделки (docs/card_parties.md, «Покупатель и продавец в схеме — те,
# кто в реестре»); Роман Мирончик — в «Как устроена сделка», как и было. Предмет — 99,9% «МС Груп», владельца 100%
# «Инвитро». ООО «РМ Инвестментс» (fns_owners.py 7707488603): «2023-07-03 | было: Мирончик Роман Борисович (ИНН
# 773392788565) 100% | стало: АО "ХОЛДИНГОВАЯ КОМПАНИЯ ИНВИТРО" (ИНН 9707001816) 100%».
G48_URL = REG % 'g14fd865a'
G48_Q = ('2023-07-20 | было: КОМПАНИЯ "ИНВИТРО ХОЛДИНГ ЛИМИТЕД" 99,9%; ООО "МЕДБИОФИНАНС" (ИНН 7710884371) 0,1% | '
         'стало: КОМПАНИЯ "АР-ЭМ ИНВЕСТМЕНТС - ФЗКО" (ИНН 9909641720) 99,9%')
G48_BUYER_OLD = 'g14fd865a'
G48_BUYER = '«Ар-Эм Инвестментс — ФЗКО»'
G48_TITLE_OLD = 'ООО «МС Груп» купило сеть лабораторий «Инвитро»'
G48_TITLE_NEW = 'Компания «Ар-Эм Инвестментс» купила сеть лабораторий «Инвитро»'
G48_SHARE_OLD = '100% долей в ООО «Инвитро»'
G48_SHARE_NEW = '99,9% долей в ООО «МС Груп» — владельце 100% ООО «Инвитро»'
G48_SHARE_Q = (G48_Q + ' … Сейчас 100% компании принадлежит ООО «МС Груп», 99,9% долей которого принадлежит «Инвитро '
               'Холдинг Лимитед»')
G48_STRUCT_TAIL = 'и стал его гендиректором и бенефициаром.'
G48_STRUCT_ADD = ' ООО «РМ Инвестментс» с 3 июля 2023 года целиком принадлежит этому АО.'
G48_STRUCT_Q = ('2023-07-03 | было: Мирончик Роман Борисович (ИНН 773392788565) 100% | стало: АО "ХОЛДИНГОВАЯ КОМПАНИЯ '
                'ИНВИТРО" (ИНН 9707001816) 100%')
G48_NOBUYER = ('«Ар-Эм Инвестментс — ФЗКО» — иностранная компания (ИНН 9909641720 в ЕГРЮЛ «МС Груп»; в нашем API-ФНС '
               'как российское общество не находится), участвует только в этой сделке — профиль не заводили; '
               'бенефициар по источникам — Роман Мирончик (вычитка l1226a)')
G48_REG = ('История участников ЕГРЮЛ (API-ФНС, fns_owners.py, 26.12.2026). ООО «Инвитро» (ИНН 7710294238): 03.07.2023 '
           '100% перешли от «Инвитро Холдинг Лимитед» к ООО «МС Груп» (ИНН 7730525476). ООО «МС Груп»: с 14.06.2023 — '
           '«Инвитро Холдинг Лимитед» 99,9% и ООО «Медбиофинанс» 0,1%; 20.07.2023 99,9% получила «Ар-Эм Инвестментс — '
           'ФЗКО» (ИНН 9909641720), 03.08.2023 — ООО «РМ Инвестментс» (ИНН 7707488603, с 03.07.2023 — 100% АО '
           '«Холдинговая компания «Инвитро»», до того — Роман Мирончик). Значит, 03.07.2023 — перекладка внутри группы '
           'продавца, сделка — 20.07.2023: покупатель в схеме — «Ар-Эм Инвестментс — ФЗКО», а не «МС Груп». '
           'party_registry_audit.py по истории ООО «Инвитро» назовет «МС Груп» — это ложная находка, ответ здесь.')


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _note(c, key, text, kind='checked'):
    box = c.setdefault('accepted_notes', {}).setdefault(kind, {})
    if box.get(key) == text:
        return 0
    box[key] = text
    return 1


def _check_prose(field, new, quote):
    import prose_gate
    bad = prose_gate.prose_problems(new, quote, field)
    assert not bad, (field, bad)


def _apply(data):
    import fact_edit_guard
    import proofread
    n = 0

    # c51d0bb64
    c = _card(data, 'c51d0bb64')
    if c['law']['struct'] != C51_STRUCT_NEW:
        assert c['law']['struct'] == C51_STRUCT_OLD, c['law']['struct']
        c['law']['struct'] = C51_STRUCT_NEW
        proofread.absorb_fixes(c, {'law.struct'})
        n += 1

    # g1f402dc5
    c = _card(data, 'g1f402dc5')
    if c['title'] != G1F_TITLE_NEW:
        assert c['title'] == G1F_TITLE_OLD, c['title']
        c['title'] = G1F_TITLE_NEW
        fact_edit_guard.log(c, 'title', G1F_TITLE_NEW, G1F_Q, G1F_URL, BY, DAY)
        proofread.absorb_fixes(c, {'title'})
        n += 1
    n += _note(c, 'registry_owners', G1F_REG)

    # g93df6a58
    c = _card(data, 'g93df6a58')
    if G93_STRUCT_ADD.strip() not in c['law']['struct']:
        assert c['law']['struct'].endswith(G93_STRUCT_TAIL), c['law']['struct']
        c['law']['struct'] += G93_STRUCT_ADD
        proofread.absorb_fixes(c, {'law.struct'})
        n += 1
    if REG % 'g54ecc168' not in [u for _l, u in c['src']]:
        c['src'].append(['ЕГРЮЛ (API-ФНС)', REG % 'g54ecc168'])
        n += 1
    n += _note(c, 'registry_owners', G93_REG)

    # g0966b2e2
    c = _card(data, 'g0966b2e2')
    if c.get('buyer_name') != G09_BUYER:
        assert not c.get('buyer') and not c.get('buyer_name')
        c['buyer_name'] = G09_BUYER
        fact_edit_guard.log(c, 'buyer_name', G09_BUYER, G09_Q, G09_URL, BY, DAY)
        c.setdefault('party_evidence', {})['buyer'] = [{
            'field': 'buyer_name', 'method': 'registry', 'url': G09_URL, 'value': G09_BUYER}]
        proofread.absorb_fixes(c, {'buyer_name'})
        n += 1
    if c['date'] != G09_DATE:
        assert c['date'] == '2022-05-30' and c['events'][0]['date'] == '2022-05-30' and not c.get('date_basis')
        c['date'] = G09_DATE
        c['events'][0]['date'] = G09_DATE
        c['date_basis'] = 'registry'
        fact_edit_guard.log(c, 'date', G09_DATE, G09_Q, G09_URL, BY, DAY)
        proofread.absorb_fixes(c, {'date'})
        n += 1
    if c['title'] != G09_TITLE_NEW:
        assert c['title'] == G09_TITLE_OLD, c['title']
        c['title'] = G09_TITLE_NEW
        fact_edit_guard.log(c, 'title', G09_TITLE_NEW, G09_Q, G09_URL, BY, DAY)
        proofread.absorb_fixes(c, {'title'})
        n += 1
    n += _note(c, 'buyer', G09_NOBUYER, 'no_profile')
    n += _note(c, 'registry_owners', G09_REG)

    # gddbebff2
    c = _card(data, 'gddbebff2')
    if GDD_STRUCT_ADD.strip() not in c['law']['struct']:
        assert c['law']['struct'].count(GDD_STRUCT_TAIL) == 1, c['law']['struct']
        c['law']['struct'] = c['law']['struct'].replace(GDD_STRUCT_TAIL, GDD_STRUCT_TAIL + GDD_STRUCT_ADD, 1)
        proofread.absorb_fixes(c, {'law.struct'})
        n += 1
    reg = (c.get('accepted_notes') or {}).get('checked', {}).get('registry_owners') or ''
    if GDD_REG_ADD.strip() not in reg:
        n += _note(c, 'registry_owners', (reg + GDD_REG_ADD).strip())

    # ga900e320
    c = _card(data, 'ga900e320')
    if c.get('sum') != GA9_SUM:
        assert c.get('sum') is None and c['eco']['sum'] == '—', (c.get('sum'), c['eco']['sum'])
        c['sum'] = c['eco']['sum'] = GA9_SUM
        for f in ('sum', 'eco.sum'):
            fact_edit_guard.log(c, f, GA9_SUM, GA9_Q, GA9_URL, BY, DAY)
        proofread.absorb_fixes(c, {'sum', 'eco.sum'})
        n += 1
    if c['eco']['val'].endswith(GA9_VAL_OLD_TAIL):
        c['eco']['val'] = c['eco']['val'][:-len(GA9_VAL_OLD_TAIL)]
        proofread.absorb_fixes(c, {'eco.val'})
        n += 1
    if c['law']['terms'] != GA9_TERMS_NEW:
        assert c['law']['terms'] == GA9_TERMS_OLD, c['law']['terms']
        c['law']['terms'] = GA9_TERMS_NEW
        proofread.absorb_fixes(c, {'law.terms'})
        n += 1
    if c['eco']['rationale'] != GA9_RAT_NEW:
        assert c['eco']['rationale'] == GA9_RAT_OLD, c['eco']['rationale']
        c['eco']['rationale'] = GA9_RAT_NEW
        proofread.absorb_fixes(c, {'eco.rationale'})
        n += 1
    if c['seller'] != GA9_SELLER_NEW:
        assert c['seller'] == GA9_SELLER_OLD, c['seller']
        c['seller'] = GA9_SELLER_NEW
        proofread.absorb_fixes(c, {'seller'})
        n += 1

    # заглавная буква «Предмета сделки»
    for cid, (old, new) in CAPS.items():
        c = _card(data, cid)
        if c['asset'] != new:
            assert c['asset'] == old, c['asset']
            c['asset'] = new
            proofread.absorb_fixes(c, {'asset'})
            n += 1

    # g4803e120
    c = _card(data, 'g4803e120')
    if c.get('buyer_name') != G48_BUYER:
        assert c.get('buyer') == G48_BUYER_OLD and not c.get('buyer_name'), (c.get('buyer'), c.get('buyer_name'))
        c['buyer'] = None
        c['buyer_name'] = G48_BUYER
        fact_edit_guard.log(c, 'buyer', None, G48_Q, G48_URL, BY, DAY)
        fact_edit_guard.log(c, 'buyer_name', G48_BUYER, G48_Q, G48_URL, BY, DAY)
        c.setdefault('party_evidence', {})['buyer'] = [{
            'field': 'buyer_name', 'method': 'registry', 'url': G48_URL, 'value': G48_BUYER}]
        proofread.absorb_fixes(c, {'buyer', 'buyer_name'})
        n += 1
    if c['title'] != G48_TITLE_NEW:
        assert c['title'] == G48_TITLE_OLD, c['title']
        c['title'] = G48_TITLE_NEW
        fact_edit_guard.log(c, 'title', G48_TITLE_NEW, G48_Q, G48_URL, BY, DAY)
        proofread.absorb_fixes(c, {'title'})
        n += 1
    if c['eco']['share'] != G48_SHARE_NEW:
        assert c['eco']['share'] == G48_SHARE_OLD, c['eco']['share']
        c['eco']['share'] = G48_SHARE_NEW
        fact_edit_guard.log(c, 'eco.share', G48_SHARE_NEW, G48_SHARE_Q, G48_URL, BY, DAY)
        proofread.absorb_fixes(c, {'eco.share'})
        n += 1
    if G48_STRUCT_ADD.strip() not in c['law']['struct']:
        assert c['law']['struct'].endswith(G48_STRUCT_TAIL), c['law']['struct']
        c['law']['struct'] += G48_STRUCT_ADD
        proofread.absorb_fixes(c, {'law.struct'})
        n += 1
    n += _note(c, 'buyer', G48_NOBUYER, 'no_profile')
    n += _note(c, 'registry_owners', G48_REG)
    if G48_URL not in [u for _l, u in c['src']]:
        c['src'].append(['ЕГРЮЛ (API-ФНС)', G48_URL])
        n += 1
    return n


def _prose_checks():
    """Новые и переписанные фразы — через проверки записи review.py (prose_gate): дословность, числа вне цитат,
    пометки об источнике, правила text_rules."""
    _check_prose('law.struct', C51_STRUCT_NEW, C51_Q + ' 547 млрд ₽')
    _check_prose('law.struct', G93_STRUCT_ADD.strip(), G93_Q + ' 18 ноября 2026')
    _check_prose('law.struct', GDD_STRUCT_ADD.strip(), GDD_Q)
    _check_prose('law.terms', GA9_TERMS_NEW, GA9_TERMS_Q)
    _check_prose('eco.rationale', GA9_RAT_NEW, GA9_RAT_Q)
    _check_prose('law.struct', G48_STRUCT_ADD.strip(), G48_STRUCT_Q + ' 3 июля 2023')


def _archive_record(root, write):
    """Запись 14.11.2026 (fixes_archive/2026-11.json, партия g0966b2e2_jll_ibc_2026_11_14) снимала buyer_name «до
    названных имен»: тогда список покупателей не нашли. Реестр его дает, и та же запись получает итоговое значение
    (docs/card_editing.md, «Снимаете текст, который поставила запись, — правьте ту же запись»): у снятия (new=None)
    нет отпечатка для proofread_absorbed, а вторая запись на поле запрещена (test_no_duplicate_fix_for_one_field)."""
    import json
    import os
    path = os.path.join(root, 'pipeline', 'ingest', 'fixes_archive', '2026-11.json')
    raw = open(path, encoding='utf-8').read()
    arc = json.loads(raw)
    rec = [r for r in arc['files']['g0966b2e2_jll_ibc_2026_11_14']['fixes']
           if r['id'] == 'g0966b2e2' and r['field'] == 'buyer_name']
    assert len(rec) == 1, rec
    rec = rec[0]
    if rec['new'] == G09_BUYER:
        return 0
    assert rec['new'] is None and rec['old'] == '(IBC Real Estate)', rec
    if write:
        rec['new'] = G09_BUYER
        rec['quote'] = G09_Q
        rec['why'] += ('. Вычитка l1226a (26.12.2026): имена — по истории участников ЕГРЮЛ (запись 17.05.2022, '
                       'страница реестра профиля g7e554284).')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(arc, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    return 1


def main(write):
    import json
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, 'pipeline'))
    sys.path.insert(0, os.path.join(root, 'pipeline', 'ingest'))
    import fact_edit_guard
    import mass_edit_guard
    _prose_checks()
    path = os.path.join(root, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = _apply(data)
    a = _archive_record(root, False)
    if not n and not a:
        print('Уже применено.')
        return 0
    mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
    bad = fact_edit_guard.unbacked(old, data)
    assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок карточек, записей архива FIXES: %d. Запись — с ключом --write.' % (n, a))
        return 0
    fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
    fresh = json.loads(fresh_raw)
    _apply(fresh)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    _archive_record(root, True)
    print('ЗАПИСАНО: %d правок карточек, записей архива FIXES: %d.' % (n, a))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
