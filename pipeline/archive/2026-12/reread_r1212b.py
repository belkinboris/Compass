# -*- coding: utf-8 -*-
"""Вычитка 12 декабря 2026, партия r1212b (тексты статей — data/inbox/triage/sources_2026-12-12_r1212b.json;
истории участников — pipeline/fns_owners.py <ИНН>, без --write; цитаты реестра — строки его вывода).

Десять карточек досье, все «изменены после проверки». Все адреса src открыты 12 декабря 2026 года (urllib с
обычным браузерным User-Agent; Telegram — через embed), кроме: rbc.ru (пустой ответ скрипту, открыт WebFetch —
пересказ совпал с Коммерсантом и Ведомостями), advancecapital.ru/sdelki (сброс соединения у скрипта, открыт
WebFetch: «Продажа медиа-портала Пикабу стратегическому инвестору… Финансовый консультант продавца») и
datanewton.ru у geb51344d, gacef0a9d, g0a1f1895 (с 2 декабря 2026 не используется; та же история участников
взята из API-ФНС, pipeline/fns_owners.py).

Было → стало:
g8bfb96cd («Р-Инвестиции» / Sloplast): «Команда сделки»: АЛРУД — «Юридический консультант (сторона не
  названа)» → «Юридический консультант продавца (Дмитрий Зайцев)» (alrud.com: «ALRUD represented the interests
  of the seller»); профилю Sloplast — ИНН 7806325913 (ООО «ЗСП»: 23.05.2024 100% от Дмитрия Зайцева к ООО
  «Перспектива», как в Коммерсанте по СПАРК).
gd0ec0056 («Медисорб» / «Кинетик-фарм»): «Как устроена сделка»: «Доли записаны на структуру АО «Медисорб
  групп»» → «По ЕГРЮЛ, 80% получило ООО «МС Групп», которое управляет АО «Медисорб»» (реестр: ООО «МС Групп»,
  ИНН 5903088950; Коммерсантъ: «АО «Медисорб»… управляется «МС Групп»»); смена гендиректора в июне 2025 года
  (позже сделки) — из «Как устроена сделка» в «Контекст»; профилю «Кинетик-фарм» — ИНН 5044117911.
g171d1324 («ФК Менеджмент» / DLL): «Контекст»: «По словам консультанта покупателей, после выкупа менеджмент
  рассчитывает сохранить команду…» (мнение консультанта выдано за план менеджмента) → «Партнер Advance Capital
  Максим Урьяш считает, что переход бизнеса к менеджменту позволит…».
g627ecd3f («Евразия-Логистика» / ТЗТ и ТСРЗ): дата «2024-07-25» → «2024-07-24» (ЕГРЮЛ: доли «Рэвард Инвест»
  90,5927% в ООО «ТЗТ» и ООО «ТСРЗ» перешли к ООО «ЕВЛ» 24.07.2024), основание даты — реестр, дата этапа — так
  же; заметка о продавце — с историей участников API-ФНС.
Профили (pipeline/fns_registry.py, confirmed по истории участников API-ФНС и статьям): «Пикабу» 9701123060,
  «Альтаир Медиа» 7751196494, «Кинетик-фарм» 5044117911, «Моди» 9718057899, Sloplast 7806325913, Tota Systems
  1644047000, Sitronics Group 7735116621; им же — имя с правовой формой (legal_short) по реестру.
g9018f8c8, g26687d3e, geb51344d, gcc6afd66, gacef0a9d, g0a1f1895 — правок полей нет; заметки о реестре.

Запуск: python3 pipeline/archive/2026-12/reread_r1212b.py [--write]
"""

DAY = '2026-12-12'
BY = 'вычитка r1212b'

ALRUD = 'https://alrud.com/publications/1500'
Q_ALRUD = ('ALRUD represented the interests of the seller, a Russian market leader in production of decorative '
           'high-pressure laminate (HPL)')
