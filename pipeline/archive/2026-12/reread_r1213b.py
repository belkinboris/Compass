# -*- coding: utf-8 -*-
"""Вычитка 13 декабря 2026, партия r1213b (тексты статей — data/inbox/triage/sources_2026-12-13_r1213b.json;
истории участников — pipeline/fns_owners.py <ИНН>, без --write; цитаты реестра — строки его вывода, сохранены
в тот же файл источников).

Десять карточек досье, все «изменены после проверки». Адреса src открыты 13 декабря 2026 года (urllib с обычным
браузерным User-Agent; Telegram — через embed), кроме: ura.news (заглушка с JS-проверкой — открыт headless
Chromium, текст статьи от 10.11.2026 получен), retailer.ru (сброс соединения у скрипта — открыт WebFetch) и
datanewton.ru (с 2 декабря 2026 не используется; та же история участников взята из API-ФНС).

Было → стало:
g5d3527dd («Туту» / «Ракета» и IBC Corporate Travel): статус «Согласование получено» → «Закрыта», дата
  «2026-11-18» → «2026-12-01» (ЕГРЮЛ: 01.12.2026 100% ООО «Ракета» и ООО «Интернейшнл Бизнес Центр» перешли от
  Евгения Чупахина и Веры Барановской к АО «Диджитс», головной компании «Туту»), основание даты — реестр;
  заголовок «покупает» → «купил»; в «Как устроена сделка» вместо «какое юрлицо выступает покупателем, не
  раскрыли» — АО «Диджитс» по реестру; из «Согласований» снят план «закрыть до конца 2026 года»; этап закрытия;
  источник — выписка реестра на нашем сайте.
ge1c5f194 («Либра Капитал» / Новорязанская, 24): сумма «—» → «1,5–2,3 млрд ₽ (по оценке)» (Коммерсантъ: «Сумма
  сделки могла составить 1,5–2,3 млрд руб.»; оценки Беловой, Бабояна и Калистратова — в «Оценке»; правило
  docs/card_money.md «Что идет в сумму», 18 ноября 2026); «Цена не раскрыта» → «Стороны цену не раскрыли»;
  «99,99% долей» у АО → «99,99%».
gbb23f0bb («Битл» / «Раундс»): «Цель сделки» «—» → слова самой «Битл» (Коммерсантъ: «дать этим сделкам удобный и
  управляемый канал размещения») и управляющего партнера Павла Бурова (Inc. Russia).
gbb89fc13 (ОМК / «Элко»): в «Контексте» «Цель — закрыть всю производственную цепочку…» (мнение собеседников
  CNews без автора, поданное фактом) → «Участники рынка микроэлектроники считают покупку логичной…».
g42fbeaf2 («Эксперт-Кабель»): «Условия»: «По данным ОрелТаймс, … владеет через доверительное управление» →
  «Доля Кутенева в 100% находится в доверительном управлении» (без пересказа издания).
g772c17d9 («Связь.ON»): «Оценка» не повторяет сумму; «Герасин добавляет» → «Юрист Борис Герасин добавляет»;
  финансы предмета сверены с отчетностью API-ФНС (заметка).
gb6e1c25d («МТС-финтех» / OSMI Cards): «Как устроена сделка» — механика перехода долей, а не «по данным ЕГРЮЛ
  стала единственным владельцем».
Профиль «Звезда» (gf197ff80): ИНН 7203267387 (ООО «СЗ Звезда», Тюмень, с 2011 года; участники — Игорь Суханов и
  ООО «РСТ» Назария Добровольского — те же владельцы, что в 72.ru).
gc708f8c0, gb8a84b47 — правок полей нет; заметки о реестре.
g0966b2e2 — не правится: дубль g1e61ec63 (та же продажа ООО «Джонс Лэнг ЛаСаль» менеджерам 17.05.2022), решение
  владельцу.

Запуск: python3 pipeline/archive/2026-12/reread_r1213b.py [--write]
"""

DAY = '2026-12-13'
BY = 'вычитка r1213b'

# ---------------------------------------------------------------- адреса и цитаты
FNS_IBC = 'https://projectcompass.ru/api/companies/g87582016/fns'
Q_IBC = ('2026-12-01 | было: Барановская Вера Александровна (ИНН 666304948875) 4,53%; Чупахин Евгений Олегович '
         '(ИНН 665897355920) 95,47% | стало: АО "ДИДЖИТС" (ИНН 7724402395) 100%')
