# -*- coding: utf-8 -*-
"""Вычитка 24 декабря 2026, партия k1224a: правки, которые таблица FIXES не принимает (перестановка фраз в прозе,
первый источник, привязка предмета к профилю, заметки, запись реестра ИНН банка). Было → стало и доказательства —
докстрока pipeline/ingest/fixes/reread_2026_12_24_k1224a.py; тексты статей —
data/inbox/triage/sources_2026-12-24_k1224a.json; реестр — pipeline/fns_owners.py 7744000302 (24.12.2026, без --write).

    python3 pipeline/archive/2026-12/reread_k1224a.py            # сухой прогон
    python3 pipeline/archive/2026-12/reread_k1224a.py --write
"""

DAY = '2026-12-24'
BY = 'вычитка k1224a'
CID = 'c61052e8d'

# ---------------------------------------------------------------- c61052e8d (RBI / российский Райффайзенбанк)
# 1. Первоисточник. Frank Media и Inc. Russia 23.05.2023 пересказывают Reuters («пишет Reuters со ссылкой на трех
#    источников», «сообщает Reuters»). Сама заметка Reuters открыта в перепечатке Yahoo Finance: «VIENNA/FRANKFURT
#    (Reuters) - Raiffeisen Bank International (RBI) is stepping up moves to hand its money-spinning Russian arm to
#    shareholders». Ставится первой в src (docs/card_reading.md, «Агрегатор пересказал чужую статью»).
REUTERS = ['Reuters', 'https://ca.finance.yahoo.com/news/austrias-raiffeisen-attempts-last-ditch-060647475.html']

# 2. Предмет — профилем. Профиль g39cb6128 «Райффайзенбанк» (описание: российский банк, «дочка» RBI) уже стоит
#    предметом в g1b5e8ab8; здесь предмет был текстом (находка party_unlinked:target). asset не меняется.
TARGET = 'g39cb6128'
Q_TARGET = ('Raiffeisen would "continue to progress potential transactions which would result in the sale or spin-off '
            'of Raiffeisenbank Russia"')

# 3. eco.context. (а) «Reuters называл возможным покупателем…» — пересказ прессы с названием агентства в прозе
#    (WRITING_BRIEF.md, «Без пересказа прессы»): «по неофициальным данным». «Коммерсантъ» 23.12.2026: «Агентство
#    Reuters называло Lavrentyev Group из Казахстана возможным покупателем российской «дочки» австрийского банка».
#    (б) «с ней Lavrentyev Group может вести переговоры» — «с ней» читается как «с юрфирмой»; в статье: «Документ
#    позволит Lavrentyev Group участвовать в переговорах и не нарушать антироссийские санкции». (в) Фраза о двух годах
#    без подтверждения стоит дословно в КОНЦЕ eco.context (docs/card_status_dates.md, решение владельца 19.09.2026);
#    приток 23.12 дописал абзац после нее — фраза переносится в конец. Статус «Обсуждается» не меняется: стороны
#    продажу не подтвердили, Песков обсуждать отказался.
TAIL2 = ' Обсуждение тянется больше двух лет без единого подтверждения — есть вероятность, что сделка не состоялась.'
P3_OLD = ('Reuters называл возможным покупателем российского Райффайзенбанка казахстанскую Lavrentyev Group '
          'предпринимателя Андрея Лаврентьева. Юридическая фирма, которая работает с этой группой, получила '
          'лицензию американского Минфина: с ней Lavrentyev Group может вести переговоры, не нарушая санкций. '
          '23 декабря 2026 года пресс-секретарь президента России Дмитрий Песков отказался обсуждать возможную '
          'продажу и назвал тему очень чувствительной.')
P3_NEW = ('По неофициальным данным, возможным покупателем российского Райффайзенбанка называлась казахстанская '
          'Lavrentyev Group предпринимателя Андрея Лаврентьева. Юридическая фирма, которая работает с этой группой, '
          'получила лицензию американского Минфина: по ней Lavrentyev Group может участвовать в переговорах, не '
          'нарушая санкций. 23 декабря 2026 года пресс-секретарь президента России Дмитрий Песков отказался обсуждать '
          'возможную продажу и назвал тему очень чувствительной.')

# 4. Заметка no_profile.buyer устарела: «покупатель не назван», а с 23.12.2026 в карточке есть возможный покупатель по
#    неофициальным данным. Покупатель в поле не ставится — сторонами не подтвержден (решение притока 23.12.2026).
BUYER_NOTE_OLD_START = 'Покупателя нет: RBI обсуждал продажу или выделение'
BUYER_NOTE = ('Покупатель не подтвержден: в 2023 году RBI обсуждал продажу или выделение российского Райффайзенбанка '
              'в пользу своих акционеров; в декабре 2026 года, по неофициальным данным (Reuters в пересказе '
              '«Коммерсанта» 23.12.2026), возможным покупателем называлась Lavrentyev Group — стороны это не '
              'подтвердили, поэтому в поле покупателя ее нет, она в «Контексте». Искали: Reuters 23.05.2023 '
              '(Yahoo Finance), Frank Media, Inc. Russia, Investing.com (отчет RBI за первое полугодие 2026 года), '
              '«Коммерсантъ» 23.12.2026, поиск «Raiffeisen Russia sale buyer», карточка о попытке продажи 2025 года.')

