# -*- coding: utf-8 -*-
"""Вычитка 14 декабря 2026, партия r1214b (тексты статей — data/inbox/triage/sources_2026-12-14_r1214b.json;
истории участников — pipeline/fns_owners.py <ИНН>, без --write; их вывод сохранен в тот же файл источников).

Десять карточек досье, все «изменены после проверки». Адреса src открыты 14 декабря 2026 года (httpx с обычным
браузерным User-Agent; dp.ru — текст из разметки articleBody; Telegram — через t.me/s), datanewton.ru — через
WebFetch (скрипту рвет соединение). mergers.ru (только discovery_src у g30404c73) — 503, в src его нет.

Было → стало:
gfa56e747 («КВС» / «Невская мануфактура»): из «Условий» сняты две фразы, дословно повторявшие «Дополнительно» и
  «Контекст» (восстановление корпусов после пожара 2021 года; корпус — памятник, сильно пострадал в апреле 2021).
gb82efd9f («Медскан» / 49% «Медскан Лаб»): в «Оценке» «„Профиль“ писал, что, по данным аудитора Kept… по
  предположению издания, речь идет о доле в ООО «Медскан Лаб»» → слова аудитора из отчетности без пересказа
  издания (Профиль: «Компания находится в процессе согласования сделки со стратегическим инвестором…»); описание
  профиля «Медскан Лаб»: «с октября 2025 года на 100% принадлежит АО «Медскан»» → 51% / 49% с 25.11.2026 (ЕГРЮЛ).
ge7003718 («Хай Айленд Лимитед» / «РЕ Трэйдинг»): «Показатели»: «чистая прибыль — 223,2 млн ₽» за 2024 год
  (СПАРК в пересказе New Retail) → отчетность ГИР БО (2024 — убыток 3,63 млрд ₽, 2025 — выручка 31,4 млрд ₽, убыток
  628,1 млн ₽) и версия СПАРК рядом; в «Как устроена сделка» — расхождение даты записи: ФНС 13.11.2026, datanewton
  16.11.2026 (дата карточки не тронута — docs/card_status_dates.md, «Дата»); источник — страница реестра ФНС.
gc816c617 («Красная звезда»): «Цель сделки» «Покупателя на свою долю Сибирцев не нашел. Эксперты допускают…» →
  «—» (стороны мотив не называли, Сибирцев на вопросы не ответил; версия безымянных экспертов — в «Контекст» как
  версия); профилю ИНН 7805761120 (ООО «ПКО «Красная звезда»», ОГРН 1207800000033) — разовый скрипт
  g46_scripts_2026_11_27.py его не донес до базы; заметки о реестре.
g9b852635 («Эталон» / Нагатинская пойма): «По данным телеграм-канала „Стройки — и точка“» → «По неофициальным
  данным»; из «Дополнительно» снята чужая история (переговоры с «Догмой» о «Шагале»).
g74f067d8 (ФРИИ / Semantica AI): заголовок «ФРИИ проинвестировал в проект Semantica AI» → «ФРИИ купил 13,64%
  Semantica AI» («проинвестировал в проект» — только деньги без доли; Русский венчур: «в обмен на 13,64%
  компании»); «первая инвестиционная сделка ФРИИ в российском GEO-сегменте» → «до ФРИИ ни один венчурный
  фонд не вкладывался в российские GEO-сервисы» (CNews: «первая инвестиционная сделка венчурного фонда в российском GEO-сегменте»).
g25aaf2c0 («Дэнир» / Пятницкая, 15): дата «2026-11-23» (день статьи РИА) → «2026»: день торгов источники не
  называют (РБК: «торги назначены на 6 ноября»; РИА и «Москвич Mag» 23.11 — только итог), основание даты снято.
g73b6378c, gba506a58, g30404c73 — правок нет.

Запуск: python3 pipeline/archive/2026-12/reread_r1214b.py [--write]
"""

DAY = '2026-12-14'
BY = 'вычитка r1214b'

# ---------------------------------------------------------------- адреса и цитаты
TG_RUSVEN = 'https://t.me/rusven/7869'
Q_SEMANTICA = 'Антона Коченевского и Леонида Довбенко привлек 15 млн рублей от ФРИИ в обмен на 13,64% компании'
RBC_PYAT = 'https://realty.rbc.ru/news/6aad0fe739f83eb70d0c9aec'
Q_PYAT = 'Заявки на участие в торгах принимаются до 26 октября, сами торги назначены на 6 ноября.'
FNS_RE = 'https://projectcompass.ru/api/companies/g03e5be54/fns'

TITLE_SEM_OLD = 'ФРИИ проинвестировал в проект Semantica AI'
TITLE_SEM_NEW = 'ФРИИ купил 13,64% Semantica AI'

