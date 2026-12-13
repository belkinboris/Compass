# -*- coding: utf-8 -*-
"""Вычитка 12 декабря 2026, партия r1212a: правки, которые таблица FIXES не принимает.

Доказательства (тексты статей — data/inbox/triage/sources_2026-12-12_r1212a.json; реестр —
API-ФНС через pipeline/fns_owners.py, 12 декабря 2026):

g09089c32 (VK / YClients)
  date: «2023-12-20» (день объявления VK) → «2023-12-27», date_basis announcement → registry.
    ЕГРЮЛ ООО «Уайклаентс» (ИНН 7708274185): 27.12.2023 «Пелетино Лимитед» 100% → ООО «Компания ВК» 100%.
    Пресс-релиз VK 20.12.2023 — «объявляет о приобретении»; CNews: «Сделка была завершена в конце 2023 г.»
  law.struct: «Сделку завершили в конце 2023 года. По реестру, с начала 2018 года единственным участником
    ООО «Уайклаентс» была кипрская Peletino.» → механика по ЕГРЮЛ: долю получило ООО «Компания ВК»,
    Peletino Limited — единственный участник с марта 2018 года (запись 16.03.2018, «с начала 2018» — неточно).
  профиль gf730ca1e (YClients): ИНН 7708274185 — API-ФНС (поиск по имени: одно общество, регистрация
    27.11.2015, участники — основатели, которых называет vc.ru, затем Peletino, как в CNews) и
    OpenSanctions ru-inn-7708274185 (ООО «УАЙКЛАЕНТС»); Интерфакс 951796: общество зарегистрировано в
    ноябре 2015 года. Две независимые базы совпали.
  профиль g817924c8 (Peletino): описание «через которую основатели и инвесторы владели сервисом» — в
    источниках нет; «с начала 2018 года» — по реестру с 16.03.2018. Описание — по реестру.

ge42606a4 (ЗПИФ «ТКИ-СКАЙ» / Twinby)
  law.struct: «у ООО «Управляющая компания Восход» — 7,98% (с февраля 2025 года)» → по ЕГРЮЛ с 05.02.2025
    участник — инвестиционное товарищество (управляющий товарищ ООО «УК Восход»), 10%; сумма всех долей
    в реестре сходится в 100% только с 10%.
  title: «ЗПИФ «ТКИ-СКАЙ» купил 9,72% сервиса знакомств Twinby» → «ЗПИФ «ТКИ-СКАЙ» купил 9,72% Twinby»
    (род занятий предмета — не в заголовок, docs/card_title.md, 9 ноября 2026).

gb5c49ac1 (ТЦ «Европолис Ростокино»)
  eco.context: «У девелопера он известен под старым именем «Золотой Вавилон».» → «Раньше он назывался
    «Золотой Вавилон».» (ПРАЙМ, РИА Недвижимость: «ранее – "Золотой Вавилон"»; про девелопера — нигде).

  events[1].note: подпись этапа почти дословно повторяла заметку mergers.ru — пересказана своими словами.

g8aea35e0 («Полярный литий»): правок нет; в checked.registry_owners — история участников ЕГРЮЛ
  (находка registry_owners_unchecked).

    python3 pipeline/archive/2026-12/reread_r1212a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_r1212a.py --write
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'pipeline', 'ingest'))

BY, DAY = 'вычитка r1212a, 12.12.2026', '2026-12-12'

EGR_YC = 'https://api-fns.ru/api/egr?req=7708274185'
EGR_TW = 'https://api-fns.ru/api/egr?req=9703149191'
RUSVEN = 'https://t.me/rusven/7837'

Q_YC = ('2023-12-27 | было: КОМПАНИЯ "ПЕЛЕТИНО ЛИМИТЕД" 100% | стало: ООО "КОМПАНИЯ ВК" (ИНН 7714789489) 100% '
        '(ООО "УАЙКЛАЕНТС", ИНН 7708274185)')
Q_TW_TITLE = ('В состав учредителей сервиса знакомств Twinby вошел ЗПИФ “ТКИ-СКАЙ” по управлением УК “ТКИ капитал”. '
              'Согласно данным Rusprofile , фонд получил 9,72% компании.')

# (карточка, поле, было, стало, цитата, адрес)
FACTS = (
    ('g09089c32', 'date', '2023-12-20', '2023-12-27', Q_YC, EGR_YC),
    ('g09089c32', 'date_basis', 'announcement', 'registry', Q_YC, EGR_YC),
    ('ge42606a4', 'title', 'ЗПИФ «ТКИ-СКАЙ» купил 9,72% сервиса знакомств Twinby', 'ЗПИФ «ТКИ-СКАЙ» купил 9,72% Twinby',
     Q_TW_TITLE, RUSVEN),
)
LOGGED = ('date', 'title')

# (карточка, поле, было, стало) — замена куска прозы
REPLACE = (
    ('g09089c32', 'law.struct',
     'Сделку завершили в конце 2023 года. По реестру, с начала 2018 года единственным участником ООО «Уайклаентс» '
     'была кипрская Peletino.',
     'По ЕГРЮЛ, 100% долей ООО «Уайклаентс» перешли к ООО «Компания ВК» из группы VK от кипрской Peletino '
     'Limited — единственного участника общества с марта 2018 года.'),
    ('ge42606a4', 'law.struct',
     'у ООО «Управляющая компания Восход» — 7,98% (с февраля 2025 года)',
     'у инвестиционного товарищества под управлением ООО «Управляющая компания Восход» — 10% (с февраля 2025 года)'),
    ('gb5c49ac1', 'eco.context',
     'У девелопера он известен под старым именем «Золотой Вавилон».',
     'Раньше он назывался «Золотой Вавилон».'),
)

# (карточка, индекс этапа, было, стало) — подпись этапа своими словами (verbatim / near_copy)
EVENT_NOTES = (
    ('gb5c49ac1', 1,
     'Максим Левченко, владелец крупного торгового центра «Европолис Ростокино» на северо-востоке Москвы, объявил, '
     'что готов его продать. Левченко объяснил, что провел здесь несколько ярких лет, а теперь у него другие планы.',
     'Левченко сообщил о готовности обсуждать продажу «Европолиса Ростокино» и сослался на новые планы; покупатель '
     'и цена не названы.'),
)

# (профиль, поле, было, стало)
PROFILES = (
    ('g817924c8', 'desc',
     'Кипрская компания, через которую основатели и инвесторы владели сервисом онлайн-записи YClients. По реестру, '
     'с начала 2018 года была единственным участником ООО «Уайклаентс».',
     'Кипрская компания Peletino Limited. По ЕГРЮЛ, с марта 2018 года до декабря 2023 года — единственный участник '
     'ООО «Уайклаентс» (сервис онлайн-записи YClients).'),
    ('gf730ca1e', 'legal_short', None, 'ООО «Уайклаентс»'),   # правовая форма по реестру (ИНН 7708274185)
)

_REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py), 12 декабря 2026 года: '
NOTES = {
    'g09089c32': {'checked': {'registry_owners': _REG + (
        'ООО «Уайклаентс» (ИНН 7708274185, ОГРН 5157746100716): 27.11.2015 — основатели (Петров, Шестаков, '
        'Луцевич, Петрик, Морейнис, ООО «Агентство цифровых решений»); 15.11.2017 вошла «Пелетино Лимитед» '
        '10,714%; 16.03.2018 — «Пелетино Лимитед» 100%; 27.12.2023 → ООО «Компания ВК» (ИНН 7714789489) 100%. '
        'Продавец — Peletino, покупатель — компания группы VK; капитал не увеличивался.'),
        'date_not_in_source': (
        'VK объявил о покупке 20.12.2023, CNews — «завершена в конце 2023 г.»; день — 27.12.2023, запись ЕГРЮЛ '
        'о переходе 100% долей к ООО «Компания ВК» (date_basis: registry, вычитка 12 декабря 2026).')}},
    'ge42606a4': {'checked': {'registry_owners': _REG + (
        'ООО «Твинби» (ИНН 9703149191): 29.06.2023 Климов 100%; 05.02.2025 — Климов 62,38%, Талеон-Инвест 10,05%, '
        'инвестиционное товарищество (управляющий товарищ ООО «УК Восход») 10%, Impact Capital 8,01%, Бартенева '
        '6,7%, «Твин Инвест» 1,75%, «Би Инвест» 1,11%, Лебедев; 27.05.2025 Климов 62,43%, Талеон-Инвест 10%; '
        '09.11.2026 Климов 52,57%, вошли ПИФ под управлением ООО «ТКИ Капитал» 9,72% и АО «Восход-Твинби» 0,14% — '
        'доли остальных не изменились, продавец — Климов.')}},
    'g8aea35e0': {'checked': {'registry_owners': _REG + (
        'ООО «Полярный литий» (ИНН 9709083109, ОГРН 1227700407538): создано 11.07.2022 — АО «Росатом Недра» 50% и '
        'ООО «НН Технические сервисы» (группа «Норникеля») 50%; 19.11.2024 долю «Норникеля» держит ООО «Центр '
        'развития инвестиций» 50%, у «Росатом Недра» — 50% (запись 21.01.2025, вместе с увеличением капитала). '
        'Продажи долей посторонним не было: СП учреждено двумя участниками поровну.')}},
}
DROP_NOTES = (('g09089c32', 'no_inn', 'target'),)

REGISTRY_ROWS = (
    ('gf730ca1e', '7708274185',
     'Вычитка r1212a (2026-12-12): ООО «Уайклаентс» (ОГРН 5157746100716, регистрация 27.11.2015) — юрлицо '
     'YClients по Интерфаксу 951796 и CNews; API-ФНС: участники — основатели, которых называет vc.ru, с 2018 года '
     '«Пелетино Лимитед» (как в CNews), с 27.12.2023 ООО «Компания ВК»; OpenSanctions ru-inn-7708274185 — то же '
     'общество.'),
)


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


def apply(data):
    import fact_edit_guard
    n = 0
    for cid, field, old, new in REPLACE:
        c = _card(data, cid)
        text = _get(c, field) or ''
        if new in text and old not in text:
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
                fact_edit_guard.log(c, field, new, quote, url, BY, DAY)
            n += 1
    for cid, idx, old, new in EVENT_NOTES:
        e = _card(data, cid)['events'][idx]
        if e.get('note') != new:
            assert e.get('note') == old, (cid, idx, e.get('note'))
            e['note'] = new
            n += 1
    for pid, field, old, new in PROFILES:
        p = data['companies'][pid]
        if p.get(field) != new:
            assert p.get(field) == old, (pid, field, p.get(field))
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


def registry_block():
    """Строки реестра ИНН, которых еще нет (fns_registry.by_company_id)."""
    import importlib
    import fns_registry
    importlib.reload(fns_registry)
    have = fns_registry.by_company_id()
    rows = [r for r in REGISTRY_ROWS if r[0] not in have]
    if not rows:
        return ''
    out = ['# Вычитка r1212a — 2026-12-12 (pipeline/archive/2026-12/reread_r1212a.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-12\'},')
    out.append(']')
    return '\n'.join(out) + '\n\n'


def main(write):
    import fact_edit_guard
    import mass_edit_guard
    path = os.path.join(ROOT, 'static', 'data', 'deals_promoted.json')
    raw = open(path, encoding='utf-8').read()
    old, data = json.loads(raw), json.loads(raw)
    n = apply(data)
    block = registry_block()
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
        apply(fresh)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    if block:
        reg = os.path.join(ROOT, 'pipeline', 'fns_registry.py')
        src = open(reg, encoding='utf-8').read()
        anchor = 'def by_company_id('
        assert src.count(anchor) == 1
        with open(reg, 'w', encoding='utf-8') as f:
            f.write(src.replace(anchor, block + anchor))
    print('ЗАПИСАНО: %d правок, строк реестра ИНН: %d.' % (n, block.count('company_id')))
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv[1:]))