ADV_OLD = [
    ['Финансовый консультант продавца (Дмитрий Зайцев)', 'Advance Capital',
     'Финансовый консультант в сделке, по сообщению самой фирмы. Источник: '
     'https://advancecapital.ru/news/news/press-releases/419/'],
    ['Юридический консультант (сторона не названа)', 'АЛРУД',
     'По пресс-релизу Advance Capital: «юридическим консультантом выступила юридическая компания Алруд». '
     'Источник: https://advancecapital.ru/news/news/press-releases/419/'],
]
ADV_NEW = [
    ADV_OLD[0],
    ['Юридический консультант продавца (Дмитрий Зайцев)', 'АЛРУД',
     'По сообщению самой фирмы, АЛРУД представлял интересы продавца завода. Источник: ' + ALRUD],
]
FNS_TZT = 'https://api-fns.ru/api/egr?req=6154564618'
Q_TZT = ('2024-07-24 | было: ООО "РЭВАРД ИНВЕСТ" (ИНН 7719726637) 90,5927% | стало: ООО "ЕВЛ" (ИНН 9717124630) '
         '90,5927%')

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = [
 ('g8bfb96cd', 'law.adv', ADV_OLD, ADV_NEW, Q_ALRUD, ALRUD),
 ('g627ecd3f', 'date', '2024-07-25', '2024-07-24', Q_TZT, FNS_TZT),
]
PLAIN = [
 ('g627ecd3f', 'date_basis', None, 'registry'),
]
RETRACT = []
SRC_ADD = []

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
JUNE = ('В июне 2025 года Шоболов, оставшись совладельцем, ушел с поста гендиректора лаборатории; ее возглавила '
        'Александра Фотеева, которая с 2012 года руководит входящим в группу «Медисорб» ООО «Парма Клиникал».')
