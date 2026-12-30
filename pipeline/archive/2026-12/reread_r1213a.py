# -*- coding: utf-8 -*-
"""Вычитка 13 декабря 2026, партия r1213a: правки, которые таблица FIXES не принимает (новый профиль стороны,
замена куска прозы, подпись этапа, основание даты, «Не раскрыта», строка реестра ИНН).

Доказательства: тексты статей — data/inbox/triage/sources_2026-12-13_r1213a.json; реестр — API-ФНС через
pipeline/fns_owners.py (13 декабря 2026, без --write).

gde2618e8 (Purmo Group продала российский бизнес)
  Покупатель «российская инвестиционная компания» без имени → АО «Иннова Групп» (ИНН 7707482129).
    ЕГРЮЛ ООО «Евра» (ИНН 6449074016, ОГРН 1146449002370, регистрация 23.06.2014, Энгельс, ОКВЭД «производство
    радиаторов»): «2024-09-13 | было: БОШ ТЕРМОТЕХНОЛОГИ НЕЗЕРЛАНДС ХОЛДИНГ Б.В. 100%; ЕВРОРАДИАТОРЫ ХОЛДИНГ Б.В.
    100% | стало: АО "ИННОВА ГРУПП" (ИНН 7707482129) 100%» — через два дня после закрытия (пресс-релиз Purmo
    11.09.2024: «sold its Russian operations to a Russian investment company»).
    Что ООО «Евра» — это Evroradiators LLC из отчета Purmo, держат три независимых признака: годовой отчет
    Purmo 2023 («Evroradiators LLC … 100% owned by Euroradiators Holding B.V») — участник в ЕГРЮЛ «Еврорадиаторы
    Холдинг Б.В.»; пресс-релиз Purmo 05.11.2020 (завод в Энгельсе основан в 2014 году, продавец 51% — Bosch
    Thermotechnology) — регистрация 23.06.2014 в Энгельсе, участник «Бош Термотехнологи Незерландс Холдинг Б.В.»;
    BWB 2021 (Evroradiators LLC, Engels, до сделки под контролем Bosch).
    АО «Иннова Групп»: ОКВЭД 64.99.3 «капиталовложения в уставные капиталы… посредством инвестиционных компаний»
    (API-ФНС) — та самая «инвестиционная компания» из релиза. ИНН 7707482129 совпал в трех независимых
    источниках: API-ФНС (подсказки и выписка, ОГРН 1237700033592, регистрация 19.01.2023), Saby
    (sbis.ru/contragents/7707482129 — АО «Иннова Групп», Энгельс, регистрация 19.01.23), OpenSanctions
    ru-inn-7707482129 (данные НРД: АО «Иннова групп», регистрация 2023-01-19). Акционеров АО реестр не
    показывает — кто за ним стоит, не пишем. Rusprofile/Checko/Zachestnyibiznes закрыты защитой.
  title «Российская инвесткомпания купила российский бизнес Purmo Group» → «„Иннова Групп“ купила российский
    бизнес Purmo Group».
  sum —/«—» → «Не раскрыта» (релиз 11.09.2024: «The parties have agreed that the purchase price will not be
    disclosed»).
  law.struct: «…покупателя искали через тендер, его название не раскрыто» → имя покупателя по ЕГРЮЛ.
  eco.context: «ООО Evroradiators» (такого юрлица нет) → «ООО «Евра» (в отчетах Purmo — Evroradiators LLC)».
  events[0].note: «неназванной российской инвестиционной компании» → «…, по ЕГРЮЛ — АО «Иннова Групп»».
  accepted_notes.no_profile.buyer («имя не раскрыто, Иннова Групп — другая компания группы, не подтверждено»)
    снята: запись ЕГРЮЛ по самому заводу это подтверждает.

g9878a8ba (ООО «Подряд» / «Мантсинен»)
  law.struct: «В апреле 2024 года ООО «Подряд» вышло из участников, и Мошников остался единственным владельцем»
    (неверно: по ЕГРЮЛ «Подряд» не выходил, а был присоединен к самому обществу — начало реорганизации
    26.04.2024, прекращение «Подряда» 07.08.2024, Мошников 100% с 19.08.2024; к тому же это событие позже
    сделки) → в «Контекст» с верной механикой; в «Как устроена сделка» — кто учредил покупателя: ЕГРЮЛ ООО
    «Подряд» (ИНН 7838110244): создано 13.12.2022, Артур Мошников 100% и гендиректор.
  eco.rationale: «Главной задачей в компании называли…» → слова гендиректора Mantsinen Group Мии Мантсинен
    (Dry Cargo International: «The main objective is to ensure a good solution… says Mia Mantsinen, the
    company's CEO»).
  accepted_notes: no_profile.buyer («ИНН не нашли») → ИНН 7838110244 по API-ФНС, общество прекращено
    присоединением — профиль не заводим; checked.registry_owners (находка registry_owners_unchecked).

g05d87236 (HYSG Group / «Юроп Фудс ГБ»)
  eco.rationale: вторая фраза («из-за дорогой валюты… трудности с ввозом») — объяснение журналиста BFM, а не
    сторон и не названного аналитика → в «Контекст»; мотив — слова Михаила Бурмистрова целиком (BFM: «…для
    которого российский рынок является как раз стратегическим»).
  date_basis: нет → registry (Ведомости: «По данным ЕГРЮЛ, сделка была закрыта 25 октября»; API-ФНС: запись
    25.10.2022) — подсказка досье «дата похожа на день статьи».

g60130b7f («Румелко» / «Прогресс»)
  eco.val: пропущена точка между двумя фразами («…около 70 млрд ₽ Управляющий партнер…»).
  sum —/«—» → «Не раскрыта» (DairyNews: «Сделка была закрыта, однако ее сумма не разглашается»).

  law.appr: почти дословная фраза поста BIRCH LEGAL (находка near_copy) → «Сделку согласовала подкомиссия
    Правительственной комиссии по контролю за иностранными инвестициями» (сделка закрыта, согласование получено).

g0c7ad0fb (Evermount / склад Everdom): профиль склада gc62826d0 — дефис в диапазоне «64-66,4» → тире;
  eco.val — почти дословная фраза «Коммерсанта» (находка near_copy) пересказана, числа и авторы те же.

    python3 pipeline/archive/2026-12/reread_r1213a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_r1213a.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))

BY, DAY = 'вычитка r1213a, 13.12.2026', '2026-12-13'

EGR_EVRA = 'https://api-fns.ru/api/egr?req=6449074016'
Q_EVRA = ('2024-09-13 | было: БОШ ТЕРМОТЕХНОЛОГИ НЕЗЕРЛАНДС ХОЛДИНГ Б.В. 100%; ЕВРОРАДИАТОРЫ ХОЛДИНГ Б.В. 100% | '
          'стало: АО "ИННОВА ГРУПП" (ИНН 7707482129) 100% (ООО "ЕВРА", ИНН 6449074016, Энгельс). Purmo Group, '
          '11.09.2024: Purmo Group has today on 11 September 2024 sold its Russian operations to a Russian '
          'investment company.')
PURMO_REL = 'https://www.purmogroup.com/?p=3893'
Q_PURMO_SUM = 'The parties have agreed that the purchase price will not be disclosed.'
DAIRY = 'https://dairynews.today/kz/news/kholding-rumelko-priobrel-ao-progress-proizvoditelya-brenda-frutonyanya.html'
Q_DAIRY_SUM = 'Сделка была закрыта, однако ее сумма не разглашается.'

INNOVA = {'name': 'Иннова Групп', 'ind': 'Холдинги', 'legal_short': 'АО «Иннова Групп»', 'kpi': [],
          'desc': ('Российская инвестиционная компания, АО зарегистрировано в 2023 году. С сентября 2024 года, по '
                   'ЕГРЮЛ, владеет ООО «Евра» — радиаторным заводом в Энгельсе, который раньше принадлежал Purmo '
                   'Group и Bosch.')}
INNOVA_INN = '7707482129'
INNOVA_KEYS = ['иннова групп']
NEW_BUYER = '@innova'          # подставляется id нового профиля

# (карточка, поле, было, стало, цитата, адрес) — факт с цитатой в fact_log
FACTS = (
    ('gde2618e8', 'buyer', None, NEW_BUYER, Q_EVRA, EGR_EVRA),
    ('gde2618e8', 'title', 'Российская инвесткомпания купила российский бизнес Purmo Group',
     '«Иннова Групп» купила российский бизнес Purmo Group', Q_EVRA, EGR_EVRA),
    ('gde2618e8', 'sum', None, 'Не раскрыта', Q_PURMO_SUM, PURMO_REL),
    ('gde2618e8', 'eco.sum', '—', 'Не раскрыта', Q_PURMO_SUM, PURMO_REL),
    ('g60130b7f', 'sum', None, 'Не раскрыта', Q_DAIRY_SUM, DAIRY),
    ('g60130b7f', 'eco.sum', '—', 'Не раскрыта', Q_DAIRY_SUM, DAIRY),
)
# (карточка, поле, было, стало) — без цитаты (основание даты)
PLAIN = (
    ('g05d87236', 'date_basis', None, 'registry'),
)

# (карточка, поле, старый кусок, новый) — замена куска прозы
REPLACE = (
    ('gde2618e8', 'law.struct',
     'Покупателю перешли доли и акции российских компаний; покупателя искали через тендер, его название не раскрыто.',
     'Покупателю перешли доли и акции российских компаний; покупателя искали через тендер. Purmo его не назвала; '
     'по ЕГРЮЛ 13 сентября 2024 года 100% ООО «Евра» (Evroradiators LLC) перешли от нидерландской Euroradiators '
     'Holding B.V. к АО «Иннова Групп».'),
    ('gde2618e8', 'law.appr',
     'Сделку согласовывала подкомиссия правительственной комиссии по контролю за осуществлением иностранных '
     'инвестиций.',
     'Сделку согласовала подкомиссия Правительственной комиссии по контролю за иностранными инвестициями.'),
    ('g0c7ad0fb', 'eco.val',
     'Инвестиционный директор УК «Тетис Кэпитал» Ольга Селюгина оценивает затраты фонда на строительство склада в '
     '4–4,5 млрд ₽, директор департамента складской и промышленной недвижимости Remain Александр Федоров — в '
     '4,5–5 млрд ₽.',
     'Ольга Селюгина, инвестиционный директор УК «Тетис Кэпитал», считает, что склад обойдется фонду в 4–4,5 '
     'млрд ₽; Александр Федоров, директор департамента складской и промышленной недвижимости Remain, называет '
     '4,5–5 млрд ₽.'),
    ('gde2618e8', 'eco.context',
     'Производственная часть бизнеса — ООО Evroradiators, радиаторный завод в Энгельсе.',
     'Производственная часть бизнеса — радиаторный завод в Энгельсе, ООО «Евра» (в отчетах Purmo — Evroradiators '
     'LLC).'),
    ('gde2618e8', 'events.0.note',
     'неназванной российской инвестиционной компании',
     'российской инвестиционной компании, по ЕГРЮЛ — АО «Иннова Групп»'),
    ('g9878a8ba', 'law.struct',
     'Покупателя учредил руководитель российского бизнеса, который управляет им больше 15 лет. В апреле 2024 года '
     'ООО «Подряд» вышло из участников, и Мошников остался единственным владельцем.',
     'ООО «Подряд» в декабре 2022 года учредил Мошников — руководитель российского бизнеса, который управляет им '
     'больше 15 лет; ему принадлежали 100% общества.'),
    ('g9878a8ba', 'eco.context',
     'а в 2024 году сменило имя на «Красные машины».',
     'а в 2024 году сменило имя на «Красные машины». В августе 2024 года ООО «Подряд» присоединили к самой '
     'компании, и с 19 августа 2024 года, по ЕГРЮЛ, Артур Мошников — ее единственный участник.'),
    ('g9878a8ba', 'eco.rationale',
     'Главной задачей в компании называли решение',
     'Гендиректор группы Миа Мантсинен называла главной задачей решение'),
    ('g05d87236', 'eco.rationale',
     'Продавец давно искал выход из российского бизнеса: по словам гендиректора «InfoLine-аналитики» Михаила '
     'Бурмистрова, для Gallina Blanca он перестал быть стратегическим и приносил невысокую маржу. Из-за дорогой '
     'валюты выросла цена импортных ингредиентов, а в 2022 году прибавились трудности с ввозом. Для покупателя '
     'российский рынок, наоборот, стратегически важен: HYSG Group получила завод Gallina Blanca в городе Бор '
     'Нижегородской области.',
     'По словам гендиректора «InfoLine-аналитики» Михаила Бурмистрова, для Gallina Blanca российский бизнес давно '
     'перестал быть стратегическим и приносил невысокую маржу, поэтому компания давно рассматривала его продажу; '
     'для владельца «Доширака», напротив, российский рынок стратегический.'),
    ('g05d87236', 'eco.context',
     'не состоялась из-за проблем с проведением платежей на фоне западных санкций.',
     'не состоялась из-за проблем с проведением платежей на фоне западных санкций. Из-за дорогой валюты у '
     'продавца подорожали импортные ингредиенты, а в 2022 году добавились трудности с ввозом. HYSG Group получила '
     'завод Gallina Blanca в городе Бор Нижегородской области.'),
    ('g60130b7f', 'eco.val',
     'около 70 млрд ₽ Управляющий партнер',
     'около 70 млрд ₽. Управляющий партнер'),
)

# (профиль, поле, было, стало)
PROFILES = (
    ('gc62826d0', 'desc',
     'Строящийся склад класса А площадью 64-66,4 тыс. кв. м в логистическом парке «NK Домодедово-1» на юге Москвы, '
     'в Домодедово.',
     'Строящийся склад класса А площадью 64–66,4 тыс. кв. м в логистическом парке «NK Домодедово-1» на юге Москвы, '
     'в Домодедово.'),
)

_REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py), 13 декабря 2026 года: '
NOTES = {
    'gde2618e8': {'checked': {'registry_owners': _REG + (
        'ООО «Евра» (ИНН 6449074016, ОГРН 1146449002370, Энгельс, регистрация 23.06.2014) — Evroradiators LLC из '
        'отчета Purmo: 23.06.2014 «Бош Термотехнологи Незерландс Холдинг Б.В.» / «Еврорадиаторы Холдинг Б.В.» 100%; '
        '13.09.2024 → АО «Иннова Групп» (ИНН 7707482129) 100%. Вторая компания, ZAO EVRA Varme RUS, — АО: '
        'акционеров ЕГРЮЛ не показывает, по-русски ее имени в подсказках ФНС нет. Покупатель — АО «Иннова Групп» '
        '(ОКВЭД 64.99.3, инвестиционная компания); его акционеров реестр не показывает.')}},
    'g9878a8ba': {'checked': {'registry_owners': _REG + (
        'ООО «Красные машины», до 2024 года ООО «Мантсинен» (ИНН 4707014277): с 2015 года АО «Мантсинен Груп Лтд '
        'Ою» 100%; 28.12.2023 — ООО «Подряд» (ИНН 7838110244) 99,8% и Артур Мошников 0,2%; 26.04.2024 начата '
        'реорганизация в форме присоединения, 07.08.2024 завершена; 19.08.2024 Мошников 100%. ООО «Подряд»: '
        'создано 13.12.2022, Мошников 100% и гендиректор; прекращено 07.08.2024 присоединением. Продавец — '
        'Mantsinen Group, покупатель — ООО «Подряд», дата — 28.12.2023; капитал при сделке не увеличивался.')},
        'no_profile': {'buyer': (
            'ООО «Подряд» (ИНН 7838110244, ОГРН 1227800161071, API-ФНС): создано 13.12.2022 Артуром Мошниковым '
            '(100%, гендиректор), 07.08.2024 прекращено присоединением к ООО «Красные машины». Общество для одной '
            'покупки, больше не существует — профиль не заводим, сторона текстом (вычитка 13 декабря 2026).')}},
    'g05d87236': {'checked': {'registry_owners': _REG + (
        'АО «Юроп Фудс ГБ», сейчас АО «Доширак Нижний» (ИНН 5246015302): с 2002 года учредители «Препаратос '
        'Алиментисиос С.А.» и «Сугеме С.А.» (GBFoods); 25.10.2022 → «Эйчуайэсджи Пте. Лтд.» (HYSG). Дата — день '
        'записи ЕГРЮЛ, date_basis: registry.')}},
}
DROP_NOTES = (('gde2618e8', 'no_profile', 'buyer'),)

REGISTRY_ROWS = (
    ('@innova', INNOVA_INN,
     'Вычитка r1213a (2026-12-13), карточка gde2618e8: АО «Иннова Групп» (ОГРН 1237700033592, регистрация '
     '19.01.2023) — по ЕГРЮЛ с 13.09.2024 единственный участник ООО «Евра» (ИНН 6449074016), завода Purmo в '
     'Энгельсе. ИНН совпал в API-ФНС, Saby (sbis.ru/contragents/7707482129) и OpenSanctions ru-inn-7707482129 '
     '(данные НРД).'),
)


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _get(c, field):
    cur = c
    for part in field.split('.'):
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = (cur or {}).get(part)
    return cur


def _set(c, field, value):
    parts = field.split('.')
    cur = c
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    if value is None:
        cur.pop(parts[-1], None)
    else:
        cur[parts[-1]] = value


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


def innova_id(data):
    for cid, p in data['companies'].items():
        if p.get('name') == INNOVA['name']:
            return cid
    import accept_card
    return accept_card._new_profile_id(data, INNOVA['name'])


def apply(data):
    import fact_edit_guard
    n = 0
    pid = innova_id(data)
    if pid not in data['companies']:
        data['companies'][pid] = dict(INNOVA)
        n += 1
    mk = data.setdefault('match_keys', {})
    if mk.get(pid) != INNOVA_KEYS and pid not in mk:
        mk[pid] = list(INNOVA_KEYS)
        n += 1
    for cid, field, old, new in REPLACE:
        c = _card(data, cid)
        text = _get(c, field) or ''
        if new in text and (old not in text or old in new):
            continue
        assert text.count(old) == 1, (cid, field, old[:60])
        if not field.startswith('events.'):
            _absorb(c, field)
        _set(c, field, text.replace(old, new))
        n += 1
    for cid, field, old, new, quote, url in FACTS:
        new = pid if new == NEW_BUYER else new
        c = _card(data, cid)
        if _get(c, field) != new:
            assert _get(c, field) == old, (cid, field, _get(c, field))
            _absorb(c, field)
            _set(c, field, new)
            fact_edit_guard.log(c, field, new, quote, url, BY, DAY)
            n += 1
    for cid, field, old, new in PLAIN:
        c = _card(data, cid)
        if _get(c, field) != new:
            assert _get(c, field) == old, (cid, field, _get(c, field))
            _set(c, field, new)
            n += 1
    for p_id, field, old, new in PROFILES:
        p = data['companies'][p_id]
        if p.get(field) != new:
            assert p.get(field) == old, (p_id, field, p.get(field))
            p[field] = new
            n += 1
    for cid, notes in NOTES.items():
        n += _merge(_card(data, cid).setdefault('accepted_notes', {}), notes)
    for cid, part, key in DROP_NOTES:
        sec = (_card(data, cid).get('accepted_notes') or {}).get(part)
        if isinstance(sec, dict) and key in sec:
            del sec[key]
            if not sec:
                del _card(data, cid)['accepted_notes'][part]
            n += 1
    return n


def registry_block(data):
    """Строки реестра ИНН, которых еще нет (fns_registry.by_company_id)."""
    import importlib
    import fns_registry
    importlib.reload(fns_registry)
    have = fns_registry.by_company_id()
    rows = []
    for cid, inn, reason in REGISTRY_ROWS:
        cid = innova_id(data) if cid == '@innova' else cid
        if cid not in have:
            rows.append((cid, inn, reason))
    if not rows:
        return ''
    out = ['# Вычитка r1213a — 2026-12-13 (pipeline/archive/2026-12/reread_r1213a.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-13\'},')
    out.append(']')
    return '\n'.join(out) + '\n\n'


def main(write):
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = apply(data)
    block = registry_block(data)
    if not n and not block:
        print('Уже применено.')
        return 0
    if n:
        mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
        bad = fact_edit_guard.unbacked(old, data)
        assert not bad, bad
    if not write:
        print('Сухой прогон: %d правок, новый профиль покупателя: %s, строк реестра ИНН: %d. Запись — с ключом '
              '--write.' % (n, innova_id(data), block.count('company_id')))
        return 0
    if n:
        fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
        fresh = json.loads(fresh_raw)
        apply(fresh)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
        data = fresh
    if block:
        reg = os.path.join(ROOT, 'pipeline', 'fns_registry.py')
        src = open(reg, encoding='utf-8').read()
        anchor = 'def by_company_id('
        assert src.count(anchor) == 1
        with open(reg, 'w', encoding='utf-8') as f:
            f.write(src.replace(anchor, block + anchor))
    print('ЗАПИСАНО: %d правок, профиль %s, строк реестра ИНН: %d.' % (n, innova_id(data), block.count('company_id')))
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