KOM_LIBRA = 'https://www.kommersant.ru/doc/9112020'
Q_LIBRA = ('УК «Либра Капитал», подконтрольная миллиардеру Владимиру Лисину, заключила сделку с «РВМ Капитал» по '
           'покупке 6 тыс. кв. м офисов недалеко от площади Трех вокзалов в центре Москвы. Сумма сделки могла '
           'составить 1,5–2,3 млрд руб.')
KOM_BITL = 'https://www.kommersant.ru/doc/9110912'
Q_BITL = ('Однако в «Битл» отметили, что видят стабильный поток компаний, готовящихся к привлечению капитала, для '
          'чего организатору размещения было важно «дать этим сделкам удобный и управляемый канал размещения».')

SUM_LIBRA = '1,5–2,3 млрд ₽ (по оценке)'
RAT_BITL = ('В «Битл» объяснили покупку тем, что к компании идет устойчивый поток эмитентов, которым нужна '
            'собственная площадка для размещения под управлением «Битл». Управляющий партнер Павел Буров '
            'рассчитывает с купленной лицензией проводить сделку от начала до конца в одном месте.')

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = [
 ('g5d3527dd', 'status', 'Согласование получено', 'Закрыта', Q_IBC, FNS_IBC),
 ('g5d3527dd', 'date', '2026-11-18', '2026-12-01', Q_IBC, FNS_IBC),
 ('g5d3527dd', 'title', '«Туту» покупает «Ракету» и IBC Corporate Travel',
  '«Туту» купил «Ракету» и IBC Corporate Travel', Q_IBC, FNS_IBC),
 ('ge1c5f194', 'sum', None, SUM_LIBRA, Q_LIBRA, KOM_LIBRA),
 ('ge1c5f194', 'eco.sum', '—', SUM_LIBRA, Q_LIBRA, KOM_LIBRA),
 ('gbb23f0bb', 'eco.rationale', '—', RAT_BITL, Q_BITL, KOM_BITL),
]
PLAIN = [
 ('g5d3527dd', 'date_basis', None, 'registry'),
 ('ge1c5f194', 'sum_basis', None, 'estimate'),
]
SRC_ADD = [
 ('g5d3527dd', 'ЕГРЮЛ: участники ООО «Интернейшнл Бизнес Центр» (API-ФНС)', FNS_IBC),
]
EVENTS_ADD = [
 ('g5d3527dd', {
     'kind': 'closed', 'date': '2026-12-01', 'title': 'Сделка закрыта',
     'note': 'По ЕГРЮЛ, 1 декабря 2026 года все 100% долей ООО «Ракета» и ООО «Интернейшнл Бизнес Центр» перешли '
             'от Евгения Чупахина и Веры Барановской к АО «Диджитс», головной компании «Туту».',
     'source': ['ЕГРЮЛ: участники ООО «Интернейшнл Бизнес Центр» (API-ФНС)', FNS_IBC]}),
]

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
TEXT_EDITS = [
 ('g5d3527dd', 'law.struct',
  'Какое юрлицо «Туту» выступает покупателем и как устроена оплата, стороны не раскрыли.',
  '1 декабря 2026 года, по ЕГРЮЛ, все 100% долей обоих обществ перешли к АО «Диджитс» — головной компании «Туту». '
  'Как устроена оплата, стороны не раскрыли.'),
 ('g5d3527dd', 'law.appr', ' Закрыть сделку «Туту» планирует до конца 2026 года.', ''),
 ('ge1c5f194', 'eco.val', 'Цена не раскрыта. ', 'Стороны цену не раскрыли. '),
 ('ge1c5f194', 'eco.context', '99,99% долей УК «Либра Капитал»', '99,99% УК «Либра Капитал»'),
 ('gbb89fc13', 'eco.context',
  'Цель — закрыть всю производственную цепочку своими силами, и для этого нужен собственный контрактный сборщик '
  'электроники.',
  'Участники рынка микроэлектроники считают покупку логичной: ОМК хочет вести все этапы выпуска продукции внутри '
  'корпорации, и для этого ей понадобится контрактная сборка электроники.'),
 ('g42fbeaf2', 'law.terms',
  'По данным ОрелТаймс, всей долей в 100% Кутенев владеет через доверительное управление.',
  'Доля Кутенева в 100% находится в доверительном управлении.'),
 ('g772c17d9', 'eco.val',
  'По неофициальным данным, сделка прошла за 5–8 млрд ₽. Гендиректор «Infoline-аналитики» Михаил Бурмистров '
  'допускает, что эта цифра включает долговую нагрузку',
  'Гендиректор «Infoline-аналитики» Михаил Бурмистров допускает, что цена в 5–8 млрд ₽ включает долговую '
  'нагрузку'),
 ('g772c17d9', 'eco.context', '; Герасин добавляет,', '; юрист Борис Герасин добавляет,'),
 ('gb6e1c25d', 'law.struct',
  'По данным ЕГРЮЛ, 16 ноября «МТС-финтех» стала единственным владельцем «Осми» — компания получила все 100% '
  'долей. До этого бизнес делили пополам технический директор Андрей Афицинский и директор по развитию Александр '
  'Гаряев.',
  'Все 100% долей «Осми» перешли к «МТС-финтеху» от двух совладельцев, владевших компанией поровну, — Андрея '
  'Афицинского (технический директор) и Александра Гаряева (директор по развитию).'),
]

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 13 декабря 2026 года: '
NOTES = {
 'g5d3527dd': {'checked': {'registry_owners': REG + (
     'ООО «Ракета» (ИНН 2540137892): с 2011 года Евгений Чупахин 51%, Вера Барановская 49%; 16.11.2026 — 72% и '
     '28% (увеличение уставного капитала); 01.12.2026 100% у АО «Диджитс» (ИНН 7724402395). ООО «Интернейшнл '
     'Бизнес Центр» (ИНН 6661060352): с 2012 года Чупахин 51%, Барановская 49%; 24.11.2026 — 95,47% и 4,53%; '
     '01.12.2026 100% у АО «Диджитс». АО «Диджитс» — владелец 100% ООО «НТТ» (Tutu.ru). Продавцы — Чупахин и '
     'Барановская, сделка закрыта 01.12.2026; покупатель по реестру — холдинг «Туту», в схеме группа Tutu.ru.')}},
 'ge1c5f194': {'checked': {'sum': (
     'Сумма — по правилу «Что идет в сумму» (docs/card_money.md, владелец, 18 ноября 2026): стороны цену не '
     'раскрыли, Коммерсантъ (doc/9112020): «Сумма сделки могла составить 1,5–2,3 млрд руб.» — диапазон оценок '
     'Екатерины Беловой (1,5 млрд), Сигуша Бабояна (1,8–2,1 млрд) и Антона Калистратова (до 2,3 млрд), они — в '
     '«Оценке». АО «УК «Либра Капитал»» (ИНН 7727516062): акционеров ЕГРЮЛ не показывает, при создании в 2004 году '
     'учредители — ООО «Румелко» и Игорь Забелкин (API-ФНС, 13 декабря 2026 года).')}},
 'gbb89fc13': {'checked': {'registry_owners': REG + (
     'ООО «Элко» (ИНН 9714037468): с 01.02.2024 единственный участник — АО НПЦ «ЭЛВИС» (100%); переходов нет — '
     'сделка не состоялась, статус «Обсуждается» верен.')}},
 'gbb23f0bb': {'checked': {'registry_owners': REG + (
     'предмет — АО «Раундс» (ИНН 9731130361): акционеров ЕГРЮЛ не показывает, при создании — АО «ОТС-Платформа» '
     '(ИНН 9702036974, учредитель — Антон Утехин). Продавец — АО «ОТС-Платформа» по Коммерсанту и Inc. Russia.')}},
 'g42fbeaf2': {'checked': {'registry_owners': REG + (
     'ООО «КЗ «Эксперт-Кабель»» (ИНН 7743920794): с 05.04.2018 Валерий и Дмитрий Черемисины по 40%, Сергей '
     'Кутенев 10%, Сергей Хромов и Егор Черемисин по 5%; 10.11.2026 единственный участник — Кутенев (100%). Продавцы '
     '— четверо вышедших участников, дата — 10.11.2026.')}},
 'g772c17d9': {'checked': {'target_fin': (
     'Финансы ООО «Связь.Он» (ИНН 9706045458) сверены с бухгалтерской отчетностью API-ФНС (метод bo) 13 декабря '
     '2026 года: 2025 год — выручка 2 259 060 тыс. ₽, валовая прибыль 177 661 тыс., убыток от продаж 3 006 907 '
     'тыс., проценты к уплате 1 671 145 тыс., чистый убыток 3 608 774 тыс. (2024 — 703 191 тыс.), деньги 160 714 '
     'тыс., капитал минус 3 878 965 тыс., кредиты и займы 3 616 933 + 3 107 863 тыс.')}},
 'gb6e1c25d': {'checked': {'registry_owners': REG + (
     'ООО «Осми» (ИНН 7709912715): 16.11.2026 вышли Андрей Афицинский и Александр Гаряев (по 50%), 100% получило '
     'ООО «МТС Финтех» (ИНН 7707751558). Продавцы и дата — как в карточке.')}},
 'gc708f8c0': {'checked': {'registry_owners': REG + (
     'ООО «Северные Врата» (ИНН 7718155620): 20.02.2025 100% у ООО «Северные Врата Инвест» (ИНН 9702070020; '
     'до того ООО «РДС Групп» 20% и Шавкат Улугов 80%); 14.04.2025 ПИФ под управлением АО «УК «Бизнес и '
     'инвестиции»» — 87,5%, «Северные Врата Инвест» — 12,5% (вход через капитал, продавца нет); 26.03.2026 '
     'управляющая компания фонда — АО «УК «Экто Прайм»».')}},
 'gb8a84b47': {
  'checked': {'registry_owners': REG + (
     'продавец — ООО «СЗ Звезда» (Тюмень, ИНН 7203267387, ОГРН 1117232033786, регистрация 08.08.2011): участники — '
     'ООО «РСТ» (ИНН 7203330254, 49% у Назария Добровольского) 69,5% и Игорь Суханов 30,5% — те же владельцы, что '
     'называет 72.ru. Предмет — жилой комплекс (проект), не юрлицо; переход прав застройщика в ЕГРЮЛ не '
     'отражается. URA.RU (10.11.2026) открыт в браузере: «Звезда» передала проект ГК «Создатели».')},
  'no_inn': {'buyer': (
     '«Создатели» — бренд группы; по названию в API-ФНС (13 декабря 2026 года) в Тюмени два действующих ООО '
     '«Создатели» (ИНН 7203410862, регистрация 2017; ИНН 7203501213, регистрация 2020), оба у Алексея Григорьева '
     'и Артема Шарапова; какое из них приняло проект и кто держит группу, ни один источник (URA.RU, 72.ru, '
     'Яндекс Недвижимость, Циан) не говорит — ИНН не ставим.')}},
}
# ИНН подтвержден записью реестра ниже — заметка «номер не установлен» снимается
DROP_NOTES = [
 ('gb8a84b47', 'no_inn', 'seller'),
]