TEXT_EDITS = [
 ('gd0ec0056', 'law.struct', 'Доли записаны на структуру АО «Медисорб групп».',
  'По ЕГРЮЛ, 80% получило ООО «МС Групп», которое управляет АО «Медисорб».'),
 ('gd0ec0056', 'law.struct', ' ' + JUNE, ''),
 ('gd0ec0056', 'eco.context', 'в штате более 500 человек.',
  'в штате более 500 человек.\n\nВ июне 2025 года Дмитрий Шоболов, оставшись совладельцем, ушел с поста '
  'гендиректора лаборатории; ее возглавила Александра Фотеева, которая с 2012 года руководит входящим в группу '
  '«Медисорб» ООО «Парма Клиникал».'),
 ('g171d1324', 'eco.context',
  'По словам консультанта покупателей, после выкупа менеджмент рассчитывает сохранить команду и развивать новые '
  'направления.',
  'Партнер Advance Capital Максим Урьяш, консультант покупателей, считает, что переход бизнеса к менеджменту '
  'позволит сохранить команду и подходы к управлению и развивать работу в новых направлениях и секторах.'),
 ('g627ecd3f', 'events.0.date', '2024-07-25', '2024-07-24'),
]

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 12 декабря 2026 года: '
NOTES = {
 'g9018f8c8': {'checked': {'registry_owners': REG + (
     'предмет — АО «Торговый дом «Эра»», акционеров ЕГРЮЛ не показывает; ИНН по названию в API-ФНС не нашелся '
     '(«Торговый дом Эра» — только четыре прекращенных ООО-тезки), WebSearch по названию и «Улыбке радуги» номера '
     'не дал. Продавца не называет ни один источник (Коммерсантъ x2, РБК, Ведомости x2, Фонтанка, Retailer, Aspring '
     'Capital) — поле пусто.')}},
 'g8bfb96cd': {'checked': {'registry_owners': REG + (
     'ООО «ЗСП» (Санкт-Петербург, ИНН 7806325913, ОГРН 1057812918888): с 25.11.2020 Дмитрий Зайцев — 100%; '
     '23.05.2024 100% перешли к ООО «Перспектива» (ИНН 7714463293). Продавец — Дмитрий Зайцев, дата — 23.05.2024, '
     'как в Коммерсанте по СПАРК. ООО «Дизайнинвест» и ООО «Инновационные технологии» по названию однозначно не '
     'находятся (десятки тезок).')},
  'no_inn': {'buyer': (
     'юрлицо — АО «Р-Инвестиции»; по названию в API-ФНС одно действующее АО (ИНН 9727041510, ОГРН '
     '1237700497506, регистрация 25.07.2023), а Advance Capital пишет, что холдинг создан в 2022 году; второго '
     'источника с номером нет — профиль без ИНН.')}},
 'g26687d3e': {'checked': {'registry_owners': REG + (
     'ООО «Пикабу» (ИНН 9701123060): с 19.10.2018 Максим Хрящев — 100%; 01.08.2022 Хрящев — 86,5%, Всеволод '
     'Киров — 8,5%, Павел Санников — 5%; 27.09.2022 100% перешли к АО «Альтаир Медиа» (ИНН 7751196494). Продавцы '
     '— Хрящев, Киров и Санников, дата — 27.09.2022.')}},
 'gd0ec0056': {'checked': {'registry_owners': REG + (
     'ООО «Кинетик-Фарм» (ИНН 5044117911): с 21.01.2020 Дмитрий Шоболов — 100%; 15.11.2024 Шоболов — 80%, '
     'Тамара Балаянц — 20%; 16.05.2025 Шоболов — 16%, Балаянц — 4%, ООО «МС Групп» (ИНН 5903088950) — 80%. '
     'Продавцы — Шоболов и Балаянц, дата — 16.05.2025. Покупатель по реестру — ООО «МС Групп», которое управляет '
     'АО «Медисорб» (Коммерсантъ); в схеме — группа «Медисорб».')}},
 'geb51344d': {'checked': {'registry_owners': REG + (
     'ООО «Тота Системс» (ИНН 1644047000): 100% у иностранной компании группы (Алинто Сайенс энд Технолоджис Лтд, '
     'затем Тота Системс Сайенс энд Технолоджис Лтд); TerraVC и «Новая индустрия» участниками российского ООО не '
     'становились. Продавца у раунда нет.')}},
 'gcc6afd66': {'checked': {'registry_owners': REG + (
     'ООО «Эмпериум» (Москва, ИНН 7735193496) создано АО «Ситроникс» (ИНН 7735116621) в декабре 2021 года; '
     '15.01.2024 доля «Ситроникса» 100% → 72%, 28% получило ООО «Универсал-Инвест» (ИНН 7710947617; в 2018 году '
     'им владел «Холдинг ВТБ Капитал АЙ БИ»). Петербургское производственное ООО «Эмпериум» (ИНН 7811741010) с '
     '2024 года на 55–90% принадлежит московскому. Продавец — АО «Ситроникс» (Sitronics Group); сделку объявили '
     '29.12.2023, переход доли записан 15.01.2024.')},
  'no_inn': {'target': (
     'Emperium — бренд; 28% куплены в московском ООО «Эмпериум» (ИНН 7735193496), а производство — у петербургского '
     'ООО «Эмпериум» (ИНН 7811741010); к какому из двух юрлиц относить профиль, источники не говорят — ИНН не '
     'ставим (API-ФНС, 12 декабря 2026 года).')}},
 'gacef0a9d': {'checked': {'registry_owners': REG + (
     'ООО «СГЦ «Вишневский»» (ИНН 5638030157): Виктор Железнов — 100% с 2013 года; 02.11.2022 вышел, ООО «АПК '
     '«Михайловский»» получило 99%, ООО «Черкизово-Свиноводство» — 1%. Продавец — Виктор Железнов, дата — '
     '02.11.2022.')}},
 'g0a1f1895': {'checked': {'registry_owners': REG + (
     'ООО «Моди» (ИНН 9718057899, ОГРН 1177746360901): с 11.07.2017 Lonago Enterprises Ltd. — 100%; 17.05.2024 '
     '100% перешли к ООО «ГИ-2» (ИНН 9703158196). Продавец — Lonago Enterprises Ltd., дата — 17.05.2024.')}},
 'g627ecd3f': {'checked': {'registry_owners': REG + (
     'ООО «ТЗТ» (Таганрогский зерновой терминал, ИНН 6154564618) и ООО «ТСРЗ» (ИНН 6154113750): у каждой с '
     '09.02.2023 ООО «Рэвард Инвест» (ИНН 7719726637) — 90,5927%, остальные 9,4073% каждой принадлежат другой из '
     'них; 24.07.2024 доли «Рэвард Инвест» в обеих перешли к ООО «ЕВЛ» («Евразия-Логистика», ИНН 9717124630), в '
     'апреле 2025 года — к ООО «Евразия Трейдинг». Продавец — ООО «Рэвард Инвест», дата — 24.07.2024.')},
  'no_profile': {'seller': (
     'Продавец — ООО «Рэвард Инвест» (ИНН 7719726637): по истории участников ЕГРЮЛ (API-ФНС) 24.07.2024 его '
     '90,5927% в ООО «ТЗТ» и ООО «ТСРЗ» перешли к ООО «ЕВЛ»; Коммерсантъ: «Ранее обе компании принадлежали ООО '
     '«Рэвард Инвест», чьим бенефициаром является Александр Раппопорт». Профиля в базе нет, оставлено текстом; '
     'Раппопорт — в «Как устроена сделка».')}},
 'g171d1324': {'no_inn': {'buyer': (
     'юрлицо — ООО «ФК Менеджмент»; по названию в API-ФНС одно действующее общество (ИНН 9710100292, Москва, '
     'создано 14.07.2022, 98% у Руслана Алмазова); что это компания руководителей DLL, второй источник не '
     'подтверждает (WebSearch: «ФК Менеджмент» и DLL, «ДЛЛ Лизинг», «Де Лаге Ланден Лизинг» — пусто), российское '
     'юрлицо DLL по названию в API-ФНС не находится — ИНН не ставим (12 декабря 2026 года).')}},
}
# ИНН подтвержден записью реестра ниже — заметки «номер не установлен» снимаются
DROP_NOTES = [
 ('g8bfb96cd', 'no_inn', 'target'),
 ('g26687d3e', 'no_inn', 'buyer'),
 ('g26687d3e', 'no_inn', 'target'),
 ('gd0ec0056', 'no_inn', 'target'),
 ('geb51344d', 'no_inn', 'target'),
 ('g0a1f1895', 'no_inn', 'target'),
 ('gcc6afd66', 'no_inn', 'seller'),
 ('g627ecd3f', 'no_inn', 'buyer'),
]