FIN_RE_OLD = ('По данным «СПАРК», выручка «РЕ Трэйдинг» за 2024 год — 49,4 млрд ₽, чистая прибыль — 223,2 млн ₽. По '
              'словам Олега Войцеховского, управляющего директора Российского совета торговых центров, за 2025 год '
              'компания потеряла около 37% выручки — она опустилась до 31 млрд ₽.')
FIN_RE_NEW = ('По данным ГИР БО, выручка ООО «РЕ Трэйдинг» за 2025 год — 31,4 млрд ₽ (за 2024 год — 49,4 млрд ₽), '
              'чистый убыток — 628,1 млн ₽ (за 2024 год — убыток 3,63 млрд ₽). В «СПАРК» итог 2024 года другой — '
              'чистая прибыль 223,2 млн ₽. По расчету Олега Войцеховского из Российского совета торговых центров, за 2025 '
              'год компания лишилась около 37% выручки.')

RAT_KZ_OLD = ('Покупателя на свою долю Сибирцев не нашел. Эксперты допускают, что отдать долю обществу его подтолкнули '
              'в том числе более жесткие с 2024 года правила для капитала коллекторских агентств: как в банках, о '
              'покупке или продаже больше 10% уставного капитала теперь нужно сообщать регулятору, для коллекторов '
              'это ФССП.')

# ---------------------------------------------------------------- факты (поле целиком)
FIELD_EDITS = [
 ('g74f067d8', 'title', TITLE_SEM_OLD, TITLE_SEM_NEW, Q_SEMANTICA, TG_RUSVEN),
 ('g25aaf2c0', 'date', '2026-11-23', '2026', Q_PYAT, RBC_PYAT),
]
PLAIN = [
 ('g25aaf2c0', 'date_basis', 'publication', None),
 ('g25aaf2c0', 'events.0.date', '2026-11-23', '2026'),
 ('ge7003718', 'eco.target_fin', FIN_RE_OLD, FIN_RE_NEW),
 ('gc816c617', 'eco.rationale', RAT_KZ_OLD, '—'),
]
SRC_ADD = [
 ('ge7003718', 'ЕГРЮЛ и отчетность ООО «РЕ Трэйдинг» (сведения ФНС)', FNS_RE),
]

# ---------------------------------------------------------------- проза: (карточка, поле, старый кусок, новый)
TEXT_EDITS = [
 ('gfa56e747', 'law.terms',
  'ГК «КВС» планирует восстановить исторические корпуса фабрики, пострадавшие при пожаре 2021 года. ', ''),
 ('gfa56e747', 'law.terms',
  ' Этот корпус — памятник регионального значения, и в апреле 2021 года огонь сильно его повредил.', ''),
 ('gb82efd9f', 'eco.val',
  'Еще в июле, до объявления сделки, «Профиль» писал, что, по данным аудитора Kept в отчетности «Медскана» по '
  'МСФО за 2025 год, группа согласовывает со стратегическим инвестором продажу неконтролирующей доли в одной из '
  'дочерних компаний не меньше чем за 4,9 млрд ₽; по предположению издания, речь идет о доле в ООО «Медскан Лаб».',
  'Аудитор Kept в отчетности «Медскана» по МСФО за 2025 год указал, что группа согласовывает со стратегическим '
  'инвестором продажу неконтролирующей доли в одной из дочерних компаний не меньше чем за 4,9 млрд ₽; в какой '
  'именно, отчетность не называет.'),
 ('ge7003718', 'law.struct',
  'расхождение между пресс-релизом и реестром не устранено.',
  'расхождение между пресс-релизом и реестром не устранено. Дата перехода 95% в выгрузках реестра разная: по '
  'сведениям ФНС запись внесена 13 ноября 2026 года, по данным сервиса datanewton — 16 ноября.'),
 ('gc816c617', 'eco.context',
  'Другие совладельцы — гендиректор Ефим Котов и Александр Лопаницын (30%).',
  'Другие совладельцы — гендиректор Ефим Котов и Александр Лопаницын (30%).\n\nЭксперты рынка допускают, что '
  'отдать долю обществу Евгения Сибирцева подтолкнули в том числе более жесткие с 2024 года правила для капитала '
  'коллекторских агентств: как в банках, о покупке или продаже больше 10% уставного капитала теперь нужно '
  'сообщать регулятору — для коллекторов это ФССП.'),
 ('g9b852635', 'law.terms',
  'По данным телеграм-канала «Стройки — и точка», сверх', 'По неофициальным данным, сверх'),
 ('g9b852635', 'extra',
  ' С краснодарской «Догмой» он когда-то вел переговоры о части «Шагала», однако до сделки дело не дошло.', ''),
 ('g74f067d8', 'eco.context',
  'это первая инвестиционная сделка ФРИИ в российском GEO-сегменте.',
  'до ФРИИ ни один венчурный фонд не вкладывался в российские GEO-сервисы.'),
]