# 5. Реестр ИНН: запись g39cb6128 стояла «foreign» с причиной про австрийский RBI, хотя профиль — российский
#    АО «Райффайзенбанк». ИНН 7744000302 — в трех независимых источниках: API-ФНС (fns_owners.py 7744000302:
#    «АО "РАЙФФАЙЗЕНБАНК", ИНН 7744000302, ОГРН 1027739326449, Действующее»), карточка Банка России
#    (cbr.ru/finorg/foinfo/?ogrn=1027739326449: ИНН 7744000302, ОГРН 1027739326449, регистрационный номер 3292),
#    реквизиты на сайте банка (raiffeisen.ru/about/requisites/: ИНН 7744000302, ОГРН 1027739326449, «Регистрационный
#    номер, присвоенный Банком России, № 3292»). Форма 806 по regnum 3292 — «Акционерное общество «Райффайзенбанк»».
REG_ROW = {
    'company_id': 'g39cb6128', 'decision': 'bank', 'inn': '7744000302', 'cbr_regnum': 3292,
    'reason': ('Вычитка k1224a (2026-12-24): профиль — российский АО «Райффайзенбанк», а не австрийский RBI (прежняя '
               'запись «foreign» от 2026-08-28 описывала Raiffeisen Bank International). ИНН 7744000302, ОГРН '
               '1027739326449 — API-ФНС (действующее, учредители при регистрации — Raiffeisen International '
               'Beteiligungs, Raiffeisen Zentralbank Osterreich), карточка Банка России '
               '(cbr.ru/finorg/foinfo/?ogrn=1027739326449, регистрационный номер 3292) и реквизиты на raiffeisen.ru; '
               'форма 806 по regnum 3292 — «Акционерное общество «Райффайзенбанк»».'),
    'date': '2026-12-24',
}


def _card(data, cid):
    return next(d for d in data['deals'] if d['id'] == cid)


def _apply(data):
    import fact_edit_guard
    c = _card(data, CID)
    n = 0
    # 1. первоисточник первым
    urls = [u for _l, u in c.get('src') or []]
    if REUTERS[1] not in urls:
        assert urls[0] == 'https://frankmedia.ru/124568', urls
        c['src'].insert(0, list(REUTERS))
        n += 1
    # 2. предмет профилем
    if c.get('target') != TARGET:
        assert not c.get('target'), c.get('target')
        assert TARGET in data['companies']
        c['target'] = TARGET
        fact_edit_guard.log(c, 'target', TARGET, Q_TARGET, REUTERS[1], BY, DAY)
        n += 1
    # 3. eco.context
    ctx = c['eco']['context']
    if P3_NEW not in ctx:
        assert ctx.count(P3_OLD) == 1 and ctx.count(TAIL2) == 1, ctx[-400:]
        ctx = ctx.replace(TAIL2, '', 1).replace(P3_OLD, P3_NEW + TAIL2, 1)
        assert ctx.endswith(TAIL2.strip()), ctx[-200:]
        c['eco']['context'] = ctx
        n += 1
    # 4. заметка
    nb = c.setdefault('accepted_notes', {}).setdefault('no_profile', {})
    if nb.get('buyer') != BUYER_NOTE:
        assert (nb.get('buyer') or '').startswith(BUYER_NOTE_OLD_START), nb.get('buyer')
        nb['buyer'] = BUYER_NOTE
        n += 1
    if n:
        import proofread
        proofread.absorb_fixes(c, {'eco.context'})
    return n


def _registry(root, write):
    import json
    import os
    path = os.path.join(root, 'pipeline', 'fns_registry.json')
    raw = open(path, encoding='utf-8').read()
    rows = json.loads(raw)
    hits = [i for i, r in enumerate(rows) if r.get('company_id') == REG_ROW['company_id']]
    assert len(hits) == 1, hits
    cur = rows[hits[0]]
    if cur == REG_ROW:
        return 0
    assert cur.get('decision') == 'foreign' and not cur.get('inn'), cur
    assert not [r for r in rows if r.get('inn') == REG_ROW['inn']], 'ИНН уже у другого профиля'
    if write:
        rows[hits[0]] = dict(REG_ROW)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(rows, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
    return 1


def main(write):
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
    n = _apply(data)
    r = _registry(root, False)
    if not n and not r:
        print('Уже применено.')
        return 0
    if n:
        mass_edit_guard.check(old, data, os.environ.get('MASS_OK'))
        bad = fact_edit_guard.unbacked(old, data)
        assert not bad, bad
        print(_card(data, CID)['eco']['context'])
    if not write:
        print('Сухой прогон: %d правок карточки, записей реестра ИНН: %d. Запись — с ключом --write.' % (n, r))
        return 0
    if n:
        fresh_raw = open(path, encoding='utf-8').read()          # перечитать прямо перед записью
        fresh = json.loads(fresh_raw)
        _apply(fresh)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(fresh, ensure_ascii=False, indent=1) + ('\n' if fresh_raw.endswith('\n') else ''))
    _registry(root, True)
    print('ЗАПИСАНО: %d правок карточки, записей реестра ИНН: %d.' % (n, r))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main('--write' in sys.argv[1:]))