# Профили: ИНН по истории участников API-ФНС и статьям (pipeline/fns_registry.py, решение confirmed)
REGISTRY_ROWS = (
 ('gb5545640', '9701123060',
  'Вычитка r1212b (2026-12-12): ООО «Пикабу» (ОГРН 1187746882564) — по ЕГРЮЛ (API-ФНС) учредил Максим Хрящев '
  'в 2018 году, 01.08.2022 у Кирова 8,5% и Санникова 5%, 27.09.2022 100% у АО «Альтаир Медиа» — то же в CNews и '
  'vc.ru по «Контур.Фокусу»; ИНН 9701123060 давала и выдача РБК Компании.'),
 ('gba3b616d', '7751196494',
  'Вычитка r1212b (2026-12-12): АО «Альтаир Медиа» — 27.09.2022 получило 100% ООО «Пикабу» (ЕГРЮЛ, API-ФНС); '
  'CNews и vc.ru называют покупателем АО «Альтаир медиа» Алексея Нечаева с той же датой.'),
 ('g294fdbc3', '5044117911',
  'Вычитка r1212b (2026-12-12): ООО «Кинетик-Фарм» (Солнечногорск, ОГРН 1205000003966) — по ЕГРЮЛ 16.05.2025 '
  'Шоболов 80% → 16%, Балаянц 20% → 4%, ООО «МС Групп» 80%; Коммерсантъ и GxP News по СПАРК: те же доли, та '
  'же дата, Солнечногорск.'),
 ('g7fda8253', '9718057899',
  'Вычитка r1212b (2026-12-12): ООО «Моди» (ОГРН 1177746360901) — по ЕГРЮЛ с 2017 года 100% у Lonago '
  'Enterprises Ltd., 17.05.2024 — у ООО «ГИ-2»; Коммерсантъ: «ООО «ГИ-2» 17 мая стало единственным владельцем '
  'ООО «Моди»», кипрская Lonago Enterprises Ltd.'),
 ('g53107a3e', '7806325913',
  'Вычитка r1212b (2026-12-12): ООО «ЗСП» («Завод слоистых пластиков», Санкт-Петербург, ОГРН 1057812918888) — по '
  'ЕГРЮЛ 23.05.2024 100% от Дмитрия Зайцева перешли к ООО «Перспектива»; Коммерсантъ по СПАРК: ООО «Перспектива» '
  '23 мая получило 100% в ООО «Завод слоистых пластиков», прежде им владел Дмитрий Зайцев.'),
 ('g60c46a69', '1644047000',
  'Вычитка r1212b (2026-12-12): ООО «Тота Системс» (ОГРН 1071644004090) — saby.ru по ИНН 1644047000 (НИОКР, '
  'гендиректор Ильшат Вахитов, выручка 2025 года 766 млн ₽) и ЕГРЮЛ (API-ФНС): 100% у Тота Системс Сайенс энд '
  'Технолоджис Лтд; Advance Capital: Tota Systems основана в 2007 году — регистрация 2007 года.'),
 ('g0d41f06b', '7735116621',
  'Вычитка r1212b (2026-12-12): АО «Ситроникс» — по ЕГРЮЛ (API-ФНС) 15.01.2024 его доля в ООО «Эмпериум» '
  '(ИНН 7735193496) 100% → 72%, 28% у ООО «Универсал-Инвест» — та самая продажа 28% Emperium группе ВТБ, которую '
  'ККМП и ПРАЙМ описывают как продажу Sitronics Group; в 2022 году АО «Ситроникс» входило в петербургское ООО '
  '«Эмпериум» (ComNews: Sitronics Group купила больше 50%).'),
)