# ---------------------------------------------------------------- профили: (id, поле, старое, новое)
PROFILE_EDITS = [
 ('g6288a1cc', 'desc',
  'Холдинговая компания группы «Медскан» (медицинские клиники и лаборатории); с октября 2025 года на 100% '
  'принадлежит АО «Медскан». Юрлицо — ООО «Медскан Лаб», Москва.',
  'Холдинговая компания лабораторной сети KDL группы «Медскан». С 25 ноября 2026 года 51% принадлежит АО '
  '«Медскан», 49% — комбинированному ЗПИФ «ПроектИнвест Плюс» под управлением ООО «УК «Капитал Инвест '
  'Менеджмент». Юрлицо — ООО «Медскан Лаб», Москва.'),
 ('g67fc5479', 'legal_short', None, 'ООО ПКО «Красная звезда»'),
]

# ---------------------------------------------------------------- заметки
REG = 'История участников ЕГРЮЛ по API-ФНС (pipeline/fns_owners.py) проверена 14 декабря 2026 года: '
NOTES = {
 'gc816c617': {
  'checked': {'registry_owners': REG + (
     'ООО «ПКО «Красная звезда»» (ИНН 7805761120, ОГРН 1207800000033): 09.01.2020 — Андрей Витер 20%, Ефим Котов '
     '20%, Александр Лопаницын 30%, Евгений Сибирцев 30% (тот же состав, что в статье «Делового Петербурга» 2020 '
     'года); 16.07.2024 доля Витера перешла к Котову (40%); 03.11.2026 Сибирцев выбыл, его 30% записаны на само '
     'общество. Дата карточки и продавец — по реестру.')},
  'no_profile': {'seller': (
     'Евгений Сибирцев — физическое лицо (выходящий участник, 30%), профиль физлицу не заводится; выбыл из '
     'участников 3 ноября 2026 года по ЕГРЮЛ (API-ФНС, 14 декабря 2026 года).')}},
 'ge7003718': {'checked': {'registry_owners': REG + (
     'ООО «РЕ Трэйдинг» (ИНН 7725776121): 30.06.2022 вышла АО «ЛПП», вошли Far East Services FZCO 95% и Анна '
     'Пилюгина 5%; 02.03.2023 5% Пилюгиной у «Дженерал Консалтинг Сервисиз-ФЗКО»; 95% Far East Services FZCO '
     'перешли «Хай Айленд Лимитед» — в выгрузке ФНС запись от 13.11.2026, у datanewton от 16.11.2026 (дата карточки '
     '16.11.2026 оставлена, расхождение — в «Как устроена сделка»). Отчетность ГИР БО: 2024 — выручка 49 365 913 '
     'тыс. ₽, чистый убыток 3 629 239 тыс.; 2025 — выручка 31 418 783 тыс., чистый убыток 628 122 тыс.')}},
 'g25aaf2c0': {'checked': {'date': (
     'День торгов источники не называют: РБК Недвижимость (18.09.2026) — «торги назначены на 6 ноября»; РИА '
     'Недвижимость и «Москвич Mag» (обе 23.11.2026) сообщают итог без даты аукциона; поиск по «Росэлторгу» и '
     'инвестиционному порталу Москвы протокол не нашел (14 декабря 2026 года). Дата — годом.')}},
}
DROP_NOTES = [
 ('gc816c617', 'no_inn', 'target'),
]

REGISTRY_ROWS = (
 ('g67fc5479', '7805761120',
  'Вычитка r1214b (2026-12-14): ООО «ПКО «Красная звезда»» (Санкт-Петербург, ОГРН 1207800000033, регистрация '
  '09.01.2020) — по ЕГРЮЛ (API-ФНС) участники Андрей Витер, Ефим Котов (по 20%), Александр Лопаницын и Евгений '
  'Сибирцев (по 30%) — тот же состав, что в «Деловом Петербурге» (05.08.2020 и 13.11.2026: «первоначально у '
  '„Красной звезды“ было четыре учредителя»); 03.11.2026 доля Сибирцева перешла обществу, как в статье 13.11.2026.'),
)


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
           | {e[0] for e in DROP_NOTES} | {e[0] for e in SRC_ADD})
    before = {cid: copy.deepcopy(_card(data, cid)) for cid in ids}
    comps = data['companies']
    for pid, field, old, new in PROFILE_EDITS:
        p = comps[pid]
        if p.get(field) == new:
            continue
        assert p.get(field) == old, (pid, field, p.get(field))
        p[field] = new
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
    out = ['# Вычитка r1214b — 2026-12-14 (pipeline/archive/2026-12/reread_r1214b.py).', 'REGISTRY += [']
    for cid, inn, reason in rows:
        out.append('    {"company_id": %r, "decision": "confirmed", "inn": %r,' % (cid, inn))
        out.append('     "reason": %r,' % reason)
        out.append('     "date": \'2026-12-14\'},')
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