REGISTRY_ROWS = (
 ('gf197ff80', '7203267387',
  'Вычитка r1213b (2026-12-13): ООО «СЗ Звезда» (Тюмень, ОГРН 1117232033786, регистрация 08.08.2011) — по ЕГРЮЛ '
  '(API-ФНС) участники Игорь Суханов 30,5% и ООО «РСТ» 69,5%, у которого 49% у Назария Добровольского; 72.ru: '
  '«Строительная компания принадлежит Игорю Суханову и Назарию Добровольскому»; Яндекс Недвижимость: застройщик '
  '«СЗ Звезда» работает с 2011 года.'),
)

LEGAL_SHORT = [
 ('gf197ff80', 'ООО «СЗ «Звезда»»'),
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
           | {e[0] for e in DROP_NOTES} | {e[0] for e in SRC_ADD} | {e[0] for e in EVENTS_ADD})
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
    for cid, label, url in SRC_ADD:
        c = _card(data, cid)
        if not any(u == url for _l, u in c.get('src') or []):
            c.setdefault('src', []).append([label, url])
            n += 1
    for cid, ev in EVENTS_ADD:
        c = _card(data, cid)
        evs = c.setdefault('events', [])
        if not any(e.get('kind') == ev['kind'] and e.get('date') == ev['date'] for e in evs):
            evs.append(copy.deepcopy(ev))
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
    out = ['# Вычитка r1213b — 2026-12-13 (pipeline/archive/2026-12/reread_r1213b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-13\'},')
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