# Имя с правовой формой профилям, которым реестр выше дает ИНН (находка party_legal_form)
LEGAL_SHORT = [
 ('gb5545640', 'ООО «Пикабу»'),
 ('gba3b616d', 'АО «Альтаир Медиа»'),
 ('g294fdbc3', 'ООО «Кинетик-Фарм»'),
 ('g7fda8253', 'ООО «Моди»'),
 ('g53107a3e', 'ООО «ЗСП»'),
 ('g60c46a69', 'ООО «Тота Системс»'),
 ('g0d41f06b', 'АО «Ситроникс»'),
]


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _merge(dst, src):
    n = 0
    for k, v in src.items():
        if isinstance(v, dict):
            n += _merge(dst.setdefault(k, {}), v)
        elif dst.get(k) != v:
            dst[k] = v
            n += 1
    return n


def _get(c, field):
    cur = c
    for p in field.split('.'):
        if isinstance(cur, list):
            cur = cur[int(p)]
        else:
            cur = (cur or {}).get(p)
    return cur


def _set(c, field, value):
    parts = field.split('.')
    cur = c
    for p in parts[:-1]:
        cur = cur[int(p)] if isinstance(cur, list) else cur.setdefault(p, {})
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    elif value is None:
        cur.pop(last, None)
    else:
        cur[last] = value


def _sync_fix_records(data, before):
    """Правка поля мимо таблицы синхронизирует запись тем же коммитом (docs/card_editing.md)."""
    import review
    n = 0
    comps = data.get('companies')
    ids = set(before)
    for fx in review.FIXES:
        if fx.get('id') not in ids or fx.get('field') == 'src':
            continue
        old_card, card = before[fx['id']], _card(data, fx['id'])
        if review.already_applied(dict(fx), old_card, comps) and not review.already_applied(dict(fx), card, comps):
            fp = review.fix_fingerprint(fx['new'])
            lst = card.setdefault('proofread_absorbed', {}).setdefault(fx['field'], [])
            if fp not in lst:
                lst.append(fp)
                n += 1
    return n


def _oneoff_apply(data):
    import copy
    import fact_edit_guard
    n = 0
    ids = ({e[0] for e in FIELD_EDITS} | {e[0] for e in TEXT_EDITS} | set(NOTES) | {e[0] for e in PLAIN}
           | {e[0] for e in DROP_NOTES})
    before = {cid: copy.deepcopy(_card(data, cid)) for cid in ids}
    comps = data['companies']
    for pid, legal in LEGAL_SHORT:
        if not comps[pid].get('legal_short'):
            comps[pid]['legal_short'] = legal
            n += 1
    for cid, field, old, new, quote, url in FIELD_EDITS:
        c = _card(data, cid)
        if _get(c, field) == new:
            continue
        assert _get(c, field) == old, (cid, field, _get(c, field))
        _set(c, field, copy.deepcopy(new))
        fact_edit_guard.log(c, field, copy.deepcopy(new), quote, url, BY, DAY)
        n += 1
    for cid, field, old, new in PLAIN:
        c = _card(data, cid)
        if _get(c, field) == new:
            continue
        assert _get(c, field) == old, (cid, field, _get(c, field))
        _set(c, field, new)
        n += 1
    for cid, field, value in RETRACT:
        lst = _card(data, cid).setdefault('retracted', {}).setdefault(field, [])
        if value not in lst:
            lst.append(value)
            n += 1
    for cid, label, url in SRC_ADD:
        c = _card(data, cid)
        if not any(u == url for _l, u in c.get('src') or []):
            c.setdefault('src', []).append([label, url])
            n += 1
    for cid, field, old, new in TEXT_EDITS:
        c = _card(data, cid)
        cur = _get(c, field) or ''
        if cur == new or (new and new in cur and (old not in cur or old in new) and cur.count(old) <= new.count(old)) \
                or (not new and old not in cur):
            continue
        assert cur.count(old) == 1, (cid, field, cur[:200])
        _set(c, field, cur.replace(old, new).strip() or ('—' if field.startswith(('eco.', 'law.')) else ''))
        n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    for cid, sect, key in DROP_NOTES:
        an = _card(data, cid).setdefault('accepted_notes', {})
        if key in (an.get(sect) or {}):
            del an[sect][key]
            if not an[sect]:
                del an[sect]
            n += 1
    n += _sync_fix_records(data, before)
    return n


def _registry_block(root):
    """Строки реестра ИНН, которых еще нет (fns_registry.by_company_id)."""
    import importlib
    import sys
    sys.path.insert(0, root + '/pipeline')
    import fns_registry
    importlib.reload(fns_registry)
    have = fns_registry.by_company_id()
    rows = [r for r in REGISTRY_ROWS if r[0] not in have]
    if not rows:
        return ''
    out = ['# Вычитка r1212b — 2026-12-12 (pipeline/archive/2026-12/reread_r1212b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-12\'},')
    out.append(']')
    return '\n'.join(out) + '\n\n'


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
    block = _registry_block(root)
    if not n and not block:
        print('Уже применено.')
        return 0
    if n:
        mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
        bad = fact_edit_guard.unbacked(old, data)
        assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок, строк реестра ИНН: %d. Запись — с ключом --write.'
              % (n, block.count('company_id')))
        return 0
    if n:
        fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
        fresh = json.loads(fresh_raw)
        _oneoff_apply(fresh)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    if block:
        reg = os.path.join(root, 'pipeline', 'fns_registry.py')
        src = open(reg, encoding='utf-8').read()
        anchor = 'def by_company_id('
        assert src.count(anchor) == 1
        with open(reg, 'w', encoding='utf-8') as f:
            f.write(src.replace(anchor, block + anchor))
    print('ЗАПИСАНО: %d правок, строк реестра ИНН: %d.' % (n, block.count('company_id')))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(_oneoff_main('--write' in sys.argv[1:]))
